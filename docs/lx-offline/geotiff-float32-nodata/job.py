"""Validity-aware Float32 2×2 coarsening of north-up compressed GeoTIFF."""
from base64 import b64decode,b64encode
from hashlib import sha256
from io import BytesIO
import json
import math
from zipfile import ZipFile
import zlib

import numpy as np
import tifffile

INPUT_MISSING=-9999.0
CANONICAL_NAN=0x7FC00000
KEYS=(1,1,0,3,1024,0,1,2,1025,0,1,1,2048,0,1,4326)


def need(ok,why):
    if not ok:
        raise ValueError(why)


def keymap(values):
    need(type(values) is tuple and 4<=len(values)<=48 and values[:3]==(1,1,0)
         and len(values)==4+4*values[3],"GeoKey directory shape")
    k={}
    for key,loc,count,where in zip(values[4::4],values[5::4],values[6::4],values[7::4]):
        need(key not in k,"duplicate geokey")
        k[key]=(loc,count,where)
    need(set(k)<={1024,1025,2048,2049,2054,2057,2059} and
         k.get(1024)==(0,1,2) and k.get(1025)==(0,1,1) and
         k.get(2048)==(0,1,4326) and k.get(2054,(0,1,9102))==(0,1,9102),
         "WGS84 degrees PixelIsArea")


def decode(raw,output=False):
    need(type(raw) is bytes and 8<len(raw)<=32768 and raw[:4]==b"II*\0","bounded classic TIFF")
    first=int.from_bytes(raw[4:8],"little")
    need(8<=first<=len(raw)-6,"first IFD bound")
    with tifffile.TiffFile(BytesIO(raw),_multifile=False,_useframes=False) as t:
        need(len(t.pages)==1,"one raster band and page")
        p=t.pages[0]
        h,w=p.shape if len(p.shape)==2 else (0,0)
        need(1<=h<=24 and 1<=w<=24 and p.dtype==np.dtype("float32") and
             int(p.bitspersample)==32 and int(p.sampleformat)==3 and int(p.photometric)==1 and
             int(p.samplesperpixel)==1 and int(p.compression)==8 and int(p.predictor)==1 and
             int(p.tags.valueof(274,1))==1 and not p.subifds and not p.is_tiled,"plain Float32 DEFLATE strips")
        tags=p.tags
        need(34264 not in tags,"no rotation/transform matrix")
        dx,dy,z=tags.valueof(33550)
        a,b,c,west,north,e=tags.valueof(33922)
        need(a==b==c==z==e==0 and all(math.isfinite(n) for n in (dx,dy,west,north)) and
             dx>0 and dy>0 and -180<=west<west+w*dx<=180 and -90<=north-h*dy<north<=90,
             "north-up area edge bounds")
        keymap(tags.valueof(34735))
        nd=tags.valueof(42113)
        need((nd=="nan" if output else nd in ("-9999","-9999.0")),"declared NoData")
        grid=p.asarray(maxworkers=1)
        need(grid.shape==(h,w) and grid.dtype==np.dtype("float32"),"actual typed grid")
    return grid,(west,north,dx,dy)


def analyze(src):
    a,(west,north,dx,dy)=decode(src)
    h,w=a.shape
    need(h%2==w%2==0,"2×2 complete blocks")
    af=a.astype(np.float64)
    need(np.isfinite(af).all() and (np.abs(af)<=2**25).all()
         and ((af*1024)%1==0).all(),"finite bounded dyadic observations")
    v=af!=INPUT_MISSING
    quadrants=(h//2,2,w//2,2)
    n=v.reshape(quadrants).sum(axis=(1,3),dtype=np.int64)
    s=np.where(v,af,0.0).reshape(quadrants).sum(axis=(1,3),dtype=np.float64)
    mean=np.divide(s,n,out=np.zeros(s.shape,dtype=np.float64),where=n>0).astype("<f4")
    mean.view("<u4")[n==0]=CANONICAL_NAN
    tags=[(33550,"d",3,(2*dx,2*dy,0.0),False),(33922,"d",6,(0.,0.,0.,west,north,0.),False),
          (34735,"H",len(KEYS),KEYS,False),(42113,"s",0,"nan",False)]
    f=BytesIO()
    tifffile.imwrite(f,mean,byteorder="<",photometric="minisblack",metadata=None,
                     software=False,compression="zlib",rowsperstrip=min(2,mean.shape[0]),
                     maxworkers=1,extratags=tags)
    out=f.getvalue()
    recovered,loc=decode(out,output=True)
    need(np.array_equal(recovered.view("<u4"),mean.view("<u4")) and loc==(west,north,2*dx,2*dy),
         "fresh exact typed and geographic readback")
    result=[[None if n[i,j]==0 else float(mean[i,j]) for j in range(mean.shape[1])] for i in range(mean.shape[0])]
    return dict(schema="LX-GEOTIFF-NODATA-v1",codec="zlib+base64",tiff_bytes=len(out),
                tiff_sha256=sha256(out).hexdigest(),input_sha256=sha256(src).hexdigest(),
                payload=b64encode(zlib.compress(out,9)).decode("ascii"),crs="EPSG:4326",raster_type="PixelIsArea",
                source_shape=[h,w],shape=list(mean.shape),dtype="float32",origin=[west,north],
                source_pitch=[dx,dy],pitch=[2*dx,2*dy],input_nodata=INPUT_MISSING,output_nodata="nan",
                valid_counts=n.tolist(),mean=result,edges=[west,north-h*dy,west+w*dx,north])


def main():
    need(tifffile.__version__=="2026.12.12" and "python315.zip/" in tifffile.__file__ and
         "python315.zip/" in np.__file__,"genuine metered TIFF operating profile")
    with ZipFile("/work/project.zip") as z:
        i=z.getinfo("input/source.txt")
        need(0<i.file_size<=44000,"image envelope bounds")
        raw=b64decode(z.read(i),validate=True)
    summary=analyze(raw)
    encoded=json.dumps(summary,sort_keys=True,separators=(",",":"),allow_nan=False)
    need(len(encoded.encode())<4000,"ordinary stdout ceiling")
    print(encoded)


if __name__=="__main__":
    main()
