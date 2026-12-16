"""Audit mean-interval calibration with original SciPy distribution ufuncs."""
from decimal import Decimal
from math import isfinite
import json
MAX_BYTES=8192

def require(ok,msg):
    if not ok:raise ValueError(msg)

def rejected_constant(_):
    raise ValueError("nonfinite")

def object_from_pairs(items):
    d={}
    for k,v in items:
        require(k not in d,"duplicate key");d[k]=v
    return d

def number(x,lo,hi):
    require(type(x) in (int,Decimal),"expected JSON number")
    z=float(x)
    require(isfinite(z) and lo<=z<=hi,"number outside bounds")
    return z

def read_workload(raw):
    require(type(raw) is bytes and 0<len(raw)<=MAX_BYTES,"invalid bytes")
    d=json.loads(raw,parse_float=Decimal,parse_constant=rejected_constant,object_pairs_hook=object_from_pairs)
    require(type(d) is dict and set(d)=={"schema","groups","true_mean","known_sigma","confidence"}
            and type(d["schema"]) is int and d["schema"]==1,"invalid schema")
    gs=d["groups"]
    require(type(gs) is list and 4<=len(gs)<=12,"use 4–12 replicate groups")
    groups=[]
    for g in gs:
        require(type(g) is list and 3<=len(g)<=16,"use 3–16 observations per group")
        groups.append([number(x,-100,100) for x in g])
    return [dict(id="mean-coverage",groups=groups,true_mean=number(d["true_mean"],-100,100),
                 known_sigma=number(d["known_sigma"],.01,50),confidence=number(d["confidence"],.8,.99))]

def solve(cases):
    from math import sqrt, fsum
    import scipy
    from scipy.special import stdtr,stdtrit,ndtri,betaincinv
    c=cases[0]; mu=c["true_mean"]; alpha=(1-c["confidence"])/2
    z=float(ndtri(1-alpha))
    rows=[]; counts=[0,0,0]
    for xs in c["groups"]:
        n=len(xs); mean=fsum(xs)/n
        se=sqrt(fsum((x-mean)**2 for x in xs)/(n*(n-1)))
        if se<=1e-12:
            return {"schema":1,"outcome":"failed","scipy":scipy.__version__,
                    "cases":[dict(id=c["id"],state="failed",reason="zero-sample-variance")]}
        tq=float(stdtrit(n-1,1-alpha))
        radii=[se*tq,c["known_sigma"]*z/sqrt(n),se*z]
        hit=[abs(mean-mu)<=r for r in radii]
        counts=[x+int(y) for x,y in zip(counts,hit)]
        rows.append(dict(n=n,mean=mean,radii=radii,covered=hit,t_p_value=2*float(stdtr(n-1,-abs((mean-mu)/se)))))
    n=len(rows)
    intervals=[[0. if k==0 else float(betaincinv(k,n-k+1,alpha)),
                1. if k==n else float(betaincinv(k+1,n-k,1-alpha))] for k in counts]
    return {"schema":1,"outcome":"passed","scipy":scipy.__version__,"cases":[dict(id=c["id"],state="ok",
            methods=["student_t","known_sigma_z","plug_in_z"],rows=rows,hits=counts,
            coverage=[k/n for k in counts],coverage_exact_intervals=intervals)]}
