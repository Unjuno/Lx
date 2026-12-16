"""Monotone inverse surface temperature with original SciPy elementwise root."""
from math import isfinite

def invert(case):
    from scipy.optimize.elementwise import find_root
    import numpy as np
    t0,h,a,q,lo,hi=(case[k] for k in ("reference_k","h","alpha","flux","lo_k","hi_k"))
    if not all(type(v) in (float,int) and isfinite(v) for v in (t0,h,a,q,lo,hi)):
        raise ValueError("all quantities must be finite")
    if not (150<=lo<hi<=1800 and lo<=t0<=hi and 0<=h<=10000 and 0<=a<=1e-6 and abs(q)<=1e7):
        raise ValueError("invalid physical domain")
    if h==a==0:
        return dict(state="unidentifiable")
    def residual(d):
        t=t0+d
        return d*(h+a*(t+t0)*(t*t+t0*t0))-q
    left,right=lo-t0,hi-t0
    bracket=[float(residual(left)),float(residual(right))]
    if not bracket[0]<=0<=bracket[1]:
        return dict(state="outside-bracket")
    if bracket[0]==0 or bracket[1]==0:
        d=left if bracket[0]==0 else right
        return dict(state="bound",delta_k=d,temp_k=t0+d,residual=float(residual(d)))
    r=find_root(residual,(left,right),tolerances=dict(xatol=3e-14,xrtol=2e-15,fatol=0.,frtol=0.),maxiter=100)
    if not r.success or not np.isfinite(r.x):
        raise ArithmeticError("bounded inversion did not converge")
    d=float(r.x)
    return dict(state="solved",delta_k=d,temp_k=t0+d,residual=float(residual(d)),
                evaluations=int(r.nfev))

from decimal import Decimal
from math import isfinite
import json
import re

MAX_BYTES=8192

def require(ok,s):
    if not ok:raise ValueError(s)

def rejected_constant(_):
    raise ValueError("nonfinite input")

def object_from_pairs(items):
    d={}
    for k,v in items:
        require(k not in d,"duplicate key")
        d[k]=v
    return d

def number(x,lo,hi):
    require(type(x) in (Decimal,int),"expected JSON number")
    y=float(x)
    require(isfinite(y) and lo<=y<=hi,"out of bounds")
    return y

UNITS={"temperature":"K","flux":"W/m2","h":"W/(m2*K)","alpha":"W/(m2*K^4)"}
FIELDS=("reference_k","h","alpha","flux","lo_k","hi_k")

def read_workload(data):
    require(type(data) is bytes and 0<len(data)<=MAX_BYTES,"invalid input bytes")
    p=json.loads(data,parse_float=Decimal,parse_constant=rejected_constant,object_pairs_hook=object_from_pairs)
    require(type(p) is dict and set(p)=={"schema","units","cases"} and type(p["schema"]) is int
            and p["schema"]==1 and p["units"]==UNITS and type(p["cases"]) is list
            and 1<=len(p["cases"])<=8,"explicit SI units and bounded cases required")
    rows=[];ids=set()
    for c in p["cases"]:
        require(type(c) is dict and set(c)=={"id",*FIELDS},"invalid case fields")
        i=c["id"];require(type(i) is str and re.fullmatch("[A-Za-z0-9_-]{1,32}",i) and i not in ids,"invalid identifier")
        vals={k:number(c[k],-1e7,1e7) for k in FIELDS}
        ids.add(i); rows.append(dict(id=i,**vals))
    return rows

def solve(cases):
    import scipy
    from scipy.optimize.elementwise import find_root
    out=[dict(id=c["id"],**invert(c)) for c in cases]
    return dict(schema=1,outcome="passed",scipy=scipy.__version__,api_module=find_root.__module__,
                units=UNITS,cases=out)
