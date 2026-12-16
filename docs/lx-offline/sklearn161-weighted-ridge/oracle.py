"""Independent exact rational normal equations with an unpenalized intercept."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
import sys
DATA=json.loads(Path(__file__).with_name("fixture.json").read_bytes())

def solve(M,r):
    rows=[[F(x) for x in a]+[F(b)] for a,b in zip(M,r,strict=True)]
    n=len(rows)
    for k in range(n):
        i=next(i for i in range(k,n) if rows[i][k])
        rows[k],rows[i]=rows[i],rows[k]
        z=rows[k][k]
        rows[k]=[x/z for x in rows[k]]
        for i in range(n):
            if i!=k:
                z=rows[i][k]
                rows[i]=[a-z*b for a,b in zip(rows[i],rows[k],strict=True)]
    return [r[-1] for r in rows]

def dot(a,b):
    return sum(x*y for x,y in zip(a,b,strict=True))

def audit(out):
    data=DATA
    X=[[1]+r for r in data["train"]]
    H=[[1]+r for r in data["holdout"]]
    W=data["weights"]
    Y=list(zip(*data["targets"],strict=True))
    assert all(r[3]==r[1]+r[2] for r in X+H)
    assert len(out)==len(data["penalties"])
    errs=[]
    norms=[]
    def same(a,b):
        if type(b)==list:
            assert type(a)==list
            for x,y in zip(a,b,strict=True):
                same(x,y)
        else:
            assert type(a) in (int,float) and math.isfinite(a)
            errs.append(abs(a-float(b)))
    for res,P in zip(out,data["penalties"],strict=True):
        assert res["solver"]=="svd"
        assert set(res)=={"solver","coefficients","intercept","holdout","weighted_objective","grad_coef","grad_intercept"}
        fit=[]
        objective=[]
        for p,y in zip(P,Y,strict=True):
            M=[[sum(w*r[i]*r[j] for w,r in zip(W,X,strict=True))+
                 (p if i==j and i>0 else 0) for j in range(4)] for i in range(4)]
            rhs=[sum(w*r[i]*t for w,r,t in zip(W,X,y,strict=True)) for i in range(4)]
            beta=solve(M,rhs)
            assert all(dot(r,beta)==z for r,z in zip(M,rhs,strict=True))
            assert dot(beta[1:],[-1,-1,1])==0
            objective.append(sum(w*(dot(r,beta)-z)**2 for w,r,z in zip(W,X,y,strict=True))
                             +p*dot(beta[1:],beta[1:]))
            fit.append(beta)
        norms.append([dot(v[1:],v[1:]) for v in fit])
        same(res["coefficients"],[v[1:] for v in fit])
        same(res["intercept"],[v[0] for v in fit])
        same(res["holdout"],[[dot(r,v) for v in fit] for r in H])
        same(res["weighted_objective"],objective)
        same(res["grad_coef"],[[0]*3]*2)
        same(res["grad_intercept"],[0,0])
    assert norms[0][0]>norms[1][0] and norms[0][1]<norms[1][1]
    assert max(errs)<1e-10
    return dict(independent="rational_unpenalized_intercept_KKT",train_rows=len(X),heldout_rows=len(H),
                features=3,exact_feature_rank=2,scalar_checks=len(errs),max_abs_error=max(errs),
                per_target_shrinkage_verified=True)

if __name__=="__main__":
    print(json.dumps(audit(json.load(sys.stdin)),sort_keys=True))
