"""Independent rational contrast design and least-squares oracle."""
from fractions import Fraction as F
from pathlib import Path
import hashlib,json,math,sys
raw=Path("model.json").read_bytes();m=json.loads(raw,parse_float=F)
tr=m["train"];ho=m["holdout"]
center=F(sum(tr["x"]),len(tr["x"]))
assert center==1
contrast={"A":(1,0),"B":(0,1),"C":(-1,-1)}
def design(d):
    return [[1,a,b,t,a*t,b*t] for (a,b),t in zip((contrast[g] for g in d["batch"]),(x-center for x in d["x"]))]
X=design(tr);hold=design(ho)
dot=lambda a,b:sum(x*y for x,y in zip(a,b))
cols=list(zip(*X))
K=[[dot(a,b) for b in cols]+[dot(a,tr["y"])] for a in cols]
for i in range(6):
    pivot=K[i][i];assert pivot!=0
    K[i]=[v/pivot for v in K[i]]
    for j in range(6):
        if i!=j:K[j]=[x-K[j][i]*y for x,y in zip(K[j],K[i])]
beta=[r[-1] for r in K]
assert beta==[13,2,-1,3,-1,F(1,2)] and all(dot(x,beta)==y for x,y in zip(X,tr["y"]))
pred=[dot(x,beta) for x in hold]
assert pred==[26,5,19,F(3,2)] and m["unknown"]["batch"]==["D"]
# Holding centered values at the training mean distinguishes accidental refitting.
assert F(sum(ho["x"]),len(ho["x"]))!=center
if len(sys.argv)>1:
    q=json.loads(Path(sys.argv[1]).read_bytes())
    assert q["schema"]=="lx-patsy-batch-result-v1" and q["patsy"]=="1.0.3"
    assert q["model_sha256"]==hashlib.sha256(raw).hexdigest()
    s="C(batch, Sum, levels=['A', 'B', 'C'])"
    assert q["columns"]==["Intercept",s+"[S.A]",s+"[S.B]","center(x)",s+"[S.A]:center(x)",s+"[S.B]:center(x)"]
    assert q["train"]==X and q["held_out"]==hold and q["rank"]==6 and q["rejected_unknown"] is True
    for got,expected in [(q["coefficients"],beta),(q["prediction"],pred)]:
        assert len(got)==len(expected)
        assert all(math.isfinite(a) and abs(a-float(b))<1e-11 for a,b in zip(got,expected))
def enc(x):return [enc(y) for y in x] if isinstance(x,list) else str(x)
print(json.dumps(dict(center=str(center),training=enc(X),held_out=enc(hold),coefficients=enc(beta),prediction=enc(pred))))
