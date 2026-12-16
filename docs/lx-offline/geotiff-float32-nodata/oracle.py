"""Independent IEEE754/GeoTIFF reader and exact rational block-mean verifier."""
from base64 import b64decode
from fractions import Fraction
from hashlib import sha256
import json
import math
from pathlib import Path
from struct import pack,unpack
import sys
import zlib

D=Path(__file__).resolve().parent
NAN=0x7FC00000


def need(ok,why):
    if not ok:
        raise ValueError(why)


def inflate(p,n):
    z=zlib.decompressobj()
    text=z.decompress(p,n+1)
    need(len(text)==n and z.eof and not z.unused_data and not z.unconsumed_tail,"exact deflate member")
    return text


def to_float(bits):
    return unpack("<f",pack("<I",bits))[0]


def tiff(raw):
    need(type(raw) is bytes and 8<len(raw)<=32768 and raw[:4]==b"II*\0","classic little-endian TIFF")
    def cut(i,n):
        need(0<=i<=len(raw) and 0<=n<=len(raw)-i,"TIFF slice bounds")
        return raw[i:i+n]
    def digit(i,n): return int.from_bytes(cut(i,n),"little")
    offset=digit(4,4)
    n=digit(offset,2)
    need(8<=offset and 1<=n<=48 and digit(offset+2+12*n,4)==0,"one IFD")
    tags={}
    for j in range(n):
        i=offset+2+12*j
        tag,kind,num,ptr=unpack("<HHII",cut(i,12))
        need(tag not in tags,"duplicate TIFF field")
        types={1:1,2:1,3:2,4:4,5:8,11:4,12:8}
        need(kind in types and num>0,"field representation")
        size=types[kind]*num
        tags[tag]=(kind,num,cut(i+8 if size<=4 else ptr,size))
    def nums(k,default=None):
        if k not in tags and default is not None: return (default,)
        typ,n,data=tags[k]
        need(typ in (3,4,12),"checked numeric tag")
        return unpack("<"+{3:"H",4:"I",12:"d"}[typ]*n,data)
    def scalar(k,d=None):
        q=nums(k,d)
        need(len(q)==1,"one tag value")
        return q[0]
    h,w=scalar(257),scalar(256)
    need(1<=h<=24 and 1<=w<=24 and scalar(258)==32 and scalar(339)==3 and scalar(259)==8
         and scalar(274,1)==1 and scalar(262)==1 and scalar(277,1)==1 and scalar(317,1)==1
         and 324 not in tags and 330 not in tags and 34264 not in tags,"plain float DEFLATE georaster")
    keys=nums(34735)
    need(len(keys)>=4 and keys[:3]==(1,1,0) and len(keys)==4+4*keys[3],"GeoKey shape")
    k={keys[a]:keys[a+1:a+4] for a in range(4,len(keys),4)}
    need(len(k)==keys[3] and k.get(1024)==(0,1,2) and k.get(1025)==(0,1,1)
         and k.get(2048)==(0,1,4326) and k.get(2054,(0,1,9102))==(0,1,9102),"actual WGS84 area pixels")
    dx,dy,z=nums(33550)
    a,b,c,x,y,t=nums(33922)
    need(dx>0 and dy>0 and z==a==b==c==t==0 and all(map(math.isfinite,(dx,dy,x,y))),"native north-up tags")
    typ,n,no=tags[42113]
    need(typ==2 and no.endswith(b"\0"),"NoData ASCII")
    nodata=no[:-1].decode("ascii")
    offsets,lengths=nums(273),nums(279)
    rows=scalar(278)
    need(1<=rows<=24 and len(offsets)==len(lengths)==(h+rows-1)//rows,"strip count")
    bits=[]
    for i,(a,b) in enumerate(zip(offsets,lengths)):
        r=min(rows,h-i*rows)
        words=unpack("<"+"I"*(r*w),inflate(cut(a,b),r*w*4))
        bits.extend(tuple(words[j*w:(j+1)*w]) for j in range(r))
    return dict(shape=(h,w),origin=(x,y),pitch=(dx,dy),nodata=nodata,bits=bits)


def rounded32(q):
    if not q: return 0
    # Float64 gives a starting approximation; exact rational distance selects
    # the nearest IEEE binary32 neighbor, with an even significand on ties.
    guess=unpack("<I",pack("<f",float(q)))[0]
    options=[k for k in range(max(0,guess-2),min(0xFFFFFFFF,guess+2)+1)
             if math.isfinite(to_float(k))]
    return min(options,key=lambda k:(abs(Fraction.from_float(to_float(k))-q),k&1))


def recover(report):
    needed={"schema","codec","tiff_bytes","tiff_sha256","input_sha256","payload","crs","raster_type",
            "source_shape","shape","dtype","origin","source_pitch","pitch","input_nodata","output_nodata",
            "valid_counts","mean","edges"}
    need(type(report) is dict and set(report)==needed and report["schema"]=="LX-GEOTIFF-NODATA-v1"
         and report["codec"]=="zlib+base64" and report["crs"]=="EPSG:4326" and
         report["raster_type"]=="PixelIsArea" and report["dtype"]=="float32" and
         report["input_nodata"]==-9999. and report["output_nodata"]=="nan","exact result schema")
    n=report["tiff_bytes"]
    need(type(n) is int and 0<n<=32768 and type(report["payload"]) is str and
         0<len(report["payload"])<4000,"output byte bounds")
    raw=inflate(b64decode(report["payload"],validate=True),n)
    need(sha256(raw).hexdigest()==report["tiff_sha256"],"exact payload bytes")
    return raw


def audit(report,source):
    a=tiff(source)
    raw=recover(report)
    b=tiff(raw)
    h,w=a["shape"]
    need(h%2==w%2==0 and a["nodata"] in ("-9999","-9999.0") and b["nodata"]=="nan","source plus output NoData")
    need(report["input_sha256"]==sha256(source).hexdigest() and report["source_shape"]==[h,w] and
         tuple(report["shape"])==b["shape"]==(h//2,w//2),"exact source/target sizes")
    x,y=a["origin"]; dx,dy=a["pitch"]
    need(tuple(report["origin"])==a["origin"]==b["origin"] and tuple(report["source_pitch"])==a["pitch"]
         and tuple(report["pitch"])==b["pitch"]==(2*dx,2*dy) and
         report["edges"]==[x,y-h*dy,x+w*dx,y],"exact coordinate edge/pitches")
    counts=[]
    values=[]
    means=[]
    rational=[]
    for i in range(0,h,2):
        countrow=[]; valuesrow=[]; meansrow=[]; qrow=[]
        for j in range(0,w,2):
            grid=[to_float(a["bits"][ii][jj]) for ii in (i,i+1) for jj in (j,j+1)]
            p=[Fraction.from_float(v) for v in grid if v!=-9999.0]
            countrow.append(len(p))
            mean=sum(p,Fraction(0))/len(p) if p else None
            qrow.append(None if mean is None else str(mean))
            bits=NAN if mean is None else rounded32(mean)
            valuesrow.append(bits)
            meansrow.append(None if mean is None else to_float(bits))
        counts.append(countrow); values.append(tuple(valuesrow));means.append(meansrow);rational.append(qrow)
    need(values==b["bits"] and json.dumps(counts)==json.dumps(report["valid_counts"]) and
         json.dumps(means)==json.dumps(report["mean"]),"exact Float32 words/NoData/support")
    return dict(pixels=(h//2)*(w//2),source_pixels=h*w,source_present=sum(map(sum,counts)),
                missing=sum(v==NAN for row in values for v in row),
                numeric_zero=sum(v==0 for row in values for v in row),
                valid_old_sentinel=sum(v is not None and v==-9999. for row in means for v in row),
                counts=counts,exact_means=rational,bounds=report["edges"],tiff_sha256=sha256(raw).hexdigest())


if __name__=="__main__":
    f=Path(sys.argv[1]) if len(sys.argv)>1 else D/"input.tif"
    result=json.load(sys.stdin)
    verified=audit(result,f.read_bytes())
    if len(sys.argv)==3:
        with Path(sys.argv[2]).open("xb") as w:
            w.write(recover(result))
    print(json.dumps(verified,sort_keys=True))
