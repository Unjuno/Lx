"""Independent closed-form PCA oracle using a rational orthogonal fixture."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
import sys
FIXTURE=json.loads(Path(__file__).with_name("fixture.json").read_bytes())

def dot(a,b):
    return sum(x*y for x,y in zip(a,b,strict=True))

def audit(result):
    f=FIXTURE
    assert set(result)=={"0","1"}
    base=[[F(x,f["axis_divisor"]) for x in r] for r in f["axes"]]
    mu=list(map(F,f["mean"]))
    train,held=f["train"],f["holdout"]
    n=len(train)
    assert [[dot(a,b) for b in base] for a in base]==[[int(i==j) for j in range(3)] for i in range(3)]
    assert [sum(r[k] for r in train)/n for k in range(3)]==mu

    def latent(rows):
        return [[dot([F(x)-m for x,m in zip(r,mu,strict=True)],axis) for axis in base] for r in rows]
    scores, queries = latent(train), latent(held)
    assert scores==f["train_scores"] and queries==f["holdout_scores"]
    variance=[sum(r[k]**2 for r in scores)/(n-1) for k in range(3)]
    assert variance==[F(162,5),F(72,5),F(18,5)]
    assert all(sum(r[i]*r[j] for r in scores)==0 for i,j in [(0,1),(0,2),(1,2)])
    expected_rec=[[m+sum(q[k]*base[k][i] for k in range(2)) for i,m in enumerate(mu)] for q in queries]
    residual=[sum((F(x)-y)**2 for x,y in zip(r,rhat,strict=True)) for r,rhat in zip(held,expected_rec,strict=True)]
    assert residual==[9,0,36,9,0]

    errs=[]
    def same(actual,expected):
        if isinstance(expected,list):
            assert type(actual)==list
            for a,b in zip(actual,expected,strict=True):
                same(a,b)
        else:
            assert type(actual) in (int,float) and math.isfinite(actual)
            errs.append(abs(float(expected)-actual))
    for whiten,data in result.items():
        assert set(data)=={"fit","test","rec","components","ratio","variance","noise","singular","mean","solver","samples"}
        assert data["solver"]=="covariance_eigh" and data["samples"]==n
        same(data["mean"],mu)
        same(data["variance"],variance[:2])
        same(data["ratio"],[v/sum(variance) for v in variance[:2]])
        same(data["singular"],[math.sqrt(v*(n-1)) for v in variance[:2]])
        same(data["noise"],variance[2])
        v=data["components"]
        signs=[1 if dot(v[i],base[i])>0 else -1 for i in range(2)]
        same(v,[[signs[i]*x for x in base[i]] for i in range(2)])
        sc=[math.sqrt(v) if whiten=="1" else 1 for v in variance[:2]]
        def expected(z):
            return [[r[i]*signs[i]/sc[i] for i in range(2)] for r in z]
        same(data["fit"],expected(scores))
        same(data["test"],expected(queries))
        same(data["rec"],expected_rec)
        if whiten=="1":
            same([sum(r[i]*r[j] for r in data["fit"])/(n-1) for i in range(2) for j in range(2)],[1,0,0,1])
    assert max(errs)<=1e-11
    return dict(independent="rational_rotated_basis",fit_rows=n,heldout_rows=len(held),
                output_cells_checked=len(errs),max_abs_error=max(errs),heldout_squared_residuals=list(map(int,residual)))

if __name__=="__main__":
    print(json.dumps(audit(json.load(sys.stdin)),sort_keys=True))
