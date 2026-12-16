from math import isqrt
from fractions import Fraction as F
from pathlib import Path
import json
import sys

a=json.loads(Path(sys.argv[1]).read_bytes())
assert a["version"]=="1.14.0" and len(a["results"])==3
proof=[]
for x,(s,p) in zip(a["results"],((7,10),(6,9),(2,5))):
    assert x["invariants"]==[s,p]
    # From trace x=s-y, substitution into determinant gives y^2-sy+p=0.
    assert list(map(F,x["eliminant"]))==[1,-s,p]
    disc=s*s-4*p
    roots=[]
    if disc>=0:
        d=isqrt(disc)
        assert d*d==disc
        roots=[[F(s-d,2),1],[F(s+d,2),1]] if d else [[F(s,2),2]]
    assert [[F(y),m] for y,m in x["roots"]]==roots
    assert all(y*(s-y)==p for y,_ in roots)
    assert x["basis_reductions"]==["0","0"]
    proof.append({"discriminant":disc,"ordered_real_pairs":[[str(s-y),str(y),m] for y,m in roots]})
print(json.dumps(proof,separators=(",",":")))
