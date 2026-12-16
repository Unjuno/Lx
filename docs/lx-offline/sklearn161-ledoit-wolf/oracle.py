"""Independent exact outer-product covariance shrinkage and held-out scoring."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
import sys
DATA=json.loads(Path(__file__).with_name("fixture.json").read_bytes())

def dot(a,b):
    return sum(x*y for x,y in zip(a,b,strict=True))

def inverse(c):
    n=len(c)
    a=[list(row)+[F(int(i==j)) for j in range(n)] for i,row in enumerate(c)]
    for k in range(n):
        p=next(i for i in range(k,n) if a[i][k])
        a[k],a[p]=a[p],a[k]
        a[k]=[x/a[k][k] for x in a[k]]
        for i in range(n):
            if i!=k:
                z=a[i][k]
                a[i]=[x-z*y for x,y in zip(a[i],a[k],strict=True)]
    return [r[n:] for r in a]

def audit(result):
    f=DATA
    x=f["rows"]
    n,p=len(x),len(x[0])
    mu=[F(sum(r[i] for r in x),n) for i in range(p)]
    centered=[[v-m for v,m in zip(r,mu,strict=True)] for r in x]
    assert all(dot(r,f["normal"])==0 for r in centered)
    # A positive top-left empirical minor proves rank >=2; known null vector
    # then proves exact rank 2. Independent covariance-of-outer-products formula:
    # beta estimates Frobenius variance of S around its underlying covariance.
    outer=[[[r[i]*r[j] for j in range(p)] for i in range(p)] for r in centered]
    s=[[sum(o[i][j] for o in outer)/n for j in range(p)] for i in range(p)]
    assert s[0][0]*s[1][1]-s[0][1]**2>0
    assert all(dot(r,f["normal"])==0 for r in s)
    iso=sum(s[i][i] for i in range(p))/p
    target=[[iso if i==j else F(0) for j in range(p)] for i in range(p)]
    beta=sum((o[i][j]-s[i][j])**2 for o in outer for i in range(p) for j in range(p))/(n*n)
    delta=sum((s[i][j]-target[i][j])**2 for i in range(p) for j in range(p))
    shrink=min(1,beta/delta)
    assert 0<shrink<1
    c=[[(1-shrink)*s[i][j]+shrink*target[i][j] for j in range(p)] for i in range(p)]
    # The strictly positive identity term proves rank becomes three.
    assert [dot(r,f["normal"]) for r in c]==[shrink*iso*v for v in f["normal"]]
    precision=inverse(c)
    assert [[dot(row,col) for col in zip(*precision,strict=True)] for row in c]==[[int(i==j) for j in range(p)] for i in range(p)]
    h=[[v-m for v,m in zip(r,mu,strict=True)] for r in f["heldout"]]
    scores=[dot(v,[dot(r,v) for r in precision]) for v in h]
    order=sorted(range(len(scores)),key=scores.__getitem__)
    assert len(set(scores))==len(scores) and order[0]==0
    assert scores[3]==4*scores[1]
    errors=[]
    def same(a,b):
        if isinstance(b,list):
            assert isinstance(a,list)
            for x,y in zip(a,b,strict=True):
                same(x,y)
        else:
            assert type(a) in (int,float) and math.isfinite(a)
            errors.append(abs(a-float(b)))
    expected=dict(shrinkage=shrink,mean=mu,covariance=c,precision=precision,heldout_scores=scores,ascending_index=order)
    for block,d in zip(f["blocks"],result,strict=True):
        assert set(d)==set(expected)|{"block"} and d["block"]==block
        for k,v in expected.items():
            same(d[k],v)
    max_block_delta=max(abs(x-y) for x,y in zip(result[0]["heldout_scores"],result[1]["heldout_scores"],strict=True))
    assert max(errors)<=5e-12 and max_block_delta<=5e-12
    return dict(independent="exact_outer_product_frobenius_and_rational_inverse",rank_before=2,rank_after=3,
                shrinkage=str(shrink),heldout_scores=[str(x) for x in scores],ranked_heldout=order,
                checks=len(errors),max_abs_error=max(errors),max_block_delta=max_block_delta)

if __name__=="__main__":
    print(json.dumps(audit(json.load(sys.stdin)),sort_keys=True))
