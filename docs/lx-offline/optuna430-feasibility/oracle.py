"""Independent exact objective, selection, and holdout oracle (no Optuna, sklearn or NumPy)."""
from itertools import product
from fractions import Fraction as F
from pathlib import Path
import json
import math
import sys
DATA=json.loads(Path(__file__).with_name("fixture.json").read_bytes(),parse_float=F)

def row(x,d):
    return [F(x)**i for i in range(d+1)]

def mat(d,a,data):
    r=[row(x,d) for x,_ in data["train"]]
    t=[y for _,y in data["train"]]
    n=d+1
    return [[sum(x[i]*x[j] for x in r)+(a if i==j and i else 0) for j in range(n)]
               +[sum(x[i]*z for x,z in zip(r,t,strict=True))] for i in range(n)]

def regress(d,a,data):
    A=mat(d,a,data)
    for i in range(len(A)):
        p=next(k for k in range(i,len(A)) if A[k][i])
        A[i],A[p]=A[p],A[i]
        A[i]=[v/A[i][i] for v in A[i]]
        for k in range(len(A)):
            if i!=k:
                A[k]=[u-A[k][i]*v for u,v in zip(A[k],A[i],strict=True)]
    out=[r[-1] for r in A]
    assert all(sum(c*d for c,d in zip(a[:-1],out,strict=True))==a[-1] for a in mat(d,a,data))
    return out

def predict(w,split):
    return [sum(c*v for c,v in zip(w,row(x,len(w)-1),strict=True)) for x,_ in split]

def mse(p,split):
    return sum((a-y)**2 for a,(_,y) in zip(p,split,strict=True))/len(split)

def expected(data):
    keys=sorted(product(data["space"]["degree"],data["space"]["alpha"]))
    candidates={k:mse(predict(regress(*k,data),data["validation"]),data["validation"]) for k in keys}
    order=sorted(keys,key=candidates.__getitem__)
    k=order[0]
    assert k==(2,4) and candidates[k]<candidates[order[1]]
    test=predict(regress(*k,data),data["test"])
    return {"trials":[[*z,candidates[z]] for z in keys],"selected":list(k),
            "test_prediction":test,"test_mse":mse(test,data["test"])}

def check_numbers(result):
    true=expected(DATA)
    errors=[]
    def check(a,b):
        if isinstance(b,list):
            assert isinstance(a,list)
            for m,n in zip(a,b,strict=True):
                check(m,n)
        else:
            assert type(a) in (int,float) and math.isfinite(a)
            errors.append(abs(a-float(b)))
    assert set(result)==set(true)
    for k in true:
        check(result[k],true[k])
    assert max(errors)<1e-10
    # Adversarially change held-out labels, verifying only reported held-out loss changes.
    shifted={**DATA,"test":[[x,y+1000] for x,y in DATA["test"]]}
    alt=expected(shifted)
    assert all(true[k]==alt[k] for k in ("trials","selected","test_prediction"))
    assert true["test_mse"]!=alt["test_mse"]
    return dict(validation_trials=6,selected=true["selected"],checks=len(errors),max_abs_error=max(errors),
                validation_mse=str(next(x[2] for x in true["trials"] if x[:2]==true["selected"])),
                heldout_predictions=[str(x) for x in true["test_prediction"]],heldout_mse=str(true["test_mse"]))

if __name__=="__main__":
    print(json.dumps(check_numbers(json.load(sys.stdin)),sort_keys=True))
