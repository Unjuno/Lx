from fractions import Fraction as F
from pathlib import Path
import sys,json
out=json.loads(Path(sys.argv[1]).read_bytes())
assert out["version"]=="1.14.0" and out["invalid_knots"]=="decreasing"
K=(0,0,0,0,1,3,4,4,4,4)
P=((0,0),(1,2),(3,1),(4,3),(6,2),(7,0))
def basis(i,k,t):
    if not k: return F(K[i]<=t<K[i+1])
    a,b=K[i+k]-K[i],K[i+k+1]-K[i+1]
    return (F(t-K[i],a)*basis(i,k-1,t) if a else 0)+(F(K[i+k+1]-t,b)*basis(i+1,k-1,t) if b else 0)
def tangent(i,t):
    a,b=K[i+3]-K[i],K[i+4]-K[i+1]
    return (F(3,a)*basis(i,2,t) if a else 0)-(F(3,b)*basis(i+1,2,t) if b else 0)
def coords(w):return [sum(p[j]*a for p,a in zip(P,w)) for j in range(2)]
ts=["1/2","1","2","3","7/2"]
assert [r["t"] for r in out["results"]]==ts+["-1"]
proof=[]
for s,row in zip(ts,out["results"]):
    t=F(s)
    w=[basis(i,3,t) for i in range(6)]; dw=[tangent(i,t) for i in range(6)]
    assert sum(w)==1 and sum(dw)==0 and min(w)>=0
    for n,e in (("basis",w),("derivative_basis",dw),("point",coords(w)),("tangent",coords(dw))):
        assert list(map(F,row[n]))==e,(s,n,row[n],e)
    # Differentiate one-sided restrictions: each is a cubic, and at the
    # internal simple knots both restrictions have the same first derivative.
    h=F(1,64)
    for sign in (-1,1):
        pts=[coords([basis(i,3,t+sign*j*h) for i in range(6)]) for j in range(4)]
        diff=[sum(c*p[k] for c,p in zip((-11,18,-9,2),pts))/(6*sign*h) for k in range(2)]
        assert diff==coords(dw)
    proof.append({n:row[n] for n in ("t","point","tangent")})
assert out["results"][-1]=={"t":"-1","rejected":"outside_open_parameter_domain"}
print(json.dumps(proof,separators=(",",":")))
