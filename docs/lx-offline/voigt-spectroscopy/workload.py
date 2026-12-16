"""Scoped emission/absorption line profile via genuine SciPy Voigt."""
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

def number(x,lo,hi):
    require(type(x) in (int,D) and lo<=x<=hi and (not x or abs(x)>=D("1e-10")),"numeric envelope")

def read_workload(raw):
    require(type(raw) is bytes and 0<len(raw)<=MAX_BYTES,"input size")
    o=json.loads(raw,parse_float=D,parse_constant=rejected_constant,object_pairs_hook=object_from_pairs)
    require(type(o) is dict and set(o)=={"schema","cases"} and type(o["schema"]) is int and o["schema"]==1 and
            type(o["cases"]) is list and 1<=len(o["cases"])<=7,"invalid workload")
    total=0; ids=set()
    for c in o["cases"]:
        require(type(c) is dict and set(c)=={"id","sigma_ghz","gamma_ghz","offset_ghz"},"invalid case")
        i,s,g,x=[c[k] for k in ("id","sigma_ghz","gamma_ghz","offset_ghz")]
        require(type(i) is str and re.fullmatch(r"[a-z0-9-]{1,32}",i) and i not in ids,"invalid id");ids.add(i)
        number(s,0,100);number(g,0,100)
        require(s or g,"zero-width delta distribution is not a density")
        require(type(x) is list and 1<=len(x)<=13,"offset count")
        for v in x:number(v,-1000,1000)
        if s:
            require(F(g)<=8*F(s) and all(abs(F(v))<=12*F(s) for v in x),"dimensionless Voigt bound")
        else:
            require(all(abs(F(v))<=10000*F(g) for v in x),"dimensionless Cauchy bound")
        total+=len(x)
    require(total<=64,"total output budget")
    return o["cases"]

def solve(cases):
    import numpy as np
    import scipy
    from scipy.special import voigt_profile
    rows=[]
    for c in cases:
        s,g=float(c["sigma_ghz"]),float(c["gamma_ghz"])
        x=np.asarray(c["offset_ghz"],dtype=np.float64)
        y=voigt_profile(x,s,g)
        require(bool(np.all(np.isfinite(y)&(y>0))),"nonpositive or nonfinite density")
        rows.append(dict(id=c["id"],limit="gaussian" if not g else ("lorentz" if not s else "voigt"),
                         profile_per_ghz=y.tolist()))
    return dict(schema=1,outcome="passed",scipy=scipy.__version__,kernel=voigt_profile.__name__,cases=rows)
