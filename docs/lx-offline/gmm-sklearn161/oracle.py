"""Decimal oracle using the scalar reflection-symmetric fixed point and normal density."""
import json,sys
from math import isfinite
from decimal import Decimal as D,localcontext
from pathlib import Path
FIX=json.loads(Path(__file__).with_name("fixture.json").read_bytes())
def expected():
    with localcontext() as c:
        c.prec=60
        xp=[D(v[0]) for v in FIX["train"] if v[0]>0]
        v0=D('.2'); v=D(2); m=D(4)
        second=sum(t*t for t in xp)/len(xp)
        def p(t,m,v): return 1/(1+(-2*t*m/v).exp())
        for _ in range(1000):
            m2=sum(t*(2*p(t,m,v)-1) for t in xp)/len(xp)
            v2=second-m2*m2+v0
            if abs(m2-m)+abs(v2-v)<D("1e-45"): break
            m,v=m2,v2
        else: raise AssertionError("fixed point failed")
        jointnormal=2*D("3.1415926535897932384626433832795028841971693993751")*(v*v0).sqrt()
        probs=[]; densities=[]
        for x,y in FIX["hold"]:
            q=p(D(x),m,v)
            probs.append([1-q,q])
            z=sum((-((D(x)-mu)**2/v+D(y)**2/v0)/2).exp() for mu in (-m,m))/(2*jointnormal)
            densities.append(z.ln())
        return dict(means=[[-m,D(0)],[m,D(0)]],weights=[D(".5")]*2,var=[[v,v0],[v,v0]],
                    probs=probs,density=densities,labels=[0,0,1,1,1],converged=True,refused=True)
def audit(out):
    assert 2<=out["iterations"]<100
    e=[]
    def match(a,b):
        if isinstance(b,dict):
            assert set(a)==set(b)
            for k in b: match(a[k],b[k])
        elif isinstance(b,list):
            assert isinstance(a,list)
            for x,y in zip(a,b,strict=True): match(x,y)
        elif isinstance(b,bool): assert a is b
        else:
            r=abs(a-float(b));assert isfinite(r) and r<2e-6
            e.append(r)
    match({k:v for k,v in out.items() if k!="iterations"},expected())
    return dict(numeric_checks=len(e),iterations=out["iterations"],max_abs=max(e),covariance_refusal=True,synthetic=True)
if __name__=="__main__": print(json.dumps(audit(json.load(sys.stdin)),sort_keys=True))
