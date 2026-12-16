"""Two-cohort right-censored log-rank inference through the unchanged upstream SciPy stats API."""
from decimal import Decimal
from math import isfinite
import json
import re
import warnings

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

def read_workload(data):
    require(type(data) is bytes and 0<len(data)<=MAX_BYTES,"invalid input bytes")
    p=json.loads(data,parse_float=Decimal,parse_constant=rejected_constant,object_pairs_hook=object_from_pairs)
    require(type(p) is dict and set(p)=={"schema","cases"} and type(p["schema"]) is int
            and p["schema"]==1 and type(p["cases"]) is list and 1<=len(p["cases"])<=8,"invalid cases")
    rows=[];ids=set(); nb=0
    for c in p["cases"]:
        require(type(c) is dict and set(c)=={"id","x","y","alternative"},"invalid fields")
        i=c["id"];alt=c["alternative"]
        require(type(i) is str and re.fullmatch("[A-Za-z0-9_-]{1,32}",i) and i not in ids,"invalid id")
        require(alt in ("two-sided","less","greater"),"invalid alternative")
        def cohort(v):
            require(type(v) is list and len(v)==2 and all(type(a) is list for a in v)
                    and 1<=len(v[0])+len(v[1])<=32,"invalid cohort")
            return [[number(x,0,1e6) for x in a] for a in v]
        x,y=cohort(c["x"]),cohort(c["y"])
        nb+=len(set(x[0]+y[0]))
        rows.append(dict(id=i,x=x,y=y,alternative=alt));ids.add(i)
    require(nb<=40,"event-time output budget exceeded")
    return rows

def solve(cases):
    import scipy
    import numpy as np
    from scipy.stats import CensoredData, ecdf, logrank
    import bisect
    rows=[]
    for c in cases:
        x,y=(CensoredData(uncensored=a,right=b) for a,b in (c["x"],c["y"]))
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore",category=RuntimeWarning)
            r=logrank(x,y,alternative=c["alternative"])
        xcurve,ycurve=(ecdf(a).sf for a in (x,y))
        combined=ecdf(CensoredData(uncensored=np.concatenate((x._uncensored,y._uncensored)),
                                   right=np.concatenate((x._right,y._right)))).sf
        risk=[]
        for t,d in zip(combined.quantiles,combined._d,strict=True):
            if d:
                nx=int([*xcurve._n,0][bisect.bisect_left(xcurve.quantiles,t)])
                ny=int([*ycurve._n,0][bisect.bisect_left(ycurve.quantiles,t)])
                risk.append([float(t),nx,ny,int(d)])
        s,p=float(r.statistic),float(r.pvalue)
        ok=isfinite(s) and isfinite(p)
        require((ok and 0<=p<=1) or (not isfinite(s) and not isfinite(p)),"inconsistent inference")
        rows.append(dict(id=c["id"],state="ok" if ok else "undefined",
                         z=s if ok else None,pvalue=p if ok else None,risk=risk))
    return dict(schema=1,outcome="passed",scipy=scipy.__version__,api_module=logrank.__module__,cases=rows)
