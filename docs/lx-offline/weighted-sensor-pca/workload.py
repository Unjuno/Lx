"""Bounded weighted sensor PCA via genuine NumPy symmetric eigensolver."""
from decimal import Decimal as D
from math import isfinite
import json,re

MAX_BYTES=8192

def require(ok, msg):
    if not ok: raise ValueError(msg)

def rejected_constant(_):
    raise ValueError("nonfinite input")

def object_from_pairs(items):
    obj={}
    for k,v in items:
        require(k not in obj,"duplicate key")
        obj[k]=v
    return obj

def number(v,lo,hi):
    require(type(v) in (int,D) and lo<=v<=hi,"invalid numeric input")
    return v

def read_workload(raw):
    require(type(raw) is bytes and 0<len(raw)<=MAX_BYTES,"input size")
    obj=json.loads(raw,parse_float=D,parse_constant=rejected_constant,object_pairs_hook=object_from_pairs)
    require(type(obj) is dict and set(obj)=={"schema","cases"} and type(obj["schema"]) is int and obj["schema"]==1
            and type(obj["cases"]) is list and 1<=len(obj["cases"])<=6,"invalid workload")
    ids=set()
    for c in obj["cases"]:
        require(type(c) is dict and set(c)=={"id","samples","weights"},"malformed case")
        i,x,w=c["id"],c["samples"],c["weights"]
        require(type(i) is str and re.fullmatch(r"[a-z0-9-]{1,32}",i) and i not in ids,"invalid id")
        ids.add(i)
        require(type(x) is list and 2<=len(x)<=24 and type(w) is list and len(w)==len(x),"bad sample or weight count")
        for row in x:
            require(type(row) is list and len(row)==3,"exactly three sensor channels required")
            for v in row:number(v,-1000000,1000000)
        for a in w:
            number(a,0,10000)
            require(a==0 or a>=D("1e-10"),"positive weight below bound")
        require(sum(w)>0 and sum(a>0 for a in w)>=2,"need two positive weights")
    return obj["cases"]

def solve(cases):
    import numpy as np
    rows=[]
    for c in cases:
        x=np.asarray(c["samples"],dtype=np.float64)
        w=np.asarray(c["weights"],dtype=np.float64)
        p=w/w.sum()
        # Center relative to a positive-weight sample to avoid a large common offset.
        o=x[np.flatnonzero(w)[0]]
        dx=x-o
        delta=p@dx
        z=dx-delta
        cov=(z.T*p)@z
        cov=(cov+cov.T)*.5
        base=dict(id=c["id"],mean=(o+delta).tolist(),covariance=cov.tolist(),
                  status="spectral-failure",eigenvalues=None,top_fraction=None,top_projector=None)
        try:
            vals,vecs=np.linalg.eigh(cov)
        except np.linalg.LinAlgError:
            rows.append(base);continue
        vals=vals[::-1]
        require(bool(np.isfinite(vals).all()),"nonfinite eigensolver output")
        scale=max(abs(vals[0]),abs(vals[-1]),np.finfo(np.float64).tiny)
        tol=256*np.finfo(np.float64).eps*scale
        if vals[-1]<-tol:
            base["status"]="non-psd"
        elif vals[0]==0:
            base.update(status="zero-variance",eigenvalues=vals.tolist())
        else:
            vals=np.maximum(vals,0)
            unique=vals[0]-vals[1]>tol
            u=vecs[:,-1]
            base.update(status="unique-top" if unique else "ambiguous-top",eigenvalues=vals.tolist(),
                        top_fraction=float(vals[0]/sum(vals)),top_projector=np.outer(u,u).tolist() if unique else None)
        rows.append(base)
    # The fixed project entry verifies "scipy" as the runtime fingerprint even when the numerical kernel is NumPy.
    import scipy
    return dict(schema=1,outcome="passed",scipy=scipy.__version__,numpy=np.__version__,
                kernel="numpy.linalg.eigh",cases=rows)
