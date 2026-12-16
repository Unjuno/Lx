"""Independent held-out GaussianNB and leakage observer (stdlib only)."""
from fractions import Fraction as F
import json
import math
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent


def distinct(items):
    row=dict(items)
    if len(row)!=len(items):
        raise ValueError("duplicate key")
    return row


def moments(points):
    columns=list(zip(*points))
    mean=[sum(col)/len(col) for col in columns]
    var=[sum((x-m)**2 for x in col)/len(col) for col,m in zip(columns,mean)]
    return mean,var


def probabilities(data,train,test):
    x=[list(map(F,row)) for row in data["rows"]]
    y=data["labels"]
    epsilon=F(data["var_smoothing"])*max(moments([x[i] for i in train])[1])
    params=[]
    for k in (0,1):
        rows=[x[i] for i in train if y[i]==k]
        if not rows:
            raise ValueError("class absent from training")
        mean,var=moments(rows)
        params.append((F(len(rows),len(train)),mean,[v+epsilon for v in var]))
    out=[]
    for i in test:
        scores=[math.log(float(p))-.5*sum(math.log(float(v))+float((a-b)**2/v)
                                         for a,b,v in zip(x[i],mean,var))
                for p,mean,var in params]
        z=max(scores)
        weights=[math.exp(s-z) for s in scores]
        out.append((int(scores[1]>scores[0]),weights[1]/sum(weights)))
    return out


def observe(data,raw):
    if not 0<len(raw)<4000:
        raise ValueError("wrong output size")
    truth=json.loads(data,parse_float=F,object_pairs_hook=distinct)
    got=json.loads(raw,object_pairs_hook=distinct)
    if type(got) is not dict or set(got)!={"row","group"}:
        raise ValueError("wrong validation result")
    y,g=truth["labels"],truth["groups"]
    n=len(y)
    result={}
    for mode,folds in got.items():
        if type(folds) is not list or len(folds)!=3:
            raise ValueError("wrong fold count")
        seen=set()
        fp=tp=fn=tn=leak=0
        error=brier=0.
        for j,f in enumerate(folds):
            if type(f) is not dict or set(f)!={"test","label","probability"}:
                raise ValueError("wrong fold result")
            test,lab,prob=f["test"],f["label"],f["probability"]
            if (type(test) is not list or len(test)!=9 or any(type(i) is not int or not 0<=i<n for i in test)
                    or len(set(test))!=9 or seen.intersection(test)
                    or type(lab) is not list or type(prob) is not list or len(lab)!=9 or len(prob)!=9):
                raise ValueError("invalid held-out membership")
            if mode=="row" and test!=list(range(j*9,j*9+9)):
                raise ValueError("wrong KFold index order")
            split=set(test)
            seen.update(split)
            train=[i for i in range(n) if i not in split]
            shared={g[i] for i in train}&{g[i] for i in test}
            if mode=="group" and (shared or len({g[i] for i in test})!=3):
                raise ValueError("group leakage")
            if mode=="row" and len(shared)!=9:
                raise ValueError("missing positive control for leakage")
            leak+=sum(g[i] in shared for i in test)
            expected=probabilities(truth,train,test)
            for i,z,p,(want,oracle) in zip(test,lab,prob,expected):
                if (type(z) is not int or z!=want or type(p) not in (float,int)
                        or not 0<=p<=1 or abs(p-oracle)>5e-12):
                    raise ValueError("prediction or posterior mismatch")
                error=max(error,abs(p-oracle))
                brier+=(p-y[i])**2
                tp+=int(y[i]==1 and z==1)
                fp+=int(y[i]==0 and z==1)
                tn+=int(y[i]==0 and z==0)
                fn+=int(y[i]==1 and z==0)
        if len(seen)!=n:
            raise ValueError("missing held-out rows")
        result[mode]=dict(held_out=n,rows_with_training_subject=leak,
                          confusion=[tn,fp,fn,tp],balanced_accuracy=.5*(tn/(tn+fp)+tp/(tp+fn)),
                          accuracy=(tn+tp)/n,brier=brier/n,max_probability_error=error)
    if result["row"]["balanced_accuracy"]-result["group"]["balanced_accuracy"]<.2:
        raise ValueError("fixture failed to demonstrate leakage")
    return result


if __name__=="__main__":
    print(json.dumps(observe((HERE/"cv-job.json").read_bytes(),sys.stdin.buffer.read()),
                     separators=(",",":"),allow_nan=False))
