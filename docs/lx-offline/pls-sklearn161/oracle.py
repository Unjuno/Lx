"""Exact one-factor covariance geometry oracle, not NIPALS or LAPACK."""
from fractions import Fraction as Q
from pathlib import Path
from math import isfinite
import json,sys
D=json.loads(Path(__file__).with_name("fixture.json").read_bytes())
def dot(a,b): return sum(i*j for i,j in zip(a,b,strict=True))
def mean(a): return sum(a)/Q(len(a))
def exact():
    x,y,h=D["train"],D["y"],D["hold"]
    mx,my=[mean(c) for c in zip(*x)],[mean(c) for c in zip(*y)]
    xc=[[u-v for u,v in zip(r,mx,strict=True)] for r in x]
    yc=[[u-v for u,v in zip(r,my,strict=True)] for r in y]
    cols=list(zip(*xc));targets=list(zip(*yc))
    cross=[[dot(c,t) for t in targets] for c in cols]
    # Exact rank-one cross covariance: its nonzero column spans the unique factor.
    v=[r[0] for r in cross]
    assert any(v) and all(q==-3*p for p,q in cross)
    proj=[[i*j/dot(v,v) for j in v] for i in v]
    latent=[dot(r,v) for r in xc]
    coef=[[u*dot(latent,t)/dot(latent,latent) for u in v] for t in targets]
    hc=[[u-v for u,v in zip(r,mx,strict=True)] for r in h]
    return dict(pred=[[a+dot(c,r) for a,c in zip(my,coef,strict=True)] for r in hc],
                coef=coef,intercept=my,direction=proj,rotation=proj,
                projected_distances=[dot(r,v)**2/dot(v,v) for r in hc],refused=[True,True])
def audit(out):
    errors=[]
    def match(a,b):
        if isinstance(b,dict):
            assert set(a)==set(b)
            for k in b: match(a[k],b[k])
        elif isinstance(b,list):
            assert isinstance(a,list)
            for u,v in zip(a,b,strict=True): match(u,v)
        elif isinstance(b,bool): assert a is b
        else:
            e=abs(a-float(b))
            assert isfinite(e) and e<5e-12
            errors.append(e)
    match(out,exact())
    return dict(checks=len(errors),refusals=2,max_abs=max(errors),synthetic=True)
if __name__=="__main__": print(json.dumps(audit(json.load(sys.stdin)),sort_keys=True))
