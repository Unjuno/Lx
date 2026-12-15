"""Independent host exact-Fraction nearest-center oracle; never imports scikit-learn."""
from fractions import Fraction as F
import json
from pathlib import Path
import sys

d=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"),parse_float=F)
def vector(values):
    assert len(values)==3
    return tuple(F(x) for x in values)
train=tuple(map(vector,d["train"]))
test=tuple(map(vector,d["heldout"]))
seeds=tuple(map(vector,d["initialization"]))
ids=d["ids"]
assert len(train)==len(set(train))==12
assert len(test)==len(set(test))==len(ids)==len(set(ids))==17
assert not set(train)&set(test)
if len(sys.argv)==3:
    former=json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"),parse_float=F)
    assert not set(map(vector,former["heldout"]))&set(test)
assert len(seeds)==3

def assess(points,centers):
    rows=[]
    for point in points:
        squared=[sum(((x-y)**2 for x,y in zip(point,c,strict=True)),F(0)) for c in centers]
        order=sorted(range(len(squared)),key=squared.__getitem__)
        best,second=order[:2]
        assert squared[second]>squared[best]
        rows.append((best,squared[second]-squared[best],squared))
    return rows
seed_votes=assess(train,seeds)
groups=[tuple(p for p,(label,*_) in zip(train,seed_votes,strict=True) if label==k) for k in range(3)]
assert [len(g) for g in groups]==[4,4,4]
centers=tuple(tuple(sum(v,F(0))/len(g) for v in zip(*g,strict=True)) for g in groups)
assert centers==((1,0,0),(11,1,2),(0,11,-2))
training=assess(train,centers)
assert [row[0] for row in training]==[row[0] for row in seed_votes]
inertia=sum((ds[label] for label,_,ds in training),F(0))
assert inertia==36
tested=assess(test,centers)
expected=[0,1,2,0,1,0,2,2,1,0,1,0,1,2,0,1,1]
assert [row[0] for row in tested]==expected
assert [row[1] for row in tested[3:11]]==[F(5,4),F(5,4),F(11,8),F(11,8),F(11,8),F(11,8),F(1),F(1)]
assert test[9][:2]==test[10][:2] and test[14][:2]==test[15][:2]
print(json.dumps({
    "centers":[[int(x) for x in c] for c in centers],
    "inertia":int(inertia),
    "predictions":expected,
    "training_labels":[row[0] for row in training],
    "heldout":[{"id":i,"winner":label,"squared_margin":str(m),"squared_distances":[str(x) for x in ds]}
               for i,(label,m,ds) in zip(ids,tested,strict=True)],
},sort_keys=True,separators=(",",":")))
