"""Balanced pure-leaf logistic boosting and held-out threshold analysis."""
import math
TRAIN=[(0.,0),(1.,0),(None,1),(None,1)]*4
HELD=[(0.,0),(1.,0),(None,1),(None,1),(0.,1),(None,0),(1.,0),(None,1)]
THRESHOLDS=(.5,.7,.85)
RATE=.25
def sigmoid(x):return 1/(1+math.exp(-x))
def scores_for(rounds):
    # Gap-free pure leaves: +delta=-gradient/Hessian=1/p and its mirror.
    margin=0.
    for _ in range(rounds):margin+=RATE/sigmoid(margin)
    return [sigmoid(margin if x is None else -margin) for x,_ in HELD]
def evaluate(scores):
    labels=[y for _,y in HELD]
    brier=math.fsum((p-y)**2 for p,y in zip(scores,labels,strict=True))/len(labels)
    log_loss=-math.fsum(math.log(p if y else 1-p) for p,y in zip(scores,labels,strict=True))/len(labels)
    rows=[]
    for th in THRESHOLDS:
        pairs=list(zip(labels,(p>=th for p in scores),strict=True))
        rows.append([sum((actual,pred)==(a,b) for actual,pred in pairs) for a,b in ((1,True),(0,True),(0,False),(1,False))])
    return dict(brier=brier,log_loss=log_loss,threshold_counts=rows)
if __name__=="__main__":
    import json
    a,b=[evaluate(scores_for(r)) for r in (1,3)]
    assert a["threshold_counts"]==[[3,1,3,1],[0,0,4,4],[0,0,4,4]]
    assert b["threshold_counts"]==[[3,1,3,1],[3,1,3,1],[0,0,4,4]]
    print(json.dumps(dict(one=a,three=b,one_scores=scores_for(1),three_scores=scores_for(3)),sort_keys=True))
