"""Fixed original Sobol case; the independent oracle uses variances, not SALib."""
import json
from decimal import Decimal
from fractions import Fraction
import sys

def reject_constant(x):
    raise ValueError("non-finite number")

def pairs(items):
    data={}
    for k,v in items:
        if k in data: raise ValueError("duplicate key")
        data[k]=v
    return data

def verify(raw):
    if type(raw) is not bytes or not 0 < len(raw) <= 1024:
        raise ValueError("bad stdout length")
    data=json.loads(raw,parse_float=Decimal,parse_constant=reject_constant,object_pairs_hook=pairs)
    if type(data) is not dict or set(data)!={"schema","case","SALib","SciPy","NumPy","evaluations","S1","ST"}:
        raise ValueError("wrong result fields")
    if type(data["schema"]) is not int or data["schema"]!=1 or data["case"]!="salib" or data["SALib"]!="1.5.1":
        raise ValueError("wrong case/version")
    if type(data["evaluations"]) is not int or data["evaluations"]!=512*(2+2):
        raise ValueError("wrong Saltelli design evaluation count")
    if not all(type(data[k]) is str and 0 < len(data[k]) <= 64 for k in ("SciPy","NumPy")):
        raise ValueError("wrong numerical dependency versions")
    # Independent uniform terms: Var(x)=1/12, Var(2y)=4/12.
    vx,vy=Fraction(1,12),Fraction(4,12)
    expect=(vx/(vx+vy),vy/(vx+vy))
    errors=[]
    for k in ("S1","ST"):
        a=data[k]
        if type(a) is not list or len(a)!=2: raise ValueError("wrong index shape")
        for n,ref in zip(a,expect,strict=True):
            if type(n) not in (Decimal,int) or abs(n)>2: raise ValueError("not an index")
            delta=abs(Fraction(n)-ref)
            if delta>Fraction(4,100): raise ValueError("independent additive variance check failed")
            errors.append(delta)
    return {"evaluations":2048,"analytic_S1_and_ST":[str(x) for x in expect],
            "max_abs_difference":float(max(errors))}
if __name__=="__main__":
    print(json.dumps(verify(sys.stdin.buffer.read(1025)),sort_keys=True))
