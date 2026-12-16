"""Independent class-complement token counting and 60-digit posterior normalization."""
import json,sys
from math import isfinite
from decimal import Decimal as D,localcontext
from pathlib import Path
FIX=json.loads(Path(__file__).with_name("fixture.json").read_bytes())
def expected():
    with localcontext() as c:
        c.prec=60
        ids=sorted(set(FIX["y"]))
        rows=list(zip(FIX["x"],FIX["y"],FIX["w"],strict=True))
        width=len(FIX["alpha"])
        count=[[sum(w*r[j] for r,y,w in rows if y==i) for j in range(width)] for i in ids]
        mass=[sum(w for r,y,w in rows if y==i) for i in ids]
        runs=[]
        for norm in (False,True):
            coef=[];probs=[];labels=[]
            for i in ids:
                comp=[a+sum(w*r[j] for r,y,w in rows if y!=i) for j,a in enumerate(FIX["alpha"])]
                penalty=[(D(sum(comp))/v).ln() for v in comp]
                coef.append([v/sum(penalty) for v in penalty] if norm else penalty)
            for r in FIX["hold"]:
                likelihood=[sum(n*p for n,p in zip(r,w,strict=True)).exp() for w in coef]
                probs.append([v/sum(likelihood) for v in likelihood])
                labels.append(ids[max(range(len(ids)),key=lambda j:likelihood[j])])
            runs.append(dict(counts=count,class_mass=mass,coef=coef,p=probs,label=labels))
        return dict(runs=runs+runs,refused=[True,True])
def audit(out):
    e=[]
    def match(a,b):
        if isinstance(b,dict):
            assert set(a)==set(b)
            for k in b: match(a[k],b[k])
        elif isinstance(b,list):
            assert isinstance(a,list)
            for x,y in zip(a,b,strict=True): match(x,y)
        elif isinstance(b,bool): assert a is b
        else:
            r=abs(a-float(b));assert isfinite(r) and r<5e-12,(a,b)
            e.append(r)
    match(out,expected())
    return dict(numeric_checks=len(e),refusals=2,max_abs=max(e),synthetic=True)
if __name__=="__main__": print(json.dumps(audit(json.load(sys.stdin)),sort_keys=True))
