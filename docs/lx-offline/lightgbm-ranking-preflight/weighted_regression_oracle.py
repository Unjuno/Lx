"""A priori weighted stump oracle using exact rational arithmetic, no runtime dependency."""
from fractions import Fraction as F
import json
X=(0,0,1,1,2,2)
Y=(0,0,5,5,9,9)
BASE=(1,)*6
WEIGHTED=(1,1,1,1,8,8)
HELD=(-1,1,2,3)
def derive(w):
    def average(ix):return F(sum(w[i]*Y[i] for i in ix),sum(w[i] for i in ix))
    def loss(ix):
        mu=average(ix)
        return sum(w[i]*(Y[i]-mu)**2 for i in ix)
    n=range(len(X));parent=loss(n)
    cuts=[]
    for k in sorted(set(X))[:-1]:
        left=[i for i in n if X[i]<=k];right=[i for i in n if X[i]>k]
        cuts.append((loss(left)+loss(right),k,average(left),average(right)))
    cuts.sort()
    best,k,l,r=cuts[0]
    assert best<cuts[1][0]
    return dict(cut=k,gain=parent-best,loss=best,alternate_loss=cuts[1][0],
                predict=tuple(l if x<=k else r for x in HELD),ordinal_leaves=tuple(int(x>k) for x in HELD))
if __name__=="__main__":
    a,b=derive(BASE),derive(WEIGHTED)
    assert (a["cut"],b["cut"])==(0,1)
    assert (a["loss"],a["alternate_loss"],b["loss"],b["alternate_loss"])==(16,25,25,F(256,9))
    assert a["predict"]==(0,7,7,7) and b["predict"]==(F(5,2),F(5,2),9,9)
    print(json.dumps({"unweighted":a,"weighted":b},default=str,sort_keys=True))
