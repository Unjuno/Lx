import json, scipy
from math import factorial
from pathlib import Path
from oracle_krogh import check
scipy.__path__.insert(0,str(Path("host/scipy").resolve()))
from scipy.interpolate import KroghInterpolator,calibrate

def data(coef,sites,orders):
    x=[];y=[]
    for t,n in zip(sites,orders,strict=True):
        for k in range(n):
            x.append(t)
            y.append(sum(v*factorial(j)/factorial(j-k)*t**(j-k)
                         for j,v in enumerate(coef) if j>=k))
    return x,y

a,b=data([2,-3,1,.5],[-1,1],[2,2])
c,d=data([-1,.5,2,1,-.5,2],[-1,-.25,1],[2,1,3])
e,f=data([1,0,1,.5,2,-.5],[-.5,0,1/128,.5],[1,2,1,2])
cases={"calibration-slope":(a,b,[-1,-.875,0,.375,1]),"curvature":(c,d,[-1,-.75,-.25,.125,1]),
       "close-nodes":(e,f,[-.5,0,1/256,1/128,.0625,.5]),
       "arbitrary-readings":([-1,-.5,-.5,.75],[7,2,-5,1],[-1,-.75,-.5,0,.75])}
results={k:check(*v,calibrate(*v)) for k,v in cases.items()}
refused=0
for bad in [([1,0],[1,0],[0]),([0,0,0,0,1],[1,2,3,4,5],[0]),([0,1/256],[1,2],[0]),
            ([0,1],[1,2],[-.5]),([0,1],[1,float("nan")],[0])]:
    try:calibrate(*bad)
    except ValueError:refused+=1
assert refused==5
print(json.dumps(dict(host=scipy.__version__,upstream=KroghInterpolator.__module__,cases=results,
                      refusals=refused,guest_instances=0)))
