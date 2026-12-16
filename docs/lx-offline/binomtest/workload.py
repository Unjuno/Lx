"""Exact binomial inference through the unchanged upstream SciPy stats API."""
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
    rows=[];ids=set()
    for c in p["cases"]:
        require(type(c) is dict and set(c)=={"id","k","n","p","alternative","confidence"},"invalid case")
        a=c["id"];k=c["k"];n=c["n"]
        require(type(a) is str and re.fullmatch("[A-Za-z0-9_-]{1,32}",a) and a not in ids,"invalid identifier")
        require(type(k) is int and type(n) is int and 0<=k<=n<=64 and n>0,"invalid count")
        alt=c["alternative"]
        require(alt in ("two-sided","less","greater"),"invalid alternative")
        ids.add(a)
        rows.append(dict(id=a,k=k,n=n,p=number(c["p"],0,1),alternative=alt,confidence=number(c["confidence"],.8,.99)))
    return rows

def solve(cases):
    import scipy
    from scipy.stats import binomtest
    rows=[]
    for c in cases:
        r=binomtest(c["k"],c["n"],c["p"],alternative=c["alternative"])
        exact=r.proportion_ci(confidence_level=c["confidence"],method="exact")
        wilson=r.proportion_ci(confidence_level=c["confidence"],method="wilson")
        row=dict(id=c["id"],statistic=float(r.statistic),pvalue=float(r.pvalue),
                 exact=[float(exact.low),float(exact.high)],wilson=[float(wilson.low),float(wilson.high)],state="ok")
        require(all(isfinite(x) and 0<=x<=1 for x in [row["statistic"],row["pvalue"],*row["exact"],*row["wilson"]]),
                "nonfinite inference result")
        rows.append(row)
    return dict(schema=1,outcome="passed",scipy=scipy.__version__,
                api_module=binomtest.__module__,cases=rows)
