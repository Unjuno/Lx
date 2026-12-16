"""Independent standard-library Gaussian density and exact sufficient statistics."""
from fractions import Fraction as F
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

DATA=json.loads(Path(__file__).with_name("fixture.json").read_bytes())
def reference():
    rows,labels,held=(DATA[k] for k in ("rows","labels","heldout"))
    classes=sorted(set(labels))
    by_class=[list(zip(*(r for r,l in zip(rows,labels) if l==label))) for label in classes]
    means=[[sum(c,F(0))/len(c) for c in columns] for columns in by_class]
    var=[[sum((F(x)-m)**2 for x in c)/len(c) for c,m in zip(cols,ms)]
         for cols,ms in zip(by_class,means)]
    prior=[F(len(c[0]),len(rows)) for c in by_class]
    probabilities=[]
    for r in held:
        logps=[math.log(float(p))-sum(
            (math.log(float(s)*2*math.pi)+float((F(x)-m)**2/s))/2
            for x,m,s in zip(r,ms,vs)
        ) for p,ms,vs in zip(prior,means,var)]
        exps=[math.exp(k-max(logps)) for k in logps]
        probabilities.append([v/sum(exps) for v in exps])
    model={"schema":"lx.sklearn161.gaussian-nb.numeric.v1","classes":classes,
           "n_features":len(rows[0]),"prior":list(map(float,prior)),
           "theta":[list(map(float,x)) for x in means],"var":[list(map(float,x)) for x in var]}
    return model,[classes[max(range(len(row)),key=row.__getitem__)] for row in probabilities],probabilities

def canonical(obj):
    return json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False).encode("ascii")

def audit(row,kind,model=None):
    want,labels,prob=reference()
    keys={"kind","model_sha256","labels","probabilities"}
    assert set(row)==(keys|{"model"} if kind=="train" else keys)
    assert row["kind"]==kind and row["labels"]==labels
    if kind=="train":
        model=row["model"]
    assert model is not None and set(model)==set(want)
    for k in ("schema","classes","n_features"):
        assert model[k]==want[k]
    errors=[]
    def compare(a,b):
        if type(b)==list:
            assert type(a)==list and len(a)==len(b)
            for x,y in zip(a,b,strict=True):
                compare(x,y)
        else:
            assert type(a) in (int,float) and math.isfinite(a)
            errors.append(abs(a-b))
    for k in ("prior","theta","var"):
        compare(model[k],want[k])
    compare(row["probabilities"],prob)
    assert max(errors)<=1e-12
    assert row["model_sha256"]==sha256(canonical(model)).hexdigest()
    return {"observed_model_sha256":row["model_sha256"],"labels":labels,
            "posterior_cells":sum(map(len,prob)),"max_abs_error":max(errors)}

if __name__=="__main__":
    kind=sys.argv[1]
    model=json.loads(Path(sys.argv[2]).read_bytes()) if kind=="predict" else None
    print(json.dumps(audit(json.load(sys.stdin),kind,model),allow_nan=False,sort_keys=True))
