"""Exact rational affine patch and consistent edge traction reference."""
from fractions import Fraction as F
import hashlib,json,math,sys
from pathlib import Path
raw=Path("model.json").read_bytes()
m=json.loads(raw,parse_float=F)
n,L,G,A=(m[k] for k in ("divisions","lambda","mu","gradient"))
eps=[[F(A[i][j]+A[j][i],2) for j in range(2)] for i in range(2)]
trace=eps[0][0]+eps[1][1]
sig=[[2*G*eps[i][j]+(L*trace if i==j else 0) for j in range(2)] for i in range(2)]
en=sum(sig[i][j]*eps[i][j] for i in range(2) for j in range(2))/2
def view(p):
    u=[sum(A[i][j]*p[j] for j in range(2)) for i in range(2)]
    traction=[F(0),F(0)]
    for k in range(2):
        if p[k] not in (0,1): continue
        sign=2*p[k]-1
        weight=F(1,2*n) if p[1-k] in (0,1) else F(1,n)
        for j in range(2): traction[j]+=weight*sign*sig[j][k]
    return u,traction
pts=[(F(i,n),F(j,n)) for i in range(n+1) for j in range(n+1)]
data=[view(p) for p in pts]
assert all(sum(r[k] for _,r in data)==0 for k in range(2))
assert sum(sum(u[k]*r[k] for k in range(2)) for u,r in data)==2*en
assert sig==[[F(33,200),F(7,400)],[F(7,400),F(87,400)]] and en==F(367,80000)
def near(x,y): assert math.isfinite(x) and abs(x-float(y))<1e-12,(x,y)
if len(sys.argv)>1:
    r=json.loads(Path(sys.argv[1]).read_bytes())
    assert r["schema"]=="lx-skfem-elastic-patch-result-v1" and r["skfem"]=="11.0.0"
    assert r["model_sha256"]==hashlib.sha256(raw).hexdigest()
    assert r["free_dofs"]==2*(n-1)**2
    assert len(r["points"])==len(r["nodal_displacement"])==len(r["nodal_force"])==len(pts)
    assert len(r["triangles"])==len(r["stress"])==2*n*n
    mesh_pts=[]
    for p,u,f in zip(r["points"],r["nodal_displacement"],r["nodal_force"]):
        assert len(p)==len(u)==len(f)==2
        pr=tuple(F(round(x*n),n) for x in p)
        assert pr in pts and pr not in mesh_pts
        mesh_pts.append(pr)
        for x,y in zip(p,pr):near(x,y)
        for obs,ref in zip(u,view(pr)[0]):near(obs,ref)
        for obs,ref in zip(f,view(pr)[1]):near(obs,ref)
    total_area=F(0)
    for row,stress in zip(r["triangles"],r["stress"]):
        assert len(row)==3 and len(set(row))==3
        assert all(type(i) is int and 0<=i<len(mesh_pts) for i in row)
        a,b,c=(mesh_pts[i] for i in row)
        area=abs((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))/2
        assert area==F(1,2*n*n);total_area+=area
        assert len(stress)==2 and all(len(v)==2 for v in stress)
        for i in range(2):
            for j in range(2):near(stress[i][j],sig[i][j])
    assert total_area==1
    near(r["energy"],en)
def exact(v):
    return [exact(x) for x in v] if isinstance(v,(tuple,list)) else str(v)
print(json.dumps(dict(stress=exact(sig),energy=exact(en),points=exact(pts),displacement=exact([u for u,r in data]),reactions=exact([r for u,r in data]))))
