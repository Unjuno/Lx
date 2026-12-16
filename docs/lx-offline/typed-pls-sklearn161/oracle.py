"""Independent exact imputation and covariance geometry."""
from fractions import Fraction as Q
from pathlib import Path
from math import isfinite
import json,sys,statistics
D=json.loads(Path(__file__).with_name("fixture.json").read_bytes())
def dot(a,b): return sum(i*j for i,j in zip(a,b,strict=True))
def mean(a): return sum(a)/Q(len(a))
def exact():
    med=[statistics.median([Q(x) for x in col if x is not None]) for col in zip(*D["train"],strict=True)]
    def complete(rows):
        return [[m if x is None else Q(x) for x,m in zip(r,med,strict=True)] for r in rows]
    x,h,y=complete(D["train"]),complete(D["hold"]),D["y"]
    mx,my=[mean(c) for c in zip(*x)],[mean(c) for c in zip(*y)]
    xc=[[u-v for u,v in zip(r,mx,strict=True)] for r in x]
    yc=[[u-v for u,v in zip(r,my,strict=True)] for r in y]
    cols=list(zip(*xc));targets=list(zip(*yc))
    cross=[[dot(c,t) for t in targets] for c in cols]
    v=[r[0] for r in cross]
    assert any(v) and all(q==-3*p for p,q in cross)
    latent=[dot(r,v) for r in xc]
    coef=[[u*dot(latent,t)/dot(latent,latent) for u in v] for t in targets]
    hc=[[u-v for u,v in zip(r,mx,strict=True)] for r in h]
    return dict(features=D["features"],targets=D["targets"],medians=med,
                completed_train=x,completed_hold=h,coefficients=coef,intercept=my,
                predictions=[[a+dot(c,r) for a,c in zip(my,coef,strict=True)] for r in hc],
                unaffected_training=True,refused=[True]*6)
def audit(out):
    errors=[]
    def match(a,b):
        if isinstance(b,dict):
            assert set(a)==set(b)
            for k in b: match(a[k],b[k])
        elif isinstance(b,list):
            assert isinstance(a,list)
            for u,v in zip(a,b,strict=True): match(u,v)
        elif isinstance(b,(bool,str)): assert a==b
        else:
            e=abs(a-float(b))
            assert isfinite(e) and e<5e-12
            errors.append(e)
    match(out,exact())
    return dict(numeric_checks=len(errors),schema_refusals=6,holdout_leakage=False,max_abs=max(errors),synthetic=True)
if __name__=="__main__": print(json.dumps(audit(json.load(sys.stdin)),sort_keys=True))
