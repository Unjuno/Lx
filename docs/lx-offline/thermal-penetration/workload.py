"""Bounded half-space conduction with original SciPy erfc/erfcx."""
from decimal import Decimal as D
from math import exp,pi,sqrt
import json,re

MAX_BYTES=8192
FIELDS=("depth_m","time_s","diffusivity_m2_s","conductivity_w_m_k","step_k")
BOUNDS=((0,100),("0.0001",1000000),("1e-10","0.01"),("0.001",10000),(-1000,1000))

def require(ok,msg):
    if not ok:raise ValueError(msg)

def rejected_constant(_):
    raise ValueError("nonfinite value")

def object_from_pairs(items):
    obj={}
    for k,v in items:
        require(k not in obj,"duplicate key")
        obj[k]=v
    return obj

def read_workload(raw):
    require(type(raw) is bytes and 0<len(raw)<=MAX_BYTES,"input size")
    obj=json.loads(raw,parse_float=D,parse_constant=rejected_constant,object_pairs_hook=object_from_pairs)
    require(type(obj) is dict and set(obj)=={"schema","cases"} and type(obj["schema"]) is int and
            obj["schema"]==1 and type(obj["cases"]) is list and 1<=len(obj["cases"])<=8,"invalid workload")
    ids=set()
    for c in obj["cases"]:
        require(type(c) is dict and set(c)=={"id",*FIELDS},"malformed case")
        i=c["id"]; require(type(i) is str and re.fullmatch(r"[a-z0-9-]{1,32}",i) and i not in ids,"invalid id")
        ids.add(i)
        for name,(lo,hi) in zip(FIELDS,BOUNDS):
            v=c[name]
            require(type(v) in (int,D) and D(lo)<=v<=D(hi) and (not v or abs(v)>=D("1e-12")),"input bounds")
        from fractions import Fraction as F
        z,t,a=(F(c[name]) for name in FIELDS[:3])
        require(z*z<=576*a*t,"reduced depth exceeds verified tail envelope")
    return obj["cases"]

def solve(cases):
    import scipy
    from scipy.special import erfc,erfcx
    rows=[]
    for c in cases:
        z,t,a,k,d=map(float,[c[f] for f in FIELDS])
        eta=z/(2*sqrt(a*t))
        ratio=float(erfc(eta))
        scaled_ratio=float(erfcx(eta))
        local=d*ratio
        flux=k*d*exp(-eta*eta)/sqrt(pi*a*t)
        uptake=2*k*d*sqrt(t/(pi*a))
        rows.append(dict(id=c["id"],eta=eta,ratio=ratio,scaled_ratio=scaled_ratio,temperature_step_k=local,
                         inward_flux_w_m2=flux,stored_energy_j_m2=uptake))
    return dict(schema=1,outcome="passed",scipy=scipy.__version__,features=[erfc.__name__,erfcx.__name__],cases=rows)
