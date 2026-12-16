"""Original SciPy graph Laplacian through the unchanged upstream SciPy stats API."""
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
    rows=[];ids=set(); budget=0
    flags={"normalize","out_degree","symmetrize"}
    for c in p["cases"]:
        require(type(c) is dict and set(c)=={"id","graph","probe",*flags},"invalid case")
        i=c["id"];require(type(i) is str and re.fullmatch("[A-Za-z0-9_-]{1,32}",i) and i not in ids,"invalid identifier")
        g=c["graph"]; x=c["probe"]
        require(type(g) is list and 1<=len(g)<=12 and all(type(r) is list and len(r)==len(g) for r in g),"square graph required")
        require(type(x) is list and len(x)==len(g) and type(x[0]) is list and 1<=len(x[0])<=4
                and all(type(r) is list and len(r)==len(x[0]) for r in x),"invalid probe shape")
        require(all(type(c[k]) is bool for k in flags),"flags must be boolean")
        g=[[number(v,0,1e6) for v in row] for row in g]
        x=[[number(v,-1e6,1e6) for v in row] for row in x]
        rows.append(dict(id=i,graph=g,probe=x,**{k:c[k] for k in sorted(flags)}));ids.add(i)
        n=len(g);budget+=n*(n+len(x[0])+2)
    require(budget<=180,"combined output budget exceeded")
    return rows

def solve(cases):
    import scipy
    from scipy.sparse.csgraph import compare_forms
    from scipy.sparse.csgraph._laplacian import laplacian
    out=[]
    for c in cases:
        L,d,ap,d2=compare_forms(c["graph"],c["probe"],**{k:c[k] for k in ("normalize","out_degree","symmetrize")})
        out.append(dict(id=c["id"],laplacian=L.tolist(),degree_scale=d.tolist(),applied=ap.tolist(),
                        function_scale=d2.tolist()))
    ans=dict(schema=1,outcome="passed",scipy=scipy.__version__,api_module=laplacian.__module__,cases=out)
    require(len(json.dumps(ans,allow_nan=False).encode())<=3800,"result exceeds safe output envelope")
    return ans
