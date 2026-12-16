"""Exact integer/Fraction SSE oracle; no LightGBM dependency."""
from fractions import Fraction as F
TRAIN=[((x,y),v) for _ in range(8) for x,y,v in ((0,0,0),(0,1,2),(1,0,8),(1,1,16))]
HELD=[(1.25,1.25),(-.25,-.25),(1.25,-.25),(-.25,1.25),(1.5,.75),(.75,-.5)]
# The on-disk split cut for binary-feature examples is between 0 and 1;
# holdout predictions only use negatives and values >=.75.
def derive():
    def mean(rows):return F(sum(v for _,v in rows),len(rows))
    def sse(rows):return sum((v-mean(rows))**2 for _,v in rows)
    def choose(rows):
        candidates=[]
        for k in range(2):
            l=[q for q in rows if q[0][k]==0];r=[q for q in rows if q[0][k]==1]
            if l and r:candidates.append((sse(rows)-sse(l)-sse(r),k,l,r))
        candidates.sort(reverse=True)
        assert candidates and candidates[0][0]>0
        assert len(candidates)==1 or candidates[0][0]>candidates[1][0]
        return candidates[0]
    gains=[0,0]; counts=[0,0]
    def grow(rows,depth):
        if depth==0:return (mean(rows),)
        gain,k,l,r=choose(rows)
        gains[k]+=int(gain);counts[k]+=1
        return (k,grow(l,depth-1),grow(r,depth-1))
    tree=grow(TRAIN,2)
    def predict(row,tree):
        while len(tree)>1:tree=tree[1+int(row[tree[0]]>0)]
        return int(tree[0])
    return dict(scores=[predict(row,tree) for row in HELD],gain=gains,split=counts)
if __name__=="__main__":
    import json
    out=derive()
    assert out==dict(scores=[16,0,8,2,16,8],gain=[968,272],split=[1,2]),out
    print(json.dumps(out,sort_keys=True))
