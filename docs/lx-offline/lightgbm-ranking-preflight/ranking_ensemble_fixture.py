"""Preregistered synthetic two-factor grouped ranking, no benchmark bytes."""
import math
import ranking_table as t
FEATURES=["x_factor","y_factor"]
TRAIN_CELLS=[(0,0),(0,1),(1,0),(1,1)]
HELD_CELLS=[[(-.25,-.25),(-.25,1.25),(1.25,-.25),(1.25,1.25)],
            [(1.25,1.25),(-.25,1.25),(1.25,-.25),(-.25,-.25)],
            [(-.25,1.25),(-.25,-.25),(1.25,1.25),(1.25,-.25)]]
def fit_table():
    train=[]
    for q in range(8):
        order=TRAIN_CELLS[q%4:]+TRAIN_CELLS[:q%4]
        if q%2:order=order[::-1]
        train.append(dict(id=f"train{q}",rows=[dict(doc=f"fit{q}_{i}",features=list(x),grade=2*x[0]+x[1]) for i,x in enumerate(order)]))
    held=[dict(id=f"held{q}", rows=[dict(doc=f"ev{q}_{i}",features=list(x),grade=2*int(x[0]>0)+int(x[1]>0)) for i,x in enumerate(order)]) for q,order in enumerate(HELD_CELLS)]
    return t.wire(dict(schema=t.SPEC,columns=FEATURES,train=train,holdout=held))
def assess(held, scores, leaves, ntrees):
    rows,grades,groups,order=held
    assert len(rows)==len(scores)==len(leaves)
    assert all(type(s) is float and math.isfinite(s) for s in scores)
    assert all(len(p)==ntrees and all(type(x) is int and 0<=x<8 for x in p) for p in leaves)
    query=[];i=0
    def dcg(values):return math.fsum(((1<<y)-1)/math.log2(j+2) for j,y in enumerate(values[:4]))
    for n,(qid,docs) in zip(groups,order,strict=True):
        ss=scores[i:i+n];gg=grades[i:i+n]; ll=leaves[i:i+n]
        sorted_ix=sorted(range(n),key=lambda x:(-ss[x],x))
        query.append(dict(id=qid,scores=ss,leaves=ll,rank=[docs[x] for x in sorted_ix],
                          ndcg=dcg([gg[x] for x in sorted_ix])/dcg(sorted(gg,reverse=True))))
        i+=n
    return dict(queries=query,mean_ndcg=math.fsum(q["ndcg"] for q in query)/len(query))
