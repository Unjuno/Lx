"""Scope-limited authentic MATLAB v4 numeric calibration and output."""
from base64 import b64encode,b64decode
from hashlib import sha256
from io import BytesIO
import json,struct,sys
from zipfile import ZipFile
import numpy as np
from lxlevel4._mio4 import MatFile4Reader,MatFile4Writer

def need(ok,why):
    if not ok:raise ValueError(why)

def guard(raw):
    need(0<len(raw)<=8192,"input envelope")
    order=next((o for o,v in (("<",30),(">",1030)) if raw[:4]==struct.pack(o+"i",v)),None)
    need(order is not None,"not typed numeric MAT v4")
    base=1000 if order==">" else 0
    p=0; shapes={}
    for label,k,z,w in (("tags",3,0,2),("gain",1,0,4),("signal",1,1,8)):
        need(p+20<=len(raw),"truncated typed metadata")
        opt,n,m,imag,title=struct.unpack_from(order+"iiiii",raw,p)
        name=label.encode("ascii")+b"\0"
        need(opt==base+10*k and imag==z and title==len(name) and raw[p+20:p+20+title]==name,
             "unexpected order, class, type or label")
        need(1<=n<=16 and 1<=m<=16 and n*m<=64,"numeric size")
        shapes[label]=(n,m)
        p+=20+title+n*m*w
    need(p==len(raw) and shapes["tags"]==shapes["signal"] and shapes["gain"]==(1,shapes["signal"][1]),
         "shape mismatch, trailing, or truncated data")
    return order,shapes

def read(buf,order):
    return MatFile4Reader(BytesIO(buf),byte_order=order,squeeze_me=False,chars_as_strings=False).get_variables()

def process(raw):
    order,shape=guard(raw)
    need(sys.byteorder=="little","output profile little endian")
    got=read(raw,order)
    need(list(got)==["tags","gain","signal"] and all(got[k].shape==s for k,s in shape.items()),"original MATLAB v4 read shape")
    t=got["tags"];g=got["gain"];x=got["signal"]
    need(t.dtype==np.dtype(order+"i2") and g.dtype==np.dtype(order+"f4") and x.dtype.kind=="c" and x.dtype.itemsize==8,
         "original MATLAB v4 read dtypes")
    need(np.isfinite(g).all() and np.all((g>0)&(g<=8)) and np.all(g*4==np.rint(g*4)),"finite positive quarter-grid gain")
    for q in (x.real,x.imag):
        need(np.isfinite(q).all() and np.all(np.abs(q)<=512) and np.all(q*4==np.rint(q*4)),"finite quarter-grid signal")
    y=(x*g).astype("<c8")
    sq=(y.real.astype(np.float64)**2+y.imag.astype(np.float64)**2).sum(axis=0).reshape(1,-1)
    arrays=dict(tags=t.astype("<i2"),gain=g.astype("<f4"),signal_cal=y,energy=sq.astype("<f8"))
    out=BytesIO(); MatFile4Writer(out).put_variables(arrays); blob=out.getvalue()
    rec=read(blob,"<")
    need(list(rec)==list(arrays) and all(rec[k].dtype==a.dtype and rec[k].shape==a.shape and
                                       rec[k].tobytes()==a.tobytes() for k,a in arrays.items()),"original MATLAB v4 reread")
    return dict(source_sha256=sha256(raw).hexdigest(),output_sha256=sha256(blob).hexdigest(),base64=b64encode(blob).decode("ascii"))

def run(path):
    with ZipFile(path) as z,z.open("source.txt") as f:
        raw=b64decode(f.read(10924),validate=True);need(not f.read(1),"data envelope")
    s=json.dumps(process(raw),sort_keys=True,separators=(",",":"))
    need(len(s.encode("ascii"))+1<=4000,"output envelope")
    print(s)
if __name__=="__main__":run("/work/project.zip")
