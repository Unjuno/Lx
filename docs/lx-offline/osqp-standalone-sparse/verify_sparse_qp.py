#!/usr/bin/env python3
"""Independent rational primal, signed dual and KKT check; no solver dependency."""
import argparse
from decimal import Decimal
from fractions import Fraction as Q
import json
from pathlib import Path

EPS=Q(1,10**6)
X=(Q(0),Q(7,5),Q(13,5))
Y=(Q(12,5),Q(-32,5),Q(0),Q(0))
MINIMUM=Q(26,5)
TARGET=(-2,2,3)
WEIGHT=(1,2,3)

def require(ok,msg):
    if not ok:raise ValueError(msg)

def number(x):
    require(type(x) in (Decimal,int),"non-numerical value")
    if isinstance(x,Decimal):
        require(x.is_finite() and abs(x.adjusted())<=60 and len(x.as_tuple().digits)<=40,
                "nonfinite or oversized decimal")
    return Q(x)

def unique(items):
    d={}
    for k,v in items:
        require(k not in d,"duplicate output key")
        d[k]=v
    return d

def reject_constant(x):
    raise ValueError("inexact constant "+x)

def energy(x):
    return sum(w*(t-a)**2 for w,t,a in zip(WEIGHT,x,TARGET,strict=True))

def kkt(x,y,value):
    gradient=[2*w*(t-a) for w,t,a in zip(WEIGHT,x,TARGET,strict=True)]
    stationarity=[abs(g+y[0]+v) for g,v in zip(gradient,y[1:],strict=True)]
    lower=[max(Q(0),-v)*abs(t) for t,v in zip(x,y[1:],strict=True)]
    upper=[max(Q(0),v)*abs(10-t) for t,v in zip(x,y[1:],strict=True)]
    return {
        "constraint":max(abs(sum(x)-4),max(Q(0),-min(x),max(x)-10)),
        "stationarity":max(stationarity),
        "complementarity":max(lower+upper),
        "value_recomputed":abs(value-energy(x)),
        "value_exact_gap":abs(value-MINIMUM),
        "primal_exact":max(abs(a-b) for a,b in zip(x,X,strict=True)),
        "dual_exact":max(abs(a-b) for a,b in zip(y,Y,strict=True)),
    }

def certify(raw):
    require(0<len(raw)<=2000 and raw.endswith(b"\n") and raw.count(b"\n")==1,"stdout must be one bounded line")
    r=json.loads(raw,parse_float=Decimal,parse_constant=reject_constant,object_pairs_hook=unique)
    require(type(r) is dict and set(r)=={"schema","osqp","status","iter","x","dual","value"},"output schema")
    require((r["schema"],r["osqp"])==("lx.osqp.standalone.sparse.v1","1.0.0"),"unexpected solver identity")
    require(type(r["status"]) is int and r["status"]==1 and
            type(r["iter"]) is int and 0<r["iter"]<=1000,"not solved")
    require(type(r["x"]) is list and type(r["dual"]) is list and
            len(r["x"])==3 and len(r["dual"])==4,"result shape")
    x=list(map(number,r["x"]));y=list(map(number,r["dual"]));v=number(r["value"])
    require(all(z==0 for z in kkt(X,Y,MINIMUM).values()),"internal exact certificate failure")
    err=kkt(x,y,v)
    require(max(err.values())<=EPS,"quadratic certificate failed")
    return {"exact_minimum":str(MINIMUM),"max_absolute_error":str(max(err.values())),
            "residuals":{k:str(v) for k,v in err.items()},"status":"verified"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("stdout",type=Path)
    with p.parse_args().stdout.open("rb") as f:
        print(json.dumps(certify(f.read(2001)),sort_keys=True))
