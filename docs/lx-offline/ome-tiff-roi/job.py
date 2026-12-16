"""Read & crop bounded genuine unsigned multitime/multichannel OME-TIFF."""
from base64 import b64encode
from hashlib import sha256
from io import BytesIO
import json
import re
import uuid
from xml.etree import ElementTree as ET
from zipfile import ZipFile
import zlib

import numpy as np
import tifffile

NS="{http://www.openmicroscopy.org/Schemas/OME/2016-06}"
NAME=re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,15}")


def need(ok,why):
    if not ok:
        raise ValueError(why)


def strict(items):
    obj=dict(items)
    need(len(items)==len(obj),"duplicate ROI key")
    return obj


def meta(xml):
    need(type(xml) is str and 0<len(xml)<=8192 and "<!" not in xml,"bounded plain OME XML")
    root=ET.fromstring(xml)
    need(root.tag==NS+"OME" and len(root)==1 and root[0].tag==NS+"Image","one OME image")
    need(len(root[0])==1 and root[0][0].tag==NS+"Pixels","one OME Pixels")
    p=root[0][0]
    need(p.get("DimensionOrder")=="XYZCT" and p.get("Type")=="uint16" and p.get("SizeZ")=="1",
         "OME dimension order / uint16 / one Z")
    t,c,h,w=[int(p.attrib["Size"+x]) for x in "TCYX"]
    need(2<=t<=4 and 2<=c<=4 and t*c<=12 and 2<=h<=24 and 2<=w<=24,"OME stack bounds")
    channels=p.findall(NS+"Channel")
    tiles=p.findall(NS+"TiffData")
    need(len(channels)==c and len(tiles)==1 and len(p)==c+1 and
         all(x.get("SamplesPerPixel")=="1" and (len(x)==0 or (len(x)==1 and x[0].tag==NS+"LightPath" and not x[0].attrib and len(x[0])==0)) for x in channels),"single-file simple channels")
    names=[x.get("Name") for x in channels]
    need(all(type(n) is str and NAME.fullmatch(n) for n in names) and len(set(names))==c,"channel names")
    binding=tiles[0]
    need(len(binding)==0 and binding.get("IFD","0")=="0" and binding.get("FirstT","0")=="0"
         and binding.get("FirstC","0")=="0" and binding.get("FirstZ","0")=="0"
         and int(binding.get("PlaneCount","1"))==t*c,"simple single-file IFD order")
    scale=[]
    for key,unit in (("PhysicalSizeX","µm"),("PhysicalSizeY","µm"),("TimeIncrement","s")):
        n=p.get(key)
        need(type(n) is str and re.fullmatch(r"[0-9]{1,3}(\.[0-9]{1,6})?",n) and p.get(key+"Unit")==unit,
             "exact supported physical units")
        v=float(n)
        need(0<v<=100,"bounded positive scale")
        scale.append(v)
    return (t,c,h,w),names,scale


def decode(raw):
    need(type(raw) is bytes and 8<len(raw)<=32768 and raw[:4]==b"II*\0","bounded little-endian Classic TIFF")
    first=int.from_bytes(raw[4:8],"little")
    need(8<=first<=len(raw)-6,"first IFD bounds")
    with tifffile.TiffFile(BytesIO(raw),_multifile=False,_useframes=False) as tf:
        xml=tf.pages[0].description
        shape,names,scale=meta(xml)
        t,c,h,w=shape
        need(len(tf.pages)==t*c,"one series / all planes")
        for p in tf.pages:
            need(p.shape==(h,w) and p.dtype==np.dtype("uint16") and p.bitspersample==16
                 and int(p.sampleformat)==1 and int(p.photometric)==1 and
                 p.samplesperpixel==1 and int(p.compression) in (1,8) and
                 not p.is_tiled and not p.subifds and int(p.predictor)==1 and int(p.tags.valueof(274,1))==1,"plain UInt16 grayscale strips")
        need(len(tf.series)==1,"one OME series")
        a=tf.series[0]
        need(a.axes=="TCYX" and a.shape==shape,"actual TCYX series")
        original=a.asarray(maxworkers=1)
        need(original.shape==shape and original.dtype==np.dtype("uint16"),"actual stack dtype")
    return original,names,scale


def analyze(data,raw_request):
    need(type(raw_request) is bytes and 0<len(raw_request)<=512,"ROI request size")
    q=json.loads(raw_request.decode("ascii"),object_pairs_hook=strict)
    need(type(q) is dict and set(q)=={"x","y","width","height"} and
         all(type(v) is int for v in q.values()),"ROI schema")
    a,names,scale=decode(data)
    x,y,w,h=[q[k] for k in ("x","y","width","height")]
    need(x>=0 and y>=0 and w>=2 and h>=2 and x+w<=a.shape[-1] and y+h<=a.shape[-2],"half-open ROI bounds")
    roi=np.ascontiguousarray(a[:,:,y:y+h,x:x+w])
    dx,dy,dt=scale
    stable=uuid.UUID(bytes=sha256(data+raw_request).digest()[:16],version=5)
    f=BytesIO()
    tifffile.imwrite(f,roi,byteorder="<",photometric="minisblack",ome=True,bigtiff=False,
                   compression="zlib",rowsperstrip=2,maxworkers=1,software=False,
                   metadata={"axes":"TCYX","UUID":str(stable),"Name":"LX-ROI","PhysicalSizeX":dx,
                             "PhysicalSizeXUnit":"µm","PhysicalSizeY":dy,"PhysicalSizeYUnit":"µm",
                             "TimeIncrement":dt,"TimeIncrementUnit":"s","Channel":{"Name":names}})
    raw=f.getvalue()
    recovered,names2,scale2=decode(raw)
    need(np.array_equal(recovered,roi) and names2==names and scale2==scale,"fresh full typed OME readback")
    sums=roi.sum(axis=(-2,-1),dtype=np.int64)
    packet=b64encode(zlib.compress(raw,9)).decode("ascii")
    return dict(schema="LX-OME-ROI-v1",codec="zlib+base64",ome_sha256=sha256(raw).hexdigest(),
                ome_bytes=len(raw),payload=packet,source_sha256=sha256(data).hexdigest(),
                request_sha256=sha256(raw_request).hexdigest(),request=q,axes="TCYX",dtype="uint16",
                shape=list(roi.shape),channels=names,scale=scale,units=["µm","µm","s"],
                plane_sums=sums.tolist(),first_to_last_delta=(sums[-1]-sums[0]).tolist())


def main():
    need(tifffile.__version__=="2026.12.12" and "python315.zip/" in tifffile.__file__
         and "python315.zip/" in np.__file__,"genuine profile origins")
    with ZipFile("/work/project.zip") as z:
        def get(n,cap):
            i=z.getinfo(n)
            need(0<i.file_size<=cap,"input byte bound")
            return z.read(i)
        from base64 import b64decode
        raw=b64decode(get("input/input.txt",44000),validate=True)
        out=analyze(raw,get("input/request.json",512))
    s=json.dumps(out,sort_keys=True,separators=(",",":"),allow_nan=False)
    need(len(s.encode())<4000,"complete envelope stdout bound")
    print(s)


if __name__=="__main__":
    main()
