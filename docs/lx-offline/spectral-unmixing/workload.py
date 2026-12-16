"""Recover finite-band power of two calibrated spectral line templates."""
from decimal import Decimal as D
from fractions import Fraction as F
import json,re

MAX_BYTES=8192

def require(ok,msg):
    if not ok:raise ValueError(msg)

def rejected_constant(_):
    raise ValueError("nonfinite input")

def object_from_pairs(items):
    d={}
    for k,v in items:
        require(k not in d,"duplicate key")
        d[k]=v
    return d

def number(x,lo,hi):
    require(type(x) in (D,int) and D(lo)<=x<=D(hi) and (not x or abs(x)>=D("1e-12")),"numeric bounds")

def read_workload(raw):
    require(type(raw) is bytes and 0<len(raw)<=MAX_BYTES,"input size")
    o=json.loads(raw,parse_float=D,parse_constant=rejected_constant,object_pairs_hook=object_from_pairs)
    require(type(o) is dict and set(o)=={"schema","cases"} and type(o["schema"]) is int and o["schema"]==1 and
            type(o["cases"]) is list and 1<=len(o["cases"])<=6,"invalid workload")
    ids=set();budget=0
    for c in o["cases"]:
        require(type(c) is dict and set(c)=={"id","offset_ghz","observed_uw_per_ghz","lines"},"case fields")
        i,x,y,lines=[c[k] for k in ("id","offset_ghz","observed_uw_per_ghz","lines")]
        require(type(i) is str and re.fullmatch(r"[a-z0-9-]{1,32}",i) and i not in ids,"invalid id");ids.add(i)
        require(type(x) is list and type(y) is list and len(x)==len(y) and 5<=len(x)<=17 and len(x)%2==1,"odd grid needed")
        budget+=len(x)
        require(type(lines) is list and len(lines)==2,"exactly two calibrated lines needed")
        for a,b in zip(x,y):number(a,-30,30);number(b,0,1000)
        h=[F(b)-F(a) for a,b in zip(x,x[1:])]
        require(all(v>=F(1,10**8) for v in h) and all(max(a,b)<=2*min(a,b) for a,b in zip(h[::2],h[1::2])),
                "nonincreasing or unbalanced panel")
        for ln in lines:
            require(type(ln) is dict and set(ln)=={"center_ghz","sigma_ghz","gamma_ghz"},"line fields")
            p,s,g=[ln[k] for k in ("center_ghz","sigma_ghz","gamma_ghz")]
            number(p,-20,20);number(s,0,10);number(g,0,10)
            require(s or g,"delta line is not a density")
            require((not s and all(abs(F(a)-F(p))<=10000*F(g) for a in x)) or
                    (s and F(g)<=8*F(s) and all(abs(F(a)-F(p))<=12*F(s) for a in x)),"line envelope")
    require(budget<=80,"aggregate grid budget")
    return o["cases"]

def solve(cases):
    import numpy as np
    import scipy
    from scipy.integrate import simpson
    from scipy.special import voigt_profile
    rows=[]
    for c in cases:
        x=np.asarray(c["offset_ghz"],dtype=np.float64)
        y=np.asarray(c["observed_uw_per_ghz"],dtype=np.float64)
        base=dict(id=c["id"],status="zero-observation",powers_uw=None,observed_uw=float(simpson(y,x=x)),
                  recovered_uw=None,residual_rms_uw_per_ghz=None,gram_ratio=None)
        if not np.any(y):rows.append(base);continue
        if base["observed_uw"]==0:
            base["status"]="unresolved-support";rows.append(base);continue
        cols=np.stack([voigt_profile(x-float(z["center_ghz"]),float(z["sigma_ghz"]),float(z["gamma_ghz"]))
                       for z in c["lines"]])
        areas=simpson(cols,x=x,axis=-1)
        require(bool(np.all(np.isfinite(areas)&(areas>0))),"unrepresentable template area")
        cols=cols/areas[:,None]
        h=simpson(cols[:,None,:]*cols[None,:,:],x=x,axis=-1)
        h=(h+h.T)*.5
        vals,V=np.linalg.eigh(h)
        ratio=float(vals[0]/vals[1]) if vals[1]>0 else 0.
        base["gram_ratio"]=ratio
        if ratio<=1e-8:base["status"]="indistinguishable-lines";rows.append(base);continue
        rhs=simpson(cols*y,x=x,axis=-1)
        u=V@((V.T@rhs)/vals)
        if np.min(u)<-1e-11*max(1.,float(np.max(np.abs(u)))):
            base["status"]="negative-component";rows.append(base);continue
        u=np.maximum(u,0)
        fit=u@cols
        rms=float(np.sqrt(simpson((y-fit)**2,x=x)/(x[-1]-x[0])))
        base.update(status="ok",powers_uw=u.tolist(),recovered_uw=float(simpson(fit,x=x)),
                    residual_rms_uw_per_ghz=rms)
        rows.append(base)
    return dict(schema=1,outcome="passed",scipy=scipy.__version__,numpy=np.__version__,
                api=[voigt_profile.__name__,simpson.__module__+"."+simpson.__name__,"numpy.linalg.eigh"],cases=rows)
