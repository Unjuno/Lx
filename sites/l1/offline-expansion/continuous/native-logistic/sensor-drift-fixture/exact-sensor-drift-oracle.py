"""Independent high-precision oracle: damped Newton and direct ranking."""
from decimal import Decimal as D, localcontext
import json
from pathlib import Path
import sys

def sigmoid(z):
    if z>=0:
        return 1/(1+(-z).exp())
    e=z.exp()
    return e/(1+e)

def logit_loss(z,y):
    return max(z,D(0))+(1+(-abs(z)).exp()).ln()-y*z

def dot(a,b):
    return sum((x*y for x,y in zip(a,b,strict=True)),D(0))

def solve(a,b):
    n=len(b)
    rows=[list(x)+[rhs] for x,rhs in zip(a,b,strict=True)]
    for k in range(n):
        piv=max(range(k,n),key=lambda i:abs(rows[i][k]))
        rows[k],rows[piv]=rows[piv],rows[k]
        den=rows[k][k]
        assert abs(den)>D("1e-20"),"ill-conditioned reference"
        for j in range(k,n+1):rows[k][j]/=den
        for i in range(n):
            if i==k:continue
            v=rows[i][k]
            for j in range(k,n+1): rows[i][j]-=v*rows[k][j]
    return tuple(row[-1] for row in rows)

def rows(group):
    return [(D(1),*(D(v) for v in x)) for x in group["x"]],tuple(map(D,group["y"]))

def objective(x,y,w,alpha,derivatives=False):
    dim=len(w)
    reg=alpha*sum(t*t for t in w[1:])/2
    g=[D(0),*(alpha*t for t in w[1:])]
    h=[[alpha if i==j and i>0 else D(0) for j in range(dim)]for i in range(dim)]
    loss=reg
    for row,t in zip(x,y,strict=True):
        z=dot(row,w)
        loss+=logit_loss(z,t)
        if not derivatives:continue
        p=sigmoid(z)
        var=p*(1-p)
        for i in range(dim):
            g[i]+=(p-t)*row[i]
            for j in range(i+1):
                v=var*row[i]*row[j]
                h[i][j]+=v
                if j!=i:h[j][i]+=v
    return loss,g,h

def scores(p,y):
    n=len(y)
    guesses=[int(a>D("0.5")) for a in p]
    confusion=[[0,0],[0,0]]
    for t,b in zip(y,guesses,strict=True):confusion[int(t)][b]+=1
    ps=[v for v,t in zip(p,y,strict=True) if t==1]
    ns=[v for v,t in zip(p,y,strict=True) if t==0]
    auc=sum(D(1) if a>b else D("0.5") if a==b else D(0) for a in ps for b in ns)/(len(ps)*len(ns))
    brier=sum((v-t)**2 for v,t in zip(p,y,strict=True))/n
    logloss=-sum((v if t else (1-v)).ln() for v,t in zip(p,y,strict=True))/n
    return {"labels":guesses,"confusion":confusion,"accuracy":float(sum(confusion[i][i] for i in (0,1))/D(n)),
            "auc":float(auc),"brier":float(brier),"log_loss":float(logloss)}

def reference(raw):
    with localcontext() as ctx:
        ctx.prec=58
        d=json.loads(raw,parse_float=D)
        x,y=rows(d["train"])
        q,t=rows(d["heldout"])
        assert len(x)==192 and len(q)==64 and all(len(v)==7 for v in x+q)
        assert set(d["train"]["batch"])==set(range(12)) and set(d["heldout"]["batch"])==set(range(12,16))
        assert not (set(x)&set(q))
        assert 0<sum(y)<D(len(y))/2 and 0<sum(t)<D(len(t))/2
        assert d["solver"]["C"]==D("0.75")
        alpha=1/d["solver"]["C"]
        w=tuple(D(0) for _ in range(7))
        steps=0
        for step in range(18):
            loss,g,h=objective(x,y,w,alpha,True)
            norm=max(map(abs,g))
            if norm<D("1e-24"):break
            v=solve(h,g)
            move=D(1)
            directional=dot(v,g)
            assert directional>0
            for i in range(16):
                w1=tuple(a-move*b for a,b in zip(w,v,strict=True))
                if objective(x,y,w1,alpha)[0]<loss-D("0.0001")*move*directional:
                    w=w1; steps+=1;break
                move/=2
            else: raise RuntimeError("reference line-search failed")
        else: raise RuntimeError("reference not converged")
        p=[sigmoid(dot(v,w)) for v in q]
        min_margin=min(abs(v-D("0.5")) for v in p)
        assert min_margin>D("1e-6")
        result=scores(p,t)
        naive=scores([sum(y)/len(y)]*len(t),t)
        naive.pop("labels")
        return {
            "intercept":float(w[0]),"coef":[float(a) for a in w[1:]],"train_positive":int(sum(y)),
            "heldout_positive":int(sum(t)),"train_mean_regularized_objective":float(loss/len(y)),
            "independent_newton_steps":steps,"decimal_gradient_linf":str(norm),
            "min_probability_threshold_margin":float(min_margin),
            "probabilities_class_1":[float(a) for a in p],
            "heldout":result,"intercept_only_heldout":naive,
            "tolerance":{"coef_abs":1e-6,"probability_abs":2e-7,"mean_objective_abs":5e-10,
                         "log_loss_abs":2e-7,"brier_abs":2e-7,"auc_abs":1e-12,"accuracy_abs":1e-12},
        }

if __name__=="__main__":
    print(json.dumps(reference(Path(sys.argv[1]).read_text(encoding="utf-8")),sort_keys=True,separators=(",",":"),allow_nan=False))
