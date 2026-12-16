"""Data-only original SciPy finite-difference workflow."""
import json, re
from decimal import Decimal as D
from math import isfinite

MAX_BYTES=8192
MODELS={"exp-response","log-response"}

def require(ok, detail):
    if not ok: raise ValueError(detail)

def duplicates(items):
    data={}
    for k,v in items:
        require(k not in data, "duplicate key")
        data[k]=v
    return data

def reject(_):
    raise ValueError("nonfinite constant")

def read_workload(raw):
    require(type(raw) is bytes and 0<len(raw)<=MAX_BYTES, "input size")
    o=json.loads(raw,parse_float=D,parse_constant=reject,object_pairs_hook=duplicates)
    require(type(o) is dict and set(o)=={"schema","cases"} and type(o["schema"]) is int and o["schema"]==1 and
            type(o["cases"]) is list and 1<=len(o["cases"])<=8, "invalid workload")
    ids=set()
    for c in o["cases"]:
        require(type(c) is dict and set(c)=={"id","model","amplitude","rate","time"}, "invalid case")
        i=c["id"]
        require(type(i) is str and re.fullmatch(r"[a-z0-9-]{1,32}",i) and i not in ids, "invalid id")
        ids.add(i)
        require(type(c["model"]) is str and c["model"] in MODELS, "unknown model")
        for key,lo,hi in (("amplitude",0,100),("rate",D("0.01"),20),("time",0,4)):
            v=c[key]
            require(type(v) in (D,int) and lo<=v<=hi, "input domain")
    return o["cases"]

def solve(cases):
    import numpy as np
    import scipy
    from scipy.differentiate import derivative
    rows=[]
    for c in cases:
        t,k,a=map(float,(c["time"],c["rate"],c["amplitude"]))
        bds=[t,t]; neval=0
        direction=1 if t<0.125 else (-1 if t>3.875 else 0)
        def f(z):
            nonlocal neval
            require(bool(np.all(np.isfinite(z)&(0<=z)&(z<=4))), "stencil left model domain")
            bds[0]=min(bds[0],float(np.min(z)))
            bds[1]=max(bds[1],float(np.max(z)))
            neval+=int(np.size(z))
            return -a*np.expm1(-k*z) if c["model"]=="exp-response" else a*np.log1p(k*z)
        r=derivative(f,t,initial_step=.125,step_direction=direction,maxiter=8,
                     tolerances={"atol":1e-11,"rtol":1e-10})
        derivative_value=float(r.df) if bool(r.success) and isfinite(float(r.df)) else None
        error=float(r.error) if isfinite(float(r.error)) else None
        rows.append(dict(id=c["id"],status=int(r.status),df=derivative_value,error=error,
                         direction=direction,sample_min=bds[0],sample_max=bds[1],samples=neval,nfev=int(r.nfev)))
    return dict(schema=1,outcome="passed",scipy=scipy.__version__,api_module=derivative.__module__,cases=rows)
