"""Independent rational Euler-Lagrange coefficients and normal modes."""
from fractions import Fraction as R
from pathlib import Path
import hashlib,json,sys
raw=Path("model.json").read_bytes();m=json.loads(raw)
# d/d(dx) T=(2dx+dy/2, 3dy+dx/2); dV/dx=5x-y+2x³, dV/dy=6y-x.
M=[[R(2),R(1,2)],[R(1,2),R(3)]]
K=[[R(5),R(-1)],[R(-1),R(6)]]
det=lambda v:v[0][0]*v[1][1]-v[0][1]*v[1][0]
cross=-(M[0][0]*K[1][1]+K[0][0]*M[1][1]-M[0][1]*K[1][0]-K[0][1]*M[1][0])
poly=[det(M),cross,det(K)]
assert poly==[R(23,4),-28,29] and M[0][0]>0 and det(M)>0
assert K[0][0]>0 and det(K)>0 and poly[1]**2-4*poly[0]*poly[2]>0
forcing=[{(3,0,0,0):-2,(1,0,0,0):-5,(0,1,0,0):1,(0,0,1,0):1},
         {(1,0,0,0):1,(0,1,0,0):-6,(0,0,0,1):1}]
rows=[]
for a,b,c,d,n in m["samples"]:
    x,y,fx,fy=[R(k,n) for k in (a,b,c,d)]
    F=[fx-5*x+y-2*x*x*x,fy+x-6*y]
    ac=[(3*F[0]-F[1]/2)/det(M),(2*F[1]-F[0]/2)/det(M)]
    assert [sum(x*y for x,y in zip(row,ac)) for row in M]==F
    rows.append(dict(forcing=list(map(str,F)),acceleration=list(map(str,ac)),residual=["0","0"]))
assert rows[0]["acceleration"]==["-171/184","425/368"]
if len(sys.argv)>1:
    q=json.loads(Path(sys.argv[1]).read_bytes())
    assert q["schema"]=="lx-sympy-coupled-mechanics-result-v1" and q["sympy"]=="1.14.0" and q["mpmath"]=="1.3.0"
    assert q["model_sha256"]==hashlib.sha256(raw).hexdigest() and q["lagrange_equation_count"]==2
    for k,ref in [("mass",M),("stiff",K)]: assert [[R(c) for c in row] for row in q[k]]==ref
    assert [R(c) for c in q["normal_polynomial"]]==poly
    assert [{tuple(p):R(c) for p,c in z} for z in q["forcing"]]==forcing
    assert q["rows"]==rows
print(json.dumps(dict(M=[[str(v) for v in r] for r in M],K=[[str(v) for v in r] for r in K],
                      polynomial=list(map(str,poly)),rows=rows)))
