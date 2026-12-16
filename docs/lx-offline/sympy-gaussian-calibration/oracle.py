from fractions import Fraction as F
from itertools import product
from math import comb, factorial, sqrt
from pathlib import Path
import sys
import json

def gaussian(mu,s,d):
    return sum(F(comb(d,k)*mu**(d-k)*s**k*factorial(k),2**(k//2)*factorial(k//2))
               for k in range(0,d+1,2))

def sparse_product(a,b):
    c={}
    for (i,j),u in a.items():
        for (k,l),v in b.items():
            key=(i+k,j+l)
            c[key]=c.get(key,0)+u*v
    return c

out=json.loads(Path(sys.argv[1]).read_bytes())
assert out["version"]=="1.14.0" and len(out["results"])==3
P={(1,0):1,(1,1):1,(0,2):1}
results=[]
for i,(mux,sx,muy,sy) in enumerate(((1,2,-1,1),(0,1,2,3))):
    expect=lambda q:sum(v*gaussian(mux,sx,a)*gaussian(muy,sy,b) for (a,b),v in q.items())
    mu=expect(P)
    metrics=(mu,expect(sparse_product(P,P))-mu*mu,expect(sparse_product(P,{(1,0):1}))-mu*mux,
             expect(sparse_product(P,{(0,1):1}))-mu*muy)
    row=out["results"][i]
    keys=("expectation","variance","covariance_x","covariance_y")
    assert row["case"]==i and tuple(F(row[k]) for k in keys)==metrics
    # Three-node standard-normal rule exactly integrates each polynomial axis
    # through degree five; this tensor product is a separate numerical check.
    g=[(-sqrt(3),1/6),(0.,2/3),(sqrt(3),1/6)]
    vals=[(mux+sx*u,muy+sy*v,a*b) for (u,a),(v,b) in product(g,repeat=2)]
    numeric=[sum(w*q for x,y,w in vals for p in (x+x*y+y*y,)
                 for q in (p,(p-float(mu))**2,p*(x-mux),p*(y-muy))[k:k+1]) for k in range(4)]
    assert all(abs(float(v)-q)<1e-10 for v,q in zip(metrics,numeric))
    results.append(dict(zip(keys,map(str,metrics))))
assert out["results"][2]=={"case":2,"rejected":"invalid_normal_scale"}
print(json.dumps({"exact":results,"numeric_rule":"3x3 Gaussian moment quadrature","invalid_scale_refused":True},separators=(",",":")))
