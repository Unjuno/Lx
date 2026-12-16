"""Independent exact rational FEM assembly for the mixed traction patch."""
from fractions import Fraction as F
import hashlib,json,math,sys
from pathlib import Path
raw=Path("model.json").read_bytes()
m=json.loads(raw,parse_float=F)
L,G=m["lambda"],m["mu"]; p,q=m["quad_displacement"]
A=4*G*p+L*(2*p+q);B=2*G*q+L*(2*p+q);C=G*q
assert (A,B,C)==(F(53,200),F(4,25),F(7,400))
def sig(x,y): return [[A*x,C*y],[C*y,B*x]]
def dot(u,v): return sum(x*y for x,y in zip(u,v))
def traction(p,side):
    n={"left":(-1,0),"right":(1,0),"bottom":(0,-1),"top":(0,1)}[side]
    return [dot(row,n) for row in sig(*p)]
def exact_solve(K,b):
    mat=[list(row)+[v] for row,v in zip(K,b)]; n=len(b)
    for i in range(n):
        assert mat[i][i]>0
        a=mat[i][i];mat[i]=[x/a for x in mat[i]]
        for j in range(i+1,n):
            c=mat[j][i]
            if c: mat[j]=[x-c*y for x,y in zip(mat[j],mat[i])]
    u=[F(0) for _ in b]
    for i in range(n-1,-1,-1): u[i]=mat[i][-1]-dot(mat[i][i+1:-1],u[i+1:])
    return u
def assemble(n):
    P=[(F(i,n),F(j,n)) for i in range(n+1) for j in range(n+1)]
    ix=lambda i,j:i*(n+1)+j
    M=len(P)*2
    K=[[F(0) for _ in range(M)] for _ in range(M)];rhs=[F(0) for _ in range(M)]
    area=F(1,2*n*n);elements=[]
    for i in range(n):
      for j in range(n):
        d=ix(i+1,j+1);a=ix(i,j)
        elements.extend([(a,ix(i,j+1),d),(a,ix(i+1,j),d)])
    element_data=[]
    for cell in elements:
        x,y=zip(*(P[i] for i in cell))
        den=(x[1]-x[0])*(y[2]-y[0])-(x[2]-x[0])*(y[1]-y[0])
        area2=abs(den)/2;assert area==area2
        grads=[((y[(i+1)%3]-y[(i+2)%3])/den,(x[(i+2)%3]-x[(i+1)%3])/den) for i in range(3)]
        E=[]
        for dx,dy in grads:E.extend([(dx,0,dy/2),(0,dy,dx/2)])
        dofs=[2*p+k for p in cell for k in range(2)]
        for i,(x,y,z) in enumerate(E):
            for j,(s,t,u) in enumerate(E):
                K[dofs[i]][dofs[j]]+=area*(L*(x+y)*(s+t)+2*G*(x*s+y*t+2*z*u))
        for k in cell:rhs[2*k]+=-area*(A+C)/3
        element_data.append((dofs,E))
    edges=[("right",ix(n,i),ix(n,i+1)) for i in range(n)]+[("bottom",ix(i,0),ix(i+1,0)) for i in range(n)]+[("top",ix(i,n),ix(i+1,n)) for i in range(n)]
    for side,a,b in edges:
        for k,(u,v) in enumerate(zip(traction(P[a],side),traction(P[b],side))):
            rhs[2*a+k]+=(2*u+v)/F(6*n);rhs[2*b+k]+=(u+2*v)/F(6*n)
    clamp=list(range(2*(n+1))); free=list(range(len(clamp),M))
    x=exact_solve([[K[i][j] for j in free] for i in free],[rhs[i] for i in free])
    u=[F(0)]*len(clamp)+x; reaction=[dot(row,u)-f for row,f in zip(K,rhs)]
    assert all(reaction[i]==0 for i in free)
    R=[sum(reaction[k::2]) for k in range(2)]
    assert R==[0,-C/2]
    work=dot(u,rhs);energy=dot(u,[dot(row,u) for row in K])/2
    assert energy*2==work
    pairs=lambda x:[x[i:i+2] for i in range(0,len(x),2)]
    exact=[(p*x*x,q*x*y) for x,y in P]
    err=max(abs(a-b) for z,w in zip(pairs(u),exact) for a,b in zip(z,w))
    S=[F(0)]*3
    for dofs,E in element_data:
        a,b,c=[sum(u[d]*v[k] for d,v in zip(dofs,E)) for k in range(3)]
        for j,y in enumerate((2*G*a+L*(a+b),2*G*b+L*(a+b),2*G*c)): S[j]+=y*area
    return dict(n=n,u=pairs(u),clamp_reactions=pairs(reaction[:len(clamp)]),
                resultant=R,mean_stress=[[S[0],S[2]],[S[2],S[1]]],
                residual=F(0),nodal_max_error=err,energy=energy,work=work,free_dofs=len(free))
ref=[assemble(n) for n in m["divisions"]]
continuum=(A*2*p+B*q+C*q)/6
assert continuum==F(33,16000)
assert ref[0]["energy"]<ref[1]["energy"]<continuum
assert ref[1]["nodal_max_error"]<ref[0]["nodal_max_error"]
def cmp(x,y):
    if isinstance(y,list):
        assert isinstance(x,list) and len(x)==len(y)
        for a,b in zip(x,y):cmp(a,b)
    else: assert math.isfinite(x) and abs(x-float(y))<2e-12,(x,y)
if len(sys.argv)>1:
    a=json.loads(Path(sys.argv[1]).read_bytes())
    assert a["schema"]=="lx-skfem-mixed-traction-result-v1" and a["skfem"]=="11.0.0"
    assert a["dependency_sha256"]=="03eae70e883ce797a009e48ca7211bd50b29570018e46b1ffead528e193c0a4e"
    assert a["model_sha256"]==hashlib.sha256(raw).hexdigest() and len(a["rows"])==len(ref)
    for obs,r in zip(a["rows"],ref):
        assert obs.keys()==r.keys()
        for k in r:cmp(obs[k],r[k])
def S(x):
    if isinstance(x,F):return str(x)
    if isinstance(x,list):return [S(y) for y in x]
    if isinstance(x,dict):return {k:S(v) for k,v in x.items()}
    return x
print(json.dumps(S(dict(continuum_energy=continuum,rows=ref))))
