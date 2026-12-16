"""Bounded quadrature of a calibrated, nonnegative sampled spectrum."""
from decimal import Decimal as D
from fractions import Fraction as F
import json,re
from math import sqrt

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

def number(x,lo,hi):
    require(type(x) in (int,D) and lo<=x<=hi and (not x or abs(x)>=D("1e-10")),"numeric bounds")

def read_workload(raw):
    require(type(raw) is bytes and 0<len(raw)<=MAX_BYTES,"input bytes")
    o=json.loads(raw,parse_float=D,parse_constant=rejected_constant,object_pairs_hook=object_from_pairs)
    require(type(o) is dict and set(o)=={"schema","cases"} and type(o["schema"]) is int and o["schema"]==1 and
            type(o["cases"]) is list and 1<=len(o["cases"])<=6,"invalid workload")
    ids=set();budget=0
    for c in o["cases"]:
        require(type(c) is dict and set(c)=={"id","center_ghz","offset_ghz","power_uw_per_ghz"},"case fields")
        i,f,x,y=[c[k] for k in ("id","center_ghz","offset_ghz","power_uw_per_ghz")]
        require(type(i) is str and re.fullmatch(r"[a-z0-9-]{1,32}",i) and i not in ids,"invalid id")
        ids.add(i);number(f,0,1000000)
        require(type(x) is list and type(y) is list and len(x)==len(y) and 3<=len(x)<=25
                and len(x)%2==1,"odd Simpson grid size")
        budget+=len(x)
        for a,b in zip(x,y):
            number(a,-1000,1000);number(b,0,1000000)
        h=[F(b)-F(a) for a,b in zip(x,x[1:])]
        require(all(s>=F(1,10**8) for s in h),"offsets must ascend with resolvable spacing")
        require(all(max(a,b)<=2*min(a,b) for a,b in zip(h[::2],h[1::2])),"unbalanced Simpson panel")
    require(budget<=100,"aggregate input envelope")
    return o["cases"]

def solve(cases):
    import scipy
    import numpy as np
    from scipy.integrate import simpson
    rows=[]
    for c in cases:
        x=np.asarray(c["offset_ghz"],dtype=np.float64)
        y=np.asarray(c["power_uw_per_ghz"],dtype=np.float64)
        a=float(simpson(y,x=x))
        if a==0:
            status="unresolved-support" if np.any(y) else "zero-power"
            rows.append(dict(id=c["id"],status=status,area_uw=0,centroid_offset_ghz=None,
                             centroid_ghz=None,rms_width_ghz=None));continue
        require(a>0 and np.isfinite(a),"unrepresentable or zero quadrature support")
        mean=float(simpson(x*y,x=x))/a
        var=float(simpson((x-mean)**2*y,x=x))/a
        require(var>=0 and np.isfinite(var),"invalid quadrature variance")
        rows.append(dict(id=c["id"],status="ok",area_uw=a,centroid_offset_ghz=mean,
                         centroid_ghz=float(c["center_ghz"])+mean,rms_width_ghz=sqrt(var)))
    return dict(schema=1,outcome="passed",scipy=scipy.__version__,kernel=simpson.__module__+"."+simpson.__name__,cases=rows)
