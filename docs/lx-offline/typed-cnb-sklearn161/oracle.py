"""Independent Decimal complement scores, pair-count AUC, rank AP, and canonical recovery."""
from decimal import Decimal as D,localcontext
from fractions import Fraction as Q
from pathlib import Path
from math import isfinite
import json,sys,hashlib
F=json.loads(Path(__file__).with_name("fixture.json").read_bytes())
def reference():
    classes=sorted(set(F["y"]))
    with localcontext() as c:
        c.prec=60
        weights=[]
        for k in classes:
            comp=[D(a+sum(w*r[j] for w,r,y in zip(F["weight"],F["train"],F["y"],strict=True) if y!=k)) for j,a in enumerate(F["alpha"])]
            weights.append([(sum(comp)/v).ln() for v in comp])
        rows=[]
        for r in F["queries"]:
            p=[sum(n*w for n,w in zip(r["x"],v,strict=True)).exp() for v in weights]
            rows.append(dict(id=r["id"],prediction=classes[max(range(len(p)),key=lambda j:p[j])],prob=[v/sum(p) for v in p]))
    return dict(schema="lx-probabilities/1",classes=classes,rows=rows)
def metrics(rows,truth):
    y={r["id"]:r["y"]==F["positive"] for r in truth}
    ix=sorted(set(F["y"])).index(F["positive"])
    ranked=sorted([(r["prob"][ix],y[r["id"]]) for r in rows],reverse=True)
    assert len({x for x,y in ranked})==len(ranked)
    flags=[y for x,y in ranked]
    n=sum(flags)
    ap=sum(Q(sum(flags[:i]),i) for i,v in enumerate(flags,1) if v)/n
    auc=Q(sum(not q for j,v in enumerate(flags) if v for q in flags[j+1:]),n*(len(flags)-n))
    return dict(ap=ap,auc=auc,positive=F["positive"])
def audit(out):
    a=reference()
    exp=metrics(a["rows"],F["truth"]);assert exp==dict(ap=Q(34,45),auc=Q(2,3),positive=7)
    alt=[dict(id=r["id"],y={"q1":2,"q5":7}.get(r["id"],r["y"])) for r in F["truth"]]
    exp2=metrics(a["rows"],alt);assert exp2!=exp
    want=dict(artifact=a,score=exp,perturbed_score=exp2,unaffected=True,recovered=True,rejected=[True]*8)
    e=[]
    def match(v,b):
        if isinstance(b,dict):
            assert set(v)==set(b)
            for k in b: match(v[k],b[k])
        elif isinstance(b,list):
            assert isinstance(v,list)
            for p,q in zip(v,b,strict=True): match(p,q)
        elif isinstance(b,(bool,str)): assert v==b
        else:
            err=abs(v-float(b));assert isfinite(err) and err<5e-12
            e.append(err)
    match({k:v for k,v in out.items() if k!="digest"},want)
    payload=json.dumps(out["artifact"],sort_keys=True,separators=(",",":"),allow_nan=False).encode()
    assert hashlib.sha256(payload).hexdigest()==out["digest"]
    return dict(numeric_checks=len(e),refusals=8,leakage=False,recovered_sha256=out["digest"],max_abs=max(e),synthetic=True)
if __name__=="__main__": print(json.dumps(audit(json.load(sys.stdin)),sort_keys=True))
