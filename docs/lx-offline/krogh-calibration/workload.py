"""Original SciPy Krogh/Hermite calibration through the unchanged upstream SciPy stats API."""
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

def read_workload(data):
    require(type(data) is bytes and 0<len(data)<=MAX_BYTES,"invalid input bytes")
    p=json.loads(data,parse_float=Decimal,parse_constant=rejected_constant,object_pairs_hook=object_from_pairs)
    require(type(p) is dict and set(p)=={"schema","cases"} and type(p["schema"]) is int
            and p["schema"]==1 and type(p["cases"]) is list and 1<=len(p["cases"])<=8,"invalid cases")
    rows=[];ids=set();out=0
    def vec(v,max_size):
        require(type(v) is list and 1<=len(v)<=max_size,"invalid vector")
        return [number(x,-1e7,1e7) for x in v]
    for c in p["cases"]:
        require(type(c) is dict and set(c)=={"id","xi","yi","query"},"invalid case fields")
        i=c["id"];require(type(i) is str and re.fullmatch("[A-Za-z0-9_-]{1,32}",i) and i not in ids,"invalid identifier")
        xi=vec(c["xi"],8); yi=vec(c["yi"],8); q=vec(c["query"],16)
        require(len(xi)==len(yi) and 2<=len(xi),"length mismatch")
        rows.append(dict(id=i,xi=xi,yi=yi,query=q));ids.add(i);out+=len(q)
    require(out<=40,"combined query budget exceeded")
    return rows

def solve(cases):
    import scipy
    from scipy.interpolate import calibrate,KroghInterpolator
    results=[]
    known={"normalize node coordinates to [-1,1]":"normalize",
           "sorted nodes with at most three contiguous constraints per site required":"node-order-or-repeat",
           "distinct sites need separation at least 1/128":"site-separation",
           "extrapolation is not supported":"extrapolation"}
    for c in cases:
        try:v=calibrate(c["xi"],c["yi"],c["query"])
        except ValueError as e:
            if str(e) not in known:raise
            results.append(dict(id=c["id"],state="refused",reason=known[str(e)]))
        else:results.append(dict(id=c["id"],state="ok",derivatives=v.tolist()))
    return dict(schema=1,outcome="passed",scipy=scipy.__version__,api_module=KroghInterpolator.__module__,cases=results)
