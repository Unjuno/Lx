"""Strict bounded scientific banded systems, using original SciPy LAPACK."""
from decimal import Decimal as D
import json,re

MAX_BYTES=8192

def require(ok,msg):
    if not ok: raise ValueError(msg)

def rejected_constant(_):
    raise ValueError("nonfinite input")

def object_from_pairs(items):
    d={}
    for k,v in items:
        require(k not in d,"duplicate key")
        d[k]=v
    return d

def validate_number(x):
    require(type(x) in (int,D) and abs(x)<=10000 and (x==0 or abs(x)>=D("1e-10")),"value outside bounds")

def read_workload(raw):
    require(type(raw) is bytes and 0<len(raw)<=MAX_BYTES,"input size")
    p=json.loads(raw,parse_float=D,parse_constant=rejected_constant,object_pairs_hook=object_from_pairs)
    require(type(p) is dict and set(p)=={"schema","cases"} and type(p["schema"]) is int and p["schema"]==1 and
            type(p["cases"]) is list and 1<=len(p["cases"])<=6,"invalid workload")
    ids=set();budget=0
    for c in p["cases"]:
        require(type(c) is dict and set(c)=={"id","kind","n","lower","upper","bands","rhs"},"bad case")
        i,k,n,l,u=c["id"],c["kind"],c["n"],c["lower"],c["upper"]
        require(type(i) is str and re.fullmatch(r"[a-z0-9-]{1,32}",i) and i not in ids,"invalid id");ids.add(i)
        require(type(k) is str and k in ("general","symmetric-lower","symmetric-upper"),"unexpected solver")
        require(type(n) is int and 3<=n<=24 and type(l) is int and type(u) is int and 0<=l<=2 and 0<=u<=2
                and l+u>=1,"bounds on matrix shape")
        require(k=="general" or (u==0 if k=="symmetric-lower" else l==0),"symmetric storage needs one triangle")
        bands=c["bands"]; rhs=c["rhs"]
        require(type(bands) is list and len(bands)==l+u+1,"missing bands")
        for off,b in zip(range(-l,u+1),bands):
            require(type(b) is list and len(b)==n-abs(off),"length of band")
            for val in b:validate_number(val)
        require(type(rhs) is list and len(rhs)==n and type(rhs[0]) is list and 1<=len(rhs[0])<=3,"RHS shape")
        for row in rhs:
            require(type(row) is list and len(row)==len(rhs[0]),"RHS shape")
            for val in row:validate_number(val)
        budget+=n*len(rhs[0])
    require(budget<=72,"combined output bound")
    return p["cases"]

def solve(cases):
    import scipy
    from scipy.linalg import solve_banded,solveh_banded
    import numpy as np
    results=[]
    for c in cases:
        i,k,n,l,u=c["id"],c["kind"],c["n"],c["lower"],c["upper"]
        ab=np.zeros((l+u+1,n))
        for off,b in zip(range(-l,u+1),c["bands"]):
            j=max(off,0)
            ab[u-off,j:j+len(b)]=b
        rhs=np.asarray(c["rhs"],dtype=np.float64)
        kernel=("gtsv" if (l,u)==(1,1) else "gbsv") if k=="general" else ("ptsv" if l+u==1 else "pbsv")
        try:
            if k=="general":
                x=solve_banded((l,u),ab,rhs)
            else:
                x=solveh_banded(ab,rhs,lower=k=="symmetric-lower")
        except np.linalg.LinAlgError:
            results.append(dict(id=i,kernel=kernel,status="singular" if k=="general" else "not-positive-definite",solution=None));continue
        if not np.isfinite(x).all():
            results.append(dict(id=i,kernel=kernel,status="nonfinite-solution",solution=None));continue
        results.append(dict(id=i,kernel=kernel,status="solved",solution=x.tolist()))
    return dict(schema=1,outcome="passed",scipy=scipy.__version__,api_modules=[solve_banded.__module__,solveh_banded.__module__],cases=results)
