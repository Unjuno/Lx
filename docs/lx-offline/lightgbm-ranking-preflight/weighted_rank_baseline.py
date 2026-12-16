"""Independent first-iteration LambdaRank/Newton oracle, no LightGBM dependency."""
from collections import defaultdict
from itertools import combinations
import json
import math

GAIN=(0,1,3,7)
QUARTET=((1,1),(0,0),(0,3),(1,2))
ROWS=QUARTET*6
PROFILES={"pairs":[2]*12,"merged":[4]*6}
HELD=(((0,0),(1,1)),((1,3),(0,0)),((0,1),(1,3)))

def dcg(labels, k):
    return math.fsum(GAIN[y]/math.log2(2+i) for i,y in enumerate(labels[:k]))

def chunks(rows, sizes):
    if not isinstance(sizes,list) or not 2<=len(sizes)<=64 or any(type(g) is not int or not 2<=g<=64 for g in sizes) or sum(sizes)!=len(rows):
        raise ValueError("invalid query groups")
    pos=0
    for g in sizes:
        yield rows[pos:pos+g]
        pos+=g

def score_oracle(rows, sizes):
    # Equal initial model scores; ties are stable by input order. This uses
    # explicit pair loss and a Newton step, not a LightGBM binding or model.
    grad=defaultdict(list)
    hess=defaultdict(list)
    for query in chunks(rows,sizes):
        ideal=dcg(sorted((y for _,y in query),reverse=True),4)
        if ideal==0:
            continue
        for (i,(x,y)),(j,(xx,yy)) in combinations(enumerate(query),2):
            if y==yy:
                continue
            w=abs(GAIN[y]-GAIN[yy])*abs(1/math.log2(2+i)-1/math.log2(2+j))/ideal
            d=(-0.5 if y>yy else 0.5)*w
            grad[x].append(d)
            grad[xx].append(-d)
            hess[x].append(w*0.25)
            hess[xx].append(w*0.25)
    return {x:-math.fsum(grad[x])/math.fsum(hess[x]) for x in (0,1)}

def ndcg(rows, scores, k=4):
    predicted=[y for _,y in sorted(rows,key=lambda xy:-scores[xy[0]])]
    ideal=sorted((y for _,y in rows),reverse=True)
    return dcg(predicted,k)/dcg(ideal,k)

def expected():
    models={}
    for key,groups in PROFILES.items():
        scores=score_oracle(ROWS,groups)
        models[key]={"scores":[scores[0],scores[1]],
                     "ndcg_heldout":[ndcg(list(q),scores) for q in HELD]}
    assert models["pairs"]["scores"][0]<0<models["pairs"]["scores"][1]
    assert models["merged"]["scores"][1]<0<models["merged"]["scores"][0]
    assert models["pairs"]["ndcg_heldout"]==[1.0,1.0,1.0]
    assert all(x<1.0 for x in models["merged"]["ndcg_heldout"])
    return models

if __name__=="__main__":
    print(json.dumps(expected(),sort_keys=True,separators=(",",":")))
