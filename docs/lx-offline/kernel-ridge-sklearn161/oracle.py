"""Independent exact primal solution in the polynomial feature basis (no sklearn/NumPy)."""
from fractions import Fraction as Q
from pathlib import Path
from math import isfinite
import json,sys
D=json.loads(Path(__file__).with_name("fixture.json").read_bytes())
MU=(1,2,2,1,2,1)
def phi(r):
    x,y=r
    return (1,x,y,x*x,x*y,y*y)
def solve(m,v):
    a=[[Q(x) for x in row]+[Q(b)] for row,b in zip(m,v,strict=True)]
    n=len(a)
    for i in range(n):
        j=next(k for k in range(i,n) if a[k][i])
        a[i],a[j]=a[j],a[i]
        a[i]=[x/a[i][i] for x in a[i]]
        for k in range(n):
            if k!=i:
                a[k]=[p-a[k][i]*q for p,q in zip(a[k],a[i],strict=True)]
    return [r[-1] for r in a]
def oracle():
    x,h=list(map(phi,D["train"])),list(map(phi,D["hold"]))
    y,w=D["y"],D["w"]
    def gram(a,b):
        return [[sum(s*u*v for s,u,v in zip(MU,i,j,strict=True)) for j in b] for i in a]
    def pred(rows,b):
        return [sum(i*j for i,j in zip(r,b,strict=True)) for r in rows]
    fs=[]
    for alphas in D["alphas"]:
        cases=[]
        for j,alpha in enumerate(alphas):
            a=[[sum(wt*r[s]*r[t] for wt,r in zip(w,x,strict=True))+(Q(alpha,MU[s]) if s==t else 0)
                for t in range(6)] for s in range(6)]
            b=solve(a,[sum(wt*r[s]*yt[j] for wt,r,yt in zip(w,x,y,strict=True)) for s in range(6)])
            yh=pred(x,b)
            c=[wt*(yt[j]-p)/alpha for wt,yt,p in zip(w,y,yh,strict=True)]
            cases.append({"coef":c,"train":yh,"hold":pred(h,b)})
        fs.append({key:list(map(list,zip(*(c[key] for c in cases),strict=True))) for key in cases[0]})
    return {"gram":gram(x,x),"cross":gram(h,x),"fits":fs}
def audit(result):
    errors=[]
    def match(a,b):
        if isinstance(b,dict):
            assert set(a)==set(b)
            for k in b: match(a[k],b[k])
        elif isinstance(b,list):
            assert isinstance(a,list)
            for u,v in zip(a,b,strict=True): match(u,v)
        else:
            e=abs(a-float(b))
            assert isfinite(e) and e<=5e-12
            errors.append(e)
    match(result,oracle())
    return {"checks":len(errors),"max_abs":max(errors),"synthetic":True}
if __name__=="__main__":
    print(json.dumps(audit(json.load(sys.stdin)),sort_keys=True))
