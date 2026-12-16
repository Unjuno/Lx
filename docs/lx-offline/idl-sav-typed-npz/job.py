"""Scope: exact audited uncompressed IDL STRUCT_ARRAYS template, known data slots only."""
from base64 import b64decode,b64encode
from hashlib import sha256
from io import BytesIO
import json
from zipfile import ZipFile
import numpy as np
from stream_idl import readsav

SLOTS=((2478,2480),(2482,2484),(2486,2520),(2528,2534),(2544,2549),(2560,2564))
STRUCTURAL="43e581321f7490c505067350f83ab13fdf37055394c7ac8ac108d2fbb9dc7307"
TEXT=(SLOTS[-3],SLOTS[-2],SLOTS[-1])

def require(ok,reason):
    if not ok:raise ValueError(reason)

def guard(raw):
    require(len(raw)==2580 and raw[:4]==b"SR\x00\x04","template length and uncompressed IDL SAV signature")
    reduced=bytearray(raw)
    for a,b in SLOTS:reduced[a:b]=bytes(b-a)
    require(sha256(reduced).hexdigest()==STRUCTURAL,"unexpected IDL record pointers, descriptor or fixed framing")
    require(all(all(32<=c<=126 for c in raw[a:b]) for a,b in TEXT),"fixed ASCII labels")

def process(raw):
    guard(raw)
    v=readsav(BytesIO(raw),python_dict=True)
    require(set(v)=={"arrays"} and v["arrays"].shape==(1,) and v["arrays"].dtype.names==("A","B","C","D"),"upstream structure")
    a,b,c,d=v["arrays"][0]
    require(a.dtype==np.dtype(">i2") and a.shape==(3,) and b.dtype==np.dtype(">f4") and b.shape==(4,) and
            c.dtype==np.dtype(">c8") and c.shape==(2,) and d.shape==(3,),"upstream typed fields")
    c8=c.astype(np.complex128)
    q=np.stack((c8.real,c8.imag),axis=1)
    require(np.isfinite(b).all() and np.isfinite(q).all() and np.all(np.abs(q)<=1000000) and np.all(np.rint(q*4)==q*4),"finite and bounded complex-quarter grid")
    tick=(q*4).astype(np.int64)
    p=(tick*tick).sum(axis=1,dtype=np.int64).astype("<i8")
    names=np.array(d.tolist(),dtype="S6")
    require(names.tolist()==[raw[i:j] for i,j in TEXT],"upstream ASCII field order")
    arr={"A":a,"B":b,"C":c,"D":names,"power_sixteenths":p,"schema":np.array(b"IDL/ARRAYS",dtype="S10")}
    out=BytesIO()
    np.savez_compressed(out,**arr)
    blob=out.getvalue()
    with np.load(BytesIO(blob),allow_pickle=False) as z:
        require(set(z.files)==set(arr) and all(z[k].dtype==x.dtype and z[k].shape==x.shape
                                             and z[k].tobytes()==x.tobytes() for k,x in arr.items()),"NPZ readback")
    return dict(source_sha256=sha256(raw).hexdigest(),npz_sha256=sha256(blob).hexdigest(),base64=b64encode(blob).decode("ascii"))

def run(path):
    with ZipFile(path) as z,z.open('source.txt') as f:
        raw=b64decode(f.read(3440),validate=True)
        require(not f.read(1),"source envelope")
    s=json.dumps(process(raw),sort_keys=True,separators=(",",":"))
    require(len(s.encode('ascii'))+1<=4000,"ordinary output envelope")
    print(s)
if __name__=="__main__":run('/work/project.zip')
