from itertools import combinations
from math import gcd,prod
from fractions import Fraction
from pathlib import Path
import json
import sys

def det(A):
    if len(A)==1:return A[0][0]
    return sum((-1)**j*x*det([[y for k,y in enumerate(row) if k!=j] for row in A[1:]]) for j,x in enumerate(A[0]))

def mod_image_index(A,n):
    # Count representatives by exact adjugate residues of primitive positions.
    adj=[[(-1)**(i+j)*det([[A[u][v] for v in range(3) if v!=i] for u in range(3) if u!=j]) for j in range(3)] for i in range(3)]
    for i in range(3):
        for j in range(3):
            assert sum(A[i][k]*adj[k][j] for k in range(3)) == (det(A) if i==j else 0)
    seen={(0,0,0)}
    pending=[(0,0,0)]
    while pending:
        a=pending.pop()
        for j in range(3):
            b=tuple((a[i]+adj[i][j])%n for i in range(3))
            if b not in seen:
                seen.add(b); pending.append(b)
    return len(seen)

out=json.loads(Path(sys.argv[1]).read_bytes())
assert out["version"]=="1.14.0" and len(out["results"])==2
results=[]
for row,A in zip(out["results"],[[[2,2,0],[0,4,4],[0,0,8]],[[3,1,0],[1,3,1],[0,1,3]]]):
    assert row["basis"]==A and row["off_diagonal"]==[0]*6
    minors=[1]+[gcd(*(abs(det([[A[i][j] for j in J] for i in I])) for I in combinations(range(3),k) for J in combinations(range(3),k))) for k in (1,2,3)]
    d=[v//u for u,v in zip(minors,minors[1:])]
    assert all(y%x==0 for x,y in zip(d,d[1:]))
    assert d==row["smith_diagonal"] and prod(d)==row["volume_ratio"]==minors[-1]
    assert mod_image_index(A,minors[-1])==minors[-1]
    results.append({"determinantal_divisors":minors[1:],"diagonal":d,"cosets":minors[-1]})
print(json.dumps(results,separators=(",",":")))
