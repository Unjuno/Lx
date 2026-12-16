"""Reconcile sensor values and neighboring-gradient readings without a dense matrix."""
from math import isfinite

def infer(c):
    import numpy as np
    from scipy.sparse.linalg import lsmr
    from scipy.sparse.linalg._interface import BoundedOperator
    obs,w,g,s=(c[k] for k in ("obs","w","gradient","edge_weight"))
    n=len(obs)
    lam=c["damp"]; cap=c["maxiter"]
    if not (2<=n<=16 and len(w)==n and len(g)==len(s)==n-1 and type(cap) is int and 1<=cap<=64
            and type(lam) in (float,int) and isfinite(lam) and 0<=lam<=1e3):
        raise ValueError("invalid dimensions, damping or iteration cap")
    if not all(type(v) in (int,float) and isfinite(v) and abs(v)<=1e6 for v in [*obs,*w,*g,*s]):
        raise ValueError("nonfinite or out-of-bound measurement")
    if min(w)<0 or min(s)<=0:
        raise ValueError("point weights must be nonnegative; edge weights must be positive")
    if lam==0 and not any(w):
        return dict(state="unanchored")
    w,s=np.asarray(w,dtype=float),np.asarray(s,dtype=float)
    rhs=np.r_[w*obs,s*g]
    def matvec(x):
        return np.r_[w*x,s*np.diff(x)]
    def rmatvec(y):
        out=w*y[:n]
        t=s*y[n:]
        out[:-1]-=t
        out[1:]+=t
        return out
    operator=BoundedOperator((2*n-1,n),matvec,rmatvec)
    probe_x=np.arange(1,n+1,dtype=float)
    probe_y=np.arange(1,2*n,dtype=float)
    adjoint_error=abs(float(np.dot(matvec(probe_x),probe_y)-np.dot(probe_x,rmatvec(probe_y))))
    x,code,it,normr,normar,*_=lsmr(operator,rhs,damp=lam,maxiter=cap,atol=1e-12,btol=1e-12)
    if int(code) in (3,6,7):
        return dict(state="iteration-cap" if code==7 else "condition-limit",stop=int(code),iterations=int(it))
    if not all(isfinite(float(v)) for v in [*x,normr,normar,adjoint_error]):
        raise ArithmeticError("nonfinite LSMR result")
    return dict(state="solved",x=x.tolist(),stop=int(code),iterations=int(it),
                residual_norm=float(normr),normal_residual_norm=float(normar),adjoint_error=adjoint_error,
                forward_probe=matvec(probe_x).tolist(),adjoint_probe=rmatvec(probe_y).tolist())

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

KEYS={"obs","w","gradient","edge_weight","damp","maxiter"}

def read_workload(data):
    require(type(data) is bytes and 0<len(data)<=MAX_BYTES,"invalid input bytes")
    p=json.loads(data,parse_float=Decimal,parse_constant=rejected_constant,object_pairs_hook=object_from_pairs)
    require(type(p) is dict and set(p)=={"schema","cases"} and type(p["schema"]) is int
            and p["schema"]==1 and type(p["cases"]) is list and 1<=len(p["cases"])<=8,"invalid cases")
    rows=[]; ids=set(); total=0
    for c in p["cases"]:
        require(type(c) is dict and set(c)=={"id",*KEYS},"invalid case fields")
        i=c["id"];require(type(i) is str and re.fullmatch("[A-Za-z0-9_-]{1,32}",i) and i not in ids,"invalid identifier")
        vals={}
        for k in ("obs","w","gradient","edge_weight"):
            x=c[k];require(type(x) is list and 1<=len(x)<=16,"invalid vector shape")
            vals[k]=[number(v,-1e6,1e6) for v in x]
        n=len(vals["obs"])
        require(2<=n<=16 and len(vals["w"])==n and len(vals["gradient"])==len(vals["edge_weight"])==n-1,
                "dimensions do not agree")
        require(min(vals["w"])>=0 and min(vals["edge_weight"])>0,"invalid weights")
        require(type(c["maxiter"]) is int and 1<=c["maxiter"]<=64,"invalid iteration cap")
        rows.append(dict(id=i,damp=number(c["damp"],0,1e3),maxiter=c["maxiter"],**vals))
        ids.add(i);total+=n
    require(total<=64,"combined reconstruction budget exceeded")
    return rows

def solve(cases):
    import scipy
    from scipy.sparse.linalg import lsmr
    return dict(schema=1,outcome="passed",scipy=scipy.__version__,api_module=lsmr.__module__,
                cases=[dict(id=c["id"],**infer(c)) for c in cases])
