"""Independent classic TIFF and OME XML decoder, without imaging or array libraries."""
from base64 import b64decode
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack
import sys
from xml.etree import ElementTree as ET
import zlib

S="{http://www.openmicroscopy.org/Schemas/OME/2016-06}"
D=Path(__file__).resolve().parent


def need(ok,error):
    if not ok:
        raise ValueError(error)


def inflate(packed,size):
    z=zlib.decompressobj()
    b=z.decompress(packed,size+1)
    need(len(b)==size and z.eof and not z.unused_data and not z.unconsumed_tail,"exact bounded DEFLATE")
    return b


def tiff(raw):
    need(type(raw) is bytes and 8<len(raw)<=32768 and raw[:4]==b"II*\0","classic TIFF header/bound")
    def grab(at,n):
        need(type(at) is int and at>=0 and 0<=n<=len(raw)-at,"TIFF span")
        return raw[at:at+n]
    def integer(at,width):
        return int.from_bytes(grab(at,width),"little")
    i=integer(4,4)
    used=set()
    planes=[]
    dimensions=[]
    xml=None
    while i:
        need(i>=8 and i not in used and len(planes)<12,"IFD chain")
        used.add(i)
        n=integer(i,2)
        need(1<=n<=40,"TIFF entry count")
        table={}
        for k in range(n):
            at=i+2+12*k
            code,kind,count,value=unpack("<HHII",grab(at,12))
            need(code not in table,"duplicate TIFF tag")
            w={1:1,2:1,3:2,4:4,5:8}.get(kind)
            # Other ancillary OME-writer tags are not interpreted.
            if w is not None:
                address=at+8 if count*w<=4 else value
                table[code]=(kind,count,grab(address,count*w))
        def array(k,default=None):
            if k not in table and default is not None:
                return [default]
            typ,count,b=table[k]
            need(typ in (3,4) and len(b)==count*(2 if typ==3 else 4),"integer TIFF field")
            return list(unpack("<"+("H" if typ==3 else "I")*count,b))
        def one(k,default=None):
            a=array(k,default)
            need(len(a)==1,"scalar TIFF field")
            return a[0]
        w,h=one(256),one(257)
        need(2<=w<=24 and 2<=h<=24 and one(258)==16 and one(339,1)==1 and
             one(262)==1 and one(277,1)==1 and one(274,1)==1 and one(317,1)==1
             and 324 not in table and 330 not in table,"plain UInt16 ordered strip TIFF")
        compression=one(259,1)
        need(compression in (1,8),"compression code")
        offset,length=array(273),array(279)
        strip=one(278)
        need(1<=strip<=24 and len(offset)==len(length)==(h+strip-1)//strip,"strip count")
        pixels=[]
        for k,(at,nbytes) in enumerate(zip(offset,length)):
            rows=min(strip,h-k*strip)
            expected=rows*w*2
            body=grab(at,nbytes)
            b=body if compression==1 else inflate(body,expected)
            need(len(b)==expected,"UInt16 strip bytes")
            line=unpack("<"+"H"*(rows*w),b)
            pixels.extend(tuple(line[j*w:(j+1)*w]) for j in range(rows))
        dimensions.append((h,w))
        planes.append((compression,pixels))
        if 270 in table:
            need(xml is None and len(planes)==1 and table[270][0]==2,"OME XML lives in first IFD only")
            z=table[270][2].rstrip(b"\0")
            need(b"<!" not in z and 0<len(z)<=8192,"plain XML")
            xml=ET.fromstring(z)
        i=integer(i+2+12*n,4)
    need(xml is not None and xml.tag==S+"OME" and len(xml)==1 and xml[0].tag==S+"Image","single OME image")
    p=xml[0].find(S+"Pixels")
    need(p is not None and p.attrib["DimensionOrder"]=="XYZCT" and p.get("Type")=="uint16"
         and p.get("SizeZ")=="1","correct OME layout")
    t,c,h,w=[int(p.attrib["Size"+x]) for x in "TCYX"]
    need(2<=t<=4 and 2<=c<=4 and len(planes)==t*c and all(x==(h,w) for x in dimensions),"physical page layout")
    labels=[n.attrib["Name"] for n in p.findall(S+"Channel")]
    unit=[p.attrib[x+"Unit"] for x in ("PhysicalSizeX","PhysicalSizeY","TimeIncrement")]
    need(len(labels)==c and len(set(labels))==c and unit==["µm","µm","s"],"actual channel and physical units")
    scale=[Decimal(p.attrib[k]) for k in ("PhysicalSizeX","PhysicalSizeY","TimeIncrement")]
    d=p.findall(S+"TiffData")
    need(len(d)==1 and len(d[0])==0 and all(d[0].get(k,"0")=="0" for k in ("IFD","FirstT","FirstC","FirstZ"))
         and int(d[0].get("PlaneCount","1"))==t*c,"exact single-file page mapping")
    return dict(shape=(t,c,h,w),labels=labels,scale=scale,units=unit,planes=planes)


def recover(report):
    need(report.get("schema")=="LX-OME-ROI-v1" and report.get("codec")=="zlib+base64","output envelope")
    n=report.get("ome_bytes")
    need(type(n) is int and 0<n<=32768 and type(report.get("payload")) is str
         and 0<len(report["payload"])<4000,"file and envelope bounds")
    raw=inflate(b64decode(report["payload"],validate=True),n)
    need(sha256(raw).hexdigest()==report.get("ome_sha256"),"actual TIFF bytes")
    return raw


def audit(report,source,request):
    before=tiff(source)
    raw=recover(report)
    after=tiff(raw)
    q=json.loads(request)
    t,c,_,_=before["shape"]
    x,y,w,h=(q[k] for k in ("x","y","width","height"))
    need(report["request"]==q and report["source_sha256"]==sha256(source).hexdigest()
         and report["request_sha256"]==sha256(request).hexdigest(),"input binding")
    need(tuple(report["shape"])==after["shape"]==(t,c,h,w)
         and report.get("axes")=="TCYX" and report.get("dtype")=="uint16","exact axes and type")
    need(report["channels"]==after["labels"]==before["labels"] and after["scale"]==before["scale"]
         and [Decimal(str(v)) for v in report["scale"]]==before["scale"]
         and report["units"]==after["units"]==before["units"],"metadata preservation")
    expected=[]
    n_zero=n_max=0
    for (_,old),(comp,new) in zip(before["planes"],after["planes"]):
        want=[line[x:x+w] for line in old[y:y+h]]
        need(comp==8 and new==want,"typed crop/DEFLATE pixels")
        flat=[v for line in want for v in line]
        n_zero+=flat.count(0)
        n_max+=flat.count(65535)
        expected.append(sum(flat))
    sums=[expected[i:i+c] for i in range(0,len(expected),c)]
    delta=[sums[-1][i]-sums[0][i] for i in range(c)]
    need(json.dumps(sums)==json.dumps(report["plane_sums"]) and
         json.dumps(delta)==json.dumps(report["first_to_last_delta"]),"exact typed ROI summary")
    return dict(planes=t*c,pixels=t*c*h*w,zero=n_zero,uint16_max=n_max,
                rows=h,columns=w,plane_sums=sums,channel_deltas=delta,ome_sha256=sha256(raw).hexdigest())


if __name__=="__main__":
    files=list(map(Path,sys.argv[1:])) or [D/"input.tif",D/"request.json"]
    envelope=json.load(sys.stdin)
    result=audit(envelope,files[0].read_bytes(),files[1].read_bytes())
    if len(files)==3:
        with files[2].open("xb") as f:
            f.write(recover(envelope))
    print(json.dumps(result,sort_keys=True))
