"""Independent regularized covariance and Gaussian-posterior oracle."""
import json
import math
from fractions import Fraction as F
from pathlib import Path

HERE=Path(__file__).resolve().parent


def reference(data):
    d=json.loads(data,parse_float=F)
    queries=d["queries"]
    def fit(classes, priors):
        cov,means=[],[]
        for label in classes:
            x=[row for row,j in zip(d["training"],d["labels"]) if j==label]
            mu=[sum(F(r[k]) for r in x)/len(x) for k in range(2)]
            reg=F(d["reg_param"])
            co=[[((1-reg)*sum((r[i]-mu[i])*(r[j]-mu[j]) for r in x)/(len(x)-1)
                  +(reg if i==j else 0)) for j in range(2)] for i in range(2)]
            means.append(mu)
            cov.append(co)
        scores=[]
        for row in queries:
            values=[]
            for p,mu,((a,b),(c,e)) in zip(priors,means,cov):
                det=a*e-b*c
                if det<=0 or b!=c:
                    raise ValueError("bad reference covariance")
                u,v=[F(k)-i for k,i in zip(row,mu)]
                quad=(e*u*u-2*b*u*v+a*v*v)/det
                values.append(math.log(float(p))-.5*(math.log(float(det))+float(quad)))
            scores.append(values)
        probabilities=[]
        log_probabilities=[]
        for values in scores:
            shift=max(values)
            norm=math.log(sum(math.exp(x-shift) for x in values))
            logits=[x-shift-norm for x in values]
            log_probabilities.append(logits)
            probabilities.append(list(map(math.exp,logits)))
        return dict(classes=classes, predicted=[classes[max(range(len(r)),key=r.__getitem__)] for r in scores],
                    cov=[[[float(x) for x in row] for row in c] for c in cov],
                    scores=[v[1]-v[0] for v in scores] if len(classes)==2 else scores,
                    prob=probabilities,log_prob=log_probabilities)
    return dict(multi=fit([-7,3,12],d["multiclass_priors"]),
                binary=fit([-7,3],d["binary_priors"]))
