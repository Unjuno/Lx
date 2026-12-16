"""Steady one-dimensional hydraulic head with typed little-endian NPY inputs."""
from ast import literal_eval
import base64
from decimal import Decimal
from hashlib import sha256
from io import BytesIO
import json,re,struct

MAX_BYTES=8192

def require(ok,msg):
    if not ok:raise ValueError(msg)

def rejected_constant(_):
    raise ValueError("nonfinite input")

def object_from_pairs(items):
    d={}
    for k,v in items:
        require(k not in d,"duplicate key")
        d[k]=v
    return d

def decode_npy(s):
    require(type(s) is str and 1<=len(s)<=512,"NPY base64 size")
    b=base64.b64decode(s,validate=True)
    require(base64.b64encode(b).decode("ascii")==s and 12<=len(b)<=320 and b[:8]==b"\x93NUMPY\x01\x00",
            "only canonical NPY v1.0")
    h=int.from_bytes(b[8:10],"little")
    require(16<=h<=192 and (10+h)%16==0 and 10+h<=len(b) and b[9+h:10+h]==b"\n","header size or alignment")
    header_text=b[10:10+h].decode("ascii")
    require(re.fullmatch(r"\{'descr': '<i2', 'fortran_order': False, 'shape': \([0-9]{1,2}, 2\), \} *\n",header_text),
            "noncanonical shape/dtype/C layout")
    header=literal_eval(header_text)
    n=header["shape"][0]
    require(3<=n<=8 and len(b)==10+h+4*n,"NPY size mismatch")
    c=[]; inflow=[]
    for v,r in struct.iter_unpack("<hh",b[10+h:]):
        require(0<=v<=10000 and -100<=r<=100,"conductance or inflow bound")
        c.append(v);inflow.append(r)
    require(inflow[-1]==0 and c.count(0)<=2,"last source must be zero; at most two closed edges")
    return b,c,inflow[:-1]

def read_workload(raw):
    require(type(raw) is bytes and 0<len(raw)<=MAX_BYTES,"input size")
    o=json.loads(raw,parse_float=Decimal,parse_constant=rejected_constant,object_pairs_hook=object_from_pairs)
    require(type(o) is dict and set(o)=={"schema","cases"} and type(o["schema"]) is int and o["schema"]==1 and
            type(o["cases"]) is list and 1<=len(o["cases"])<=6,"invalid workload")
    ids=set();budget=0
    for c in o["cases"]:
        require(type(c) is dict and set(c)=={"id","left_mm","right_mm","hydraulic_npy_base64"},"case fields")
        i,l,r,b=[c[k] for k in ("id","left_mm","right_mm","hydraulic_npy_base64")]
        require(type(i) is str and re.fullmatch(r"[a-z0-9-]{1,32}",i) and i not in ids,"invalid ID");ids.add(i)
        require(type(l) is int and type(r) is int and abs(l)<=100000 and abs(r)<=100000,"head bound in mm")
        _,data,_=decode_npy(b);budget+=len(data)
    require(budget<=32,"total output cap")
    return o["cases"]

def solve(cases):
    import numpy as np
    import scipy
    from scipy.linalg import solve_banded
    rows=[]
    for c in cases:
        raw,parsed,parsed_r=decode_npy(c["hydraulic_npy_base64"])
        packed=np.load(BytesIO(raw),allow_pickle=False,max_header_size=192)
        edges=packed[:,0].astype(np.float64); r=packed[:-1,1].astype(np.float64)
        require(edges.tolist()==parsed and r.tolist()==parsed_r,"independent NPY validation mismatch")
        n=len(r); barriers=np.flatnonzero(edges==0)
        row=dict(id=c["id"],status=None,input_npy_sha256=sha256(raw).hexdigest(),
                 output_npy_base64=None,output_npy_sha256=None,head_count=n+2,flow_count=n+1)
        left,right=c["left_mm"],c["right_mm"]
        if len(barriers)==2:
            j,k=map(int,barriers)
            row["status"]="closed-island-unbalanced" if np.sum(r[j:k]) else "closed-island-unanchored"
            rows.append(row);continue
        band=np.zeros((3,n));band[1]=edges[:-1]+edges[1:];band[0,1:]=-edges[1:-1];band[2,:-1]=-edges[1:-1]
        b=r.copy();b[0]+=edges[0]*left;b[-1]+=edges[-1]*right
        internal=solve_banded((1,1),band,b)
        heads=np.r_[left,internal,right]
        flux=edges*(heads[:-1]-heads[1:])
        require(bool(np.all(np.isfinite(heads)) and np.all(np.isfinite(flux))),"nonfinite solution")
        data=BytesIO()
        np.save(data,np.asarray(np.r_[heads,flux],dtype="<f8"),allow_pickle=False)
        out=data.getvalue()
        row.update(status="solved",output_npy_base64=base64.b64encode(out).decode("ascii"),
                   output_npy_sha256=sha256(out).hexdigest())
        rows.append(row)
    return dict(schema=1,outcome="passed",scipy=scipy.__version__,numpy=np.__version__,
                kernel=solve_banded.__module__+"."+solve_banded.__name__,cases=rows)
