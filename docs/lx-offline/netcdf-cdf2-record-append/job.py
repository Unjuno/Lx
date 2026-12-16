"""Genuine SciPy CDF-2 append using only an existing host-bound schema and BytesIO."""
from base64 import b64decode,b64encode
from hashlib import sha256
from io import BytesIO
import json,struct
from zipfile import ZipFile
import numpy as np
from stream_netcdf import netcdf_file

PREFIX="b4f513f645e37d5cfee7dbe4f7b5b1573d756019290d5865bf2882afdee96855"
FILL=-32768
def need(x,msg):
    if not x:raise ValueError(msg)

def parse(raw,app):
    need(452<=len(raw)<=1024 and raw[:4]==b'CDF\x02',"classic CDF-2 header/size")
    n=int.from_bytes(raw[4:8],'big')
    need(1<=n<=8 and len(raw)==452+16*n and sha256(raw[:4]+bytes(4)+raw[8:452]).hexdigest()==PREFIX,
         "unaudited classic record dimensions or offsets")
    # Preserve audited canonical record geometry: time i4, three i2, two padded bytes, three i1 and one padded byte.
    need(all(raw[p+10:p+12]==b'\x80\0' and raw[p+15]==129 for p in range(452,len(raw),16)),
         "source padding not canonical")
    need(0<len(app)<=1024,"append JSON size")
    q=json.loads(app,object_pairs_hook=distinct)
    need(type(q)is dict and set(q)=={"rows"} and type(q["rows"])is list and 1<=len(q["rows"])<=8 and n+len(q["rows"])<=12,
         "append row count")
    for r in q["rows"]:
        need(type(r)is list and len(r)==2 and type(r[0])is int and 0<=r[0]<=2147483647 and type(r[1])is list and len(r[1])==3
             and all(v is None or type(v)is int and -1000<=v<=2000 for v in r[1]),"typed appended observation")
    return n,q["rows"]

def distinct(items):
    d={}
    for k,v in items:
        need(k not in d,"duplicate JSON key")
        d[k]=v
    return d

def snapshot(f):
    need(f.version_byte==2 and f.dimensions==dict(time=None,station=3),"unlimited CDF-2 dimensions")
    need(set(f.variables)=={"time","temp_tenths","quality","station_id"} and f.title==b'mixing-chamber monitoring',"variable/metadata continuity")
    t,c,q,i=(f.variables[key] for key in ("time","temp_tenths","quality","station_id"))
    need(t.data.dtype.str==">i4" and c.data.dtype.str==">i2" and q.data.dtype.str=="|i1" and i.data.dtype.str==">i2",
         "exact stored data types")
    need(c._FillValue==FILL and c.units==b'0.1 degC' and t.units==b'seconds since 1970-01-01' and
         q.description==b'1 accepted, 0 invalid' and i[:].tolist()==[77,12,42],"attribute continuity")
    a,b,z=t[:].copy(),c[:].copy(),q[:].copy()
    need(len(a)==len(b)==len(z) and b.shape==z.shape==(len(a),3),"record shapes")
    need(np.all((z==0)|(z==1)) and np.all((b==FILL)==(z==0)) and
         np.all((b==FILL)|((b>=-1000)&(b<=2000))),"input quality/missing semantics")
    need(np.all(a>=0) and np.all(a[1:]>a[:-1]),"time ordering")
    return a,b,z

def process(raw,app):
    n,rows=parse(raw,app)
    stream=BytesIO(raw)
    with netcdf_file(stream,'a',mmap=False,version=2,maskandscale=False) as f:
        t,data,qc=snapshot(f)
        need(len(t)==n,"source record count")
        vtime=[r[0] for r in rows]
        need(vtime[0]>t[-1] and all(a<b for a,b in zip(vtime,vtime[1:])),"strict append timestamps")
        raw_temp=[[FILL if x is None else x for x in r[1]] for r in rows]
        quality=[[int(x is not None) for x in r[1]] for r in rows]
        destination=slice(n,n+len(rows))
        f.variables['time'][destination]=np.asarray(vtime,dtype='>i4')
        f.variables['temp_tenths'][destination,:]=np.asarray(raw_temp,dtype='>i2')
        f.variables['quality'][destination,:]=np.asarray(quality,dtype='i1')
        f.flush()
        out=stream.getvalue()
    with netcdf_file(BytesIO(out),'r',mmap=False,maskandscale=False) as check:
        t2,a2,z2=snapshot(check)
        need(t2.tolist()==t.tolist()+vtime and a2.tolist()==data.tolist()+raw_temp and z2.tolist()==qc.tolist()+quality,
             "genuine readback mismatch")
    totals=np.where(z2==1,a2,0).sum(axis=0,dtype=np.int64).tolist()
    counts=z2.sum(axis=0,dtype=np.int64).tolist()
    return dict(input_sha256=sha256(raw).hexdigest(),append_sha256=sha256(app).hexdigest(),file_sha256=sha256(out).hexdigest(),
                base64=b64encode(out).decode('ascii'),valid_count=counts,sum_tenths=totals)

def run(path):
    with ZipFile(path) as z:
        with z.open("source.txt") as f:
            raw=b64decode(f.read(1368),validate=True);need(not f.read(1),"source envelope")
        with z.open("append.json") as f:
            a=f.read(1025);need(not f.read(1),"append envelope")
    result=json.dumps(process(raw,a),sort_keys=True,separators=(",",":"))
    need(len(result.encode('ascii'))+1<=4000,"whole output envelope")
    print(result)
if __name__=="__main__":run("/work/project.zip")
