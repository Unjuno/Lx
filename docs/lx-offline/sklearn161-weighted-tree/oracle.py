"""Fraction exhaustive split scoring and independent tree routing."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
import sys
DATA=json.loads(Path(__file__).with_name("fixture.json").read_bytes())

def audit(out):
    x=DATA["train"]
    y=DATA["labels"]
    weights=DATA["weights"]
    def mass(rows,W):
        return [sum(W[i] for i in rows if y[i]==j) for j in range(3)]
    def impurity(rows,W):
        v=mass(rows,W)
        n=sum(v)
        return 1-sum(F(k,n)**2 for k in v)
    def best(rows,W):
        candidates=[]
        for f in range(len(x[0])):
            levels=sorted({x[i][f] for i in rows})
            for a,b in zip(levels[:-1],levels[1:],strict=True):
                q=F(a+b,2)
                L=[i for i in rows if x[i][f]<=q]
                R=[i for i in rows if x[i][f]>q]
                loss=sum(sum(mass(j,W))*impurity(j,W) for j in (L,R))
                candidates.append((loss,f,q,L,R))
        candidates.sort()
        assert len(candidates)>1 and candidates[0][0]<candidates[1][0]
        return candidates[0]
    nodes=[]
    gains=[F(0),F(0)]
    def build(rows,depth=0):
        k=len(nodes)
        n=sum(mass(rows,weights))
        g=impurity(rows,weights)
        row=dict(counts=len(rows),mass=n,impurity=g,value=[F(z,n) for z in mass(rows,weights)],
                 feature=-2,threshold=-2,children_left=-1,children_right=-1)
        nodes.append(row)
        if depth<2 and g:
            loss,f,q,L,R=best(rows,weights)
            assert loss<n*g
            gains[f]+=n*g-loss
            row.update(feature=f,threshold=q,children_left=build(L,depth+1),children_right=build(R,depth+1))
        return k
    ids=list(range(len(x)))
    build(ids)
    _,fu,tu,*_=best(ids,[1]*len(x))
    assert (nodes[0]["feature"],nodes[0]["threshold"])==(1,F(7,2)) and (fu,tu)==(0,F(21,2))
    expected={k:[n[k] for n in nodes] for k in nodes[0]}
    expected.update(classes=[0,1,2],unweighted_root=[fu,tu],importances=[g/sum(gains) for g in gains],
                    leaves=[],pred=[],proba=[],paths=[])
    for h in DATA["heldout"]:
        k=0
        path=[k]
        while nodes[k]["feature"]!=-2:
            v=nodes[k]
            branch="children_left" if F(str(h[v["feature"]]))<=v["threshold"] else "children_right"
            k=v[branch]
            path.append(k)
        prob=nodes[k]["value"]
        expected["leaves"].append(k)
        expected["paths"].append(path)
        expected["pred"].append(max(range(3),key=prob.__getitem__))
        expected["proba"].append(prob)
    errors=[]
    def same(a,b):
        if type(b)==list:
            assert type(a)==list
            for m,n in zip(a,b,strict=True):
                same(m,n)
        else:
            assert type(a) in (int,float) and math.isfinite(a)
            errors.append(abs(a-float(b)))
    assert set(out)==set(expected)
    for k,v in expected.items():
        same(out[k],v)
    assert max(errors)<=1e-12
    return dict(independent="exhaustive_fraction_gini",nodes=len(nodes),features=2,heldout=len(DATA["heldout"]),
                every_split_unique=True,cells_checked=len(errors),max_abs_error=max(errors),
                weighted_root=[1,3.5],unweighted_root=[0,10.5],leaf_predictions=expected["pred"])
if __name__=="__main__":
    print(json.dumps(audit(json.load(sys.stdin)),sort_keys=True))
