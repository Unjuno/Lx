"""Bounded scientific Fortran record integration, file-like I/O adaptation only."""
from base64 import b64decode,b64encode
from hashlib import sha256
from io import BytesIO
import json,struct
from zipfile import ZipFile
import numpy as np
from stream_fortran import FortranFile,FortranEOFError

IN_UNITS=b"concentration=kg/m3-quarter-grid;thickness=mm"
OUT_UNITS=b"integral=1/4000-kg/m2;covered=mm"
FMT="<4sHHII"

def require(ok,why):
    if not ok: raise ValueError(why)

def guard(raw):
    require(24<=len(raw)<=8192 and raw[:4]==b"\x10\0\0\0","record bounds or endian")
    magic,ver,flag,n,k=struct.unpack_from(FMT,raw,4)
    require(magic==b"LXFS" and ver==1 and flag==0 and 1<=n<=32 and 1<=k<=24 and n*k<=768,"input dimensions/schema")
    pos=0
    for need in [16,len(IN_UNITS),8*n,4*k,8*n*k,n*k]:
        end=pos+8+need
        require(end<=len(raw) and struct.unpack_from("<I",raw,pos)[0]==need and struct.unpack_from("<I",raw,end-4)[0]==need,
                "record sizes")
        pos=end
    require(pos==len(raw),"unexpected records")
    return n,k

def array(f,typ): return f.read_record(np.dtype(typ))

def process(raw):
    n,k=guard(raw)
    f=FortranFile(BytesIO(raw),"r",header_dtype=np.dtype("<u4"))
    require(array(f,"u1").tobytes()==struct.pack(FMT,b"LXFS",1,0,n,k) and array(f,"u1").tobytes()==IN_UNITS,"in-band header")
    ids=array(f,"<i8"); dz=array(f,"<i4")
    x=array(f,"<f8").reshape((k,n),order="F")
    flags=array(f,"u1").reshape((k,n),order="F")
    require(len(set(ids.tolist()))==n and np.all((dz>=1)&(dz<=10000000)) and np.all(flags<=1),"ID, layer or flags")
    require(np.all(np.isfinite(x)) and np.all((x>=0)&(x<=1000000)) and np.all(x*4==np.rint(x*4))
            and np.all((flags==1)|(x==0)),"fixed-quarter input grid")
    present=flags==1
    counts=present.sum(axis=0,dtype=np.int32).astype("<i4")
    coverage=(present*dz[:,None]).sum(axis=0,dtype=np.int64).astype("<i8")
    total=((x*4).astype(np.int64)*present*dz[:,None]).sum(axis=0,dtype=np.int64).astype("<i8")
    observed=(counts>0).astype("u1")
    buf=BytesIO()
    out=FortranFile(buf,"w",header_dtype=np.dtype("<u4"))
    head=np.frombuffer(struct.pack(FMT,b"LXFR",1,0,n,k),dtype="u1")
    units=np.frombuffer(OUT_UNITS,dtype="u1")
    for item in (head,units,ids,counts,coverage,total,observed):
        out.write_record(item)
    compiled=buf.getvalue()
    reread=FortranFile(BytesIO(compiled),"r",header_dtype=np.dtype("<u4"))
    for expect in (head,units,ids,counts,coverage,total,observed):
        found=reread.read_record(expect.dtype)
        require(found.dtype==expect.dtype and np.array_equal(found,expect),"upstream record reread")
    try: reread.read_record("u1")
    except FortranEOFError: pass
    else: raise ValueError("trailing output record")
    return dict(input_sha256=sha256(raw).hexdigest(),binary_sha256=sha256(compiled).hexdigest(),binary_base64=b64encode(compiled).decode("ascii"))

def run(path):
    with ZipFile(path) as z, z.open("source.txt") as f:
        raw=b64decode(f.read(10924),validate=True)
        require(not f.read(1),"input envelope")
    result=json.dumps(process(raw),sort_keys=True,separators=(",",":"))
    require(len(result.encode("ascii"))+1<=4000,"output envelope")
    print(result)
if __name__=="__main__":run("/work/project.zip")
