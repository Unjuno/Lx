"""Kaplan–Meier survival inference through the unchanged upstream SciPy stats API."""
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
            and p["schema"]==1 and type(p["cases"]) is list and 1<=len(p["cases"])<=4,"invalid cases")
    out=[];ids=set()
    for c in p["cases"]:
        require(type(c) is dict and set(c)=={"id","events","censored","query"},"invalid case")
        i=c["id"]; a=c["events"]; b=c["censored"]; q=c["query"]
        require(type(i) is str and re.fullmatch("[A-Za-z0-9_-]{1,32}",i) and i not in ids,"invalid id")
        require(all(type(x) is list for x in (a,b,q)) and 1<=len(a)+len(b)<=8 and 1<=len(q)<=8,"invalid size")
        data=[list(map(lambda x:number(x,0,1e6),t)) for t in (a,b,q)]
        out.append(dict(id=i,events=data[0],censored=data[1],query=data[2]));ids.add(i)
    require(sum(len(c['events'])+len(c['censored']) for c in out)<=18,"combined observation budget exceeded")
    return out

def finite_or_missing(x):
    v=float(x)
    if v!=v:return None
    require(isfinite(v) and 0<=v<=1,"invalid probability")
    return v

def solve(cases):
    import scipy
    from scipy.stats import ecdf,CensoredData
    out=[]
    for c in cases:
        r=ecdf(CensoredData(uncensored=c["events"],right=c["censored"]))
        sf=r.sf
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore",category=RuntimeWarning)
            cis={m:sf.confidence_interval(.95,method=m) for m in ("linear","log-log")}
        out.append(dict(id=c["id"],times=sf.quantiles.tolist(),risk=sf._n.tolist(),deaths=sf._d.tolist(),
                        survival=sf.probabilities.tolist(),cdf=r.cdf.probabilities.tolist(),
                        query=sf.evaluate(c["query"]).tolist(),
                        intervals={k:[[finite_or_missing(x),finite_or_missing(y)] for x,y in
                                     zip(v.low.probabilities,v.high.probabilities,strict=True)]
                                   for k,v in cis.items()}))
    return dict(schema=1,outcome="passed",scipy=scipy.__version__,api_module=ecdf.__module__,cases=out)
