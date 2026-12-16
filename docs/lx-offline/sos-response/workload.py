"""Original SciPy digital SOS response through the unchanged upstream SciPy stats API."""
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
            and p["schema"]==1 and type(p["cases"]) is list and 1<=len(p["cases"])<=5,"invalid cases")
    rows=[];ids=set();total=0
    for c in p["cases"]:
        require(type(c) is dict and set(c)=={"id","sos","fs","freq"},"invalid case")
        i=c["id"];fs=number(c["fs"],1.,1e7);s=c["sos"];f=c["freq"]
        require(type(i) is str and re.fullmatch("[A-Za-z0-9_-]{1,32}",i) and i not in ids,"invalid identifier")
        require(type(f) is list and 1<=len(f)<=32,"explicit frequency grid required")
        require(type(s) is list and 1<=len(s)<=8 and all(type(r) is list and len(r)==6 for r in s),"invalid SOS")
        sos=[[number(v,-1e7,1e7) for v in r] for r in s]
        freq=[number(v,0.,fs/2) for v in f]
        total+=len(freq)
        rows.append(dict(id=i,sos=sos,freq=freq,fs=fs));ids.add(i)
    require(total<=48,"combined frequency budget exceeded")
    return rows

def solve(cases):
    import scipy
    from scipy.signal import freqz_sos
    rows=[]
    for c in cases:
        w,h=freqz_sos(c["sos"],worN=c["freq"],fs=c["fs"])
        pair=[[float(v.real),float(v.imag)] for v in h]
        require(all(isfinite(a) and isfinite(b) for a,b in pair),"nonfinite filter response")
        rows.append(dict(id=c["id"],hz=w.tolist(),response=pair))
    return dict(schema=1,outcome="passed",scipy=scipy.__version__,api_module=freqz_sos.__module__,cases=rows)
