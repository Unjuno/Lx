"""Exact independent pairwise AUC for a preregistered missingness-shift canary."""
from fractions import Fraction
TRAIN=[(0.,0),(1.,0),(None,1),(None,1)]*4
# Cohort is audit metadata, never a feature supplied to train/predict.
COHORTS={"stable":[(0.,0),(1.,0),(None,1),(None,1)]*3,
         "shifted":[(0.,1),(1.,1),(None,0),(None,0)]}
def pair_auc(scores,labels):
    pos=[];neg=[]
    for score,label in zip(scores,labels,strict=True):
        assert label in (0,1)
        (pos if label else neg).append(score)
    assert pos and neg
    wins=sum(a>b for a in pos for b in neg)
    ties=sum(a==b for a in pos for b in neg)
    return Fraction(2*wins+ties,2*len(pos)*len(neg))
def reference():
    rows=sum(COHORTS.values(),[])
    # Monotone score ordering inferred from the pure-leaf logistic Newton sign,
    # not from the fitted learner; independence requires no native imports.
    stable,shifted=(pair_auc([int(x is None) for x,_ in q],[y for _,y in q]) for q in COHORTS.values())
    pooled=pair_auc([int(x is None) for x,_ in rows],[y for _,y in rows])
    assert (stable,shifted,pooled)==(1,0,Fraction(3,4))
    return dict(stable=stable,shifted=shifted,pooled=pooled)
if __name__=="__main__":
    assert pair_auc([0,0],[0,1])==Fraction(1,2)
    assert pair_auc([0,1,0,1],[1,1,0,0])==Fraction(1,2)
    print({k:str(v) for k,v in reference().items()})
