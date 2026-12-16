"""Closed-form exact grouped integer frequency design."""
import json
from fractions import Fraction as F
COUNTS=(1,1,8)
TABLE=[((x,z),y,COUNTS[x]) for x,y in enumerate((0,5,9)) for z in (-1,1)]
HELD=((-1.,3.),(1.,-3.),(2.,0.),(3.,2.))
def expand():
    return [(x,y,1) for x,y,w in TABLE for _ in range(w)]
def oracle(rows):
    def avg(g):return F(sum(w*y for _,y,w in g),sum(w for _,_,w in g))
    def loss(g):return sum(w*(y-avg(g))**2 for _,y,w in g)
    choices=[]
    for k in range(2):
        for cutoff in sorted({x[k] for x,_,_ in rows})[:-1]:
            low=[r for r in rows if r[0][k]<=cutoff]; hi=[r for r in rows if r[0][k]>cutoff]
            choices.append((loss(low)+loss(hi),k,cutoff,avg(low),avg(hi)))
    choices.sort()
    s,k,c,lo,hi=choices[0]; assert s<choices[1][0]
    return dict(feature=k,cut=c,gain=loss(rows)-s,
                scores=[lo if x[k]<=c else hi for x in HELD],partition=[int(x[k]>c) for x in HELD])
if __name__=="__main__":
    a=oracle(TABLE); b=oracle(expand()); c=oracle([(x,y,4*w) for x,y,w in TABLE])
    assert a==b and a["gain"]==F(676,5) and c["gain"]==4*a["gain"]
    assert a["feature"]==0 and a["scores"]==[F(5,2),F(5,2),9,9] and c["scores"]==a["scores"]
    print(json.dumps(dict(original=a,expanded=b,scaled=c),default=str,sort_keys=True))
