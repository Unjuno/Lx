"""Exact contingency-table inference through the unchanged upstream SciPy stats API."""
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

def read_workload(data):
    require(type(data) is bytes and 0<len(data)<=MAX_BYTES,"invalid input bytes")
    p=json.loads(data,parse_float=Decimal,parse_constant=rejected_constant,object_pairs_hook=object_from_pairs)
    require(type(p) is dict and set(p)=={"schema","cases"} and type(p["schema"]) is int
            and p["schema"]==1 and type(p["cases"]) is list and 1<=len(p["cases"])<=8,"invalid cases")
    rows=[];ids=set()
    for c in p["cases"]:
        require(type(c) is dict and set(c)=={"id","table","alternative"},"invalid case")
        a=c["id"]; t=c["table"]; alt=c["alternative"]
        require(type(a) is str and re.fullmatch("[A-Za-z0-9_-]{1,32}",a) and a not in ids,"invalid identifier")
        require(type(t) is list and len(t)==2 and all(type(r) is list and len(r)==2 for r in t),"expected 2x2 table")
        require(all(type(x) is int and 0<=x<=64 for r in t for x in r) and sum(map(sum,t))<=128,"integer count out of bounds")
        require(alt in ("two-sided","less","greater"),"invalid alternative")
        ids.add(a);rows.append(dict(id=a,table=t,alternative=alt))
    return rows

def solve(cases):
    import scipy
    from scipy.stats import fisher_exact
    rows=[]
    for c in cases:
        r=fisher_exact(c["table"],alternative=c["alternative"])
        p=float(r.pvalue); v=float(r.statistic)
        require(isfinite(p) and 0<=p<=1,"nonfinite p-value")
        state="undefined" if v!=v else "infinite" if v==float("inf") else "finite"
        require(state!="finite" or isfinite(v) and v>=0,"invalid odds ratio")
        rows.append(dict(id=c["id"],pvalue=p,odds_ratio=v if state=="finite" else None,odds_state=state))
    return dict(schema=1,outcome="passed",scipy=scipy.__version__,api_module=fisher_exact.__module__,cases=rows)
