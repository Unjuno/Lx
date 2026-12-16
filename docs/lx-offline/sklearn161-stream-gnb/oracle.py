"""Independent exact online weighted Welford filter and Gaussian log density."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
import sys
FIXTURE=json.loads(Path(__file__).with_name("fixture.json").read_bytes())

def audit(result):
    data=FIXTURE
    classes=data["classes"]
    errors=[]
    predictions=[]
    def same(a,b):
        if type(b)==list:
            assert type(a)==list
            for x,y in zip(a,b,strict=True):
                same(x,y)
        else:
            assert type(a) in (int,float) and math.isfinite(a)
            errors.append(abs(a-float(b)))
    for plan,got in zip(data["splits"],result,strict=True):
        masses=[0]*3
        means=[[F(0),F(0)] for _ in classes]
        M2=[[F(0),F(0)] for _ in classes]
        counts=[]
        j=iter(data["rows"])
        for block in plan:
            for _ in range(block):
                label,*x,w=next(j)
                k=classes.index(label)
                m=masses[k]+w
                for d in range(2):
                    delta=F(x[d])-means[k][d]
                    means[k][d]+=delta*F(w,m)
                    M2[k][d]+=w*delta*(F(x[d])-means[k][d])
                masses[k]=m
            counts.append(masses[:])
        assert next(j,None) is None and counts[0][1:]==[0,0]
        assert masses==[8,9,5]
        var=[[s/n for s in row] for row,n in zip(M2,masses,strict=True)]
        pi=[F(n,sum(masses)) for n in masses]
        probs=[]
        labels=[]
        for x in data["heldout"]:
            logp=[math.log(p)-sum(math.log(2*math.pi*float(v)) + float((F(z)-u)**2/v)
                       for z,u,v in zip(x,mu,row,strict=True))/2
                  for p,mu,row in zip(pi,means,var,strict=True)]
            exp=[math.exp(l-max(logp)) for l in logp]
            probs.append([v/sum(exp) for v in exp])
            labels.append(classes[max(range(len(exp)),key=exp.__getitem__)])
        assert set(got)=={"classes","updates","prior","mean","variance","labels","posteriors"}
        assert got["classes"]==classes and got["updates"]==counts and got["labels"]==labels
        same(got["prior"],pi)
        same(got["mean"],means)
        same(got["variance"],var)
        same(got["posteriors"],probs)
        predictions.append(got["posteriors"])
    partition=max(abs(x-y) for p in predictions for r,s in zip(p,predictions[0],strict=True)
                  for x,y in zip(r,s,strict=True))
    assert max(errors)<=1e-12 and partition<=1e-12
    return dict(independent="exact_weighted_welford",train_rows=11,heldout_rows=8,
                independent_checks=len(errors),partition_posterior_max_abs=partition,
                max_abs_error=max(errors),partitions=len(predictions),class_mass=[8,9,5])

if __name__=="__main__":
    print(json.dumps(audit(json.load(sys.stdin)),sort_keys=True))
