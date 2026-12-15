"""Independent Decimal oracle for this new synthetic L2 logistic test."""
from decimal import Decimal as D, localcontext
import json
from pathlib import Path
import sys

d=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
x=[tuple(map(D,map(str,row))) for row in d["train"]]
y=list(map(D,d["labels"]))
q=[tuple(map(D,map(str,row))) for row in d["heldout"]]
assert len(x)==8 and len(y)==len(x) and len(q)==6
assert not set(x)&set(q) and d["C"]==1 and d["solver"]=="lbfgs"
with localcontext() as ctx:
    ctx.prec=56
    def slope(w):
        return w-2/(1+w.exp())-4/(1+(2*w).exp())
    a,b=D(0),D(4)
    assert slope(a)<0<slope(b)
    for _ in range(172):
        m=(a+b)/2
        if slope(m)>0: b=m
        else:a=m
    w=(a+b)/2
    def prob(v): return 1/(1+(-(v[0]-v[1])*w).exp())
    errors=[prob(v)-t for v,t in zip(x,y,strict=True)]
    g=[sum(errors),sum(p*v[0] for p,v in zip(errors,x,strict=True))+w,sum(p*v[1] for p,v in zip(errors,x,strict=True))-w]
    assert max(map(abs,g))<D("2e-50")
    p=[prob(v) for v in q]
    labels=[int(x>D("0.5")) for x in p]
    assert labels==[0,1,1,0,1,0] and min(abs(x-D("0.5")) for x in p)>D("0.05")
    print(json.dumps({
        "intercept":0.0,
        "coef":[float(w),float(-w)],
        "probability_class_1":[float(t) for t in p],
        "heldout_labels":labels,
        "full_gradient_linf":str(max(map(abs,g))),
        "coefficient_tolerance":2e-7,
        "probability_tolerance":2e-8,
    },sort_keys=True,separators=(",",":")))
