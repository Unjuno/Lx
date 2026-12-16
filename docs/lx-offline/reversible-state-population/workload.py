"""Reversible continuous-time state populations via NumPy's symmetric eigensolver."""
from decimal import Decimal as D
from fractions import Fraction as F
import json,re

MAX_BYTES=8192

def require(ok,msg):
    if not ok:raise ValueError(msg)

def rejected_constant(_):
    raise ValueError("nonfinite")

def object_from_pairs(items):
    d={}
    for k,v in items:
        require(k not in d,"duplicate key")
        d[k]=v
    return d

def positive(x,lo,hi):
    require(type(x) in (int,D) and D(lo)<=x<=D(hi) and (x==0 or abs(x)>=D("1e-10")),"domain")

def read_workload(raw):
    require(type(raw) is bytes and 0<len(raw)<=MAX_BYTES,"input size")
    o=json.loads(raw,parse_float=D,parse_constant=rejected_constant,object_pairs_hook=object_from_pairs)
    require(type(o) is dict and set(o)=={"schema","cases"} and type(o["schema"]) is int and o["schema"]==1 and
            type(o["cases"]) is list and 1<=len(o["cases"])<=6,"invalid workload")
    ids=set();budget=0
    for c in o["cases"]:
        require(type(c) is dict and set(c)=={"id","state_masses","conductance","initial","time_s"},"invalid case")
        i,m,g,x,t=[c[k] for k in ("id","state_masses","conductance","initial","time_s")]
        require(type(i) is str and re.fullmatch(r"[a-z0-9-]{1,32}",i) and i not in ids,"invalid id");ids.add(i)
        require(type(m) is list and 2<=len(m)<=6,"state count")
        n=len(m);budget+=n*n+2*n
        require(type(g) is list and len(g)==n and type(x) is list and len(x)==n,"invalid shape")
        for v in m:positive(v,"0.01",100)
        for v in x:positive(v,0,1)
        require(sum(map(F,x))==1,"initial population must sum to one exactly")
        positive(t,0,100)
        for row in g:
            require(type(row) is list and len(row)==n,"invalid conductance shape")
            for v in row:positive(v,0,100)
        require(all(g[j][j]==0 and all(g[j][k]==g[k][j] for k in range(n)) for j in range(n)),
                "conductance must be symmetric with zero diagonal")
        require(max(sum(map(F,row))/F(v) for row,v in zip(g,m))*F(t)<=24,"rate-time envelope")
    require(budget<=105,"aggregate output envelope")
    return o["cases"]

def solve(cases):
    import scipy
    import numpy as np
    rows=[]
    for c in cases:
        m=np.asarray(c["state_masses"],dtype=np.float64)
        g=np.asarray(c["conductance"],dtype=np.float64)
        h=np.sqrt(m); root=h[:,None]*h[None,:]
        S=g/root
        S[np.diag_indices(len(m))]=-g.sum(axis=1)/m
        t=float(c["time_s"]); p=np.asarray(c["initial"],dtype=np.float64)
        if t==0 or not np.any(g):
            P=np.eye(len(m))
        else:
            try:
                z,V=np.linalg.eigh(S)
            except np.linalg.LinAlgError:
                rows.append(dict(id=c["id"],status="eigensolver-failure"));continue
            scale=max(float(np.max(np.abs(z))),np.finfo(np.float64).tiny)
            if not np.isfinite(z).all() or z[-1]>128*np.finfo(np.float64).eps*scale:
                rows.append(dict(id=c["id"],status="invalid-spectrum"));continue
            z=np.minimum(z,0)
            if float(-z[0])*t<=.5:
                B=np.eye(len(m))+(V*np.expm1(z*t))@V.T
            else:
                B=(V*np.exp(z*t))@V.T
            P=B*h[None,:]/h[:,None]
        if np.min(P)<-2e-12 or np.max(np.abs(P.sum(axis=1)-1))>2e-12:
            rows.append(dict(id=c["id"],status="invalid-probabilities"));continue
        rows.append(dict(id=c["id"],status="ok",transition=P.tolist(),population=(p@P).tolist(),
                         stationary=(m/m.sum()).tolist()))
    return dict(schema=1,outcome="passed",scipy=scipy.__version__,numpy=np.__version__,kernel="numpy.linalg.eigh",cases=rows)
