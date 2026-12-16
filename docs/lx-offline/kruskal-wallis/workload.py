"""Original SciPy Kruskal–Wallis inference through the unchanged upstream SciPy stats API."""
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
    rows=[];ids=set()
    for c in p["cases"]:
        require(type(c) is dict and set(c)=={"id","groups"},"invalid case")
        i=c["id"]; g=c["groups"]
        require(type(i) is str and re.fullmatch("[A-Za-z0-9_-]{1,32}",i) and i not in ids,"invalid identifier")
        require(type(g) is list and len(g) in (2,3) and all(type(a) is list and 1<=len(a)<=24 for a in g),"expected two or three nonempty groups")
        groups=[[number(v,-1e6,1e6) for v in a] for a in g]
        rows.append(dict(id=i,groups=groups));ids.add(i)
    return rows

def solve(cases):
    import scipy
    from scipy.stats import kruskal
    rows=[]
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore",category=RuntimeWarning)
        for c in cases:
            r=kruskal(*c["groups"])
            h,p=float(r.statistic),float(r.pvalue)
            ok=isfinite(h) and isfinite(p)
            require((ok and 0<=p<=1) or (not isfinite(h) and not isfinite(p)),"inconsistent inference")
            rows.append(dict(id=c["id"],state="ok" if ok else "undefined",h=h if ok else None,pvalue=p if ok else None))
    return dict(schema=1,outcome="passed",scipy=scipy.__version__,api_module=kruskal.__module__,cases=rows)
