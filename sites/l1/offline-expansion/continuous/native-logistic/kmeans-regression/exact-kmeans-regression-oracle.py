"""Exact independent oracle for a distinct KMeans regression fixture."""
from fractions import Fraction as F
import json
from pathlib import Path
import sys

d=json.loads(Path(sys.argv[1]).read_text(),parse_float=F)
x=[tuple(map(F,t)) for t in d["train"]]
init=[tuple(map(F,t)) for t in d["initialization"]]
q=[tuple(map(F,t)) for t in d["heldout"]]
assert len(set(x))==len(set(q))==12 and not set(x)&set(q)
assert len(init)==3 and all(len(t)==2 for t in x+q+init)
assert len(d["ids"])==len(set(d["ids"]))==12
def solve(points,centers):
    result=[]
    for p in points:
        sq=tuple(sum((u-v)**2 for u,v in zip(p,c,strict=True)) for c in centers)
        order=sorted(range(len(sq)),key=sq.__getitem__)
        a,b=order[:2]
        assert sq[a]<sq[b]
        result.append((a,sq[a],sq[b]-sq[a]))
    return result

initial=solve(x,init)
labels=[row[0] for row in initial]
assert labels==[0,1,2]*4
means=[]
for label in range(3):
    rows=[t for t,i in zip(x,labels,strict=True) if i==label]
    assert len(rows)==4
    means.append(tuple(sum(v)/len(rows) for v in zip(*rows,strict=True)))
assert means==[(-5,F(-9,8)),(F(9,8),5),(7,F(-25,8))]
fixed=solve(x,means)
assert [row[0] for row in fixed]==labels
inertia=sum(row[1] for row in fixed)
assert inertia==F(185,16)
test=solve(q,means)
predictions=[row[0] for row in test]
assert predictions==[0,1,2,0,1,0,2,1,2,0,1,2]
assert min(row[2] for row in test)>F(1)
print(json.dumps({
    "centers":[[float(v) for v in t] for t in means],
    "inertia":float(inertia),
    "tolerance":1e-12,
    "predictions":predictions,
    "training_labels":labels,
    "squared_margin_by_id":{i:str(row[2]) for i,row in zip(d["ids"],test,strict=True)},
},sort_keys=True,separators=(",",":")))
