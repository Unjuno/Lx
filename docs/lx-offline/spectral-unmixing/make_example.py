"""Reproduce synthetic, physically bounded mixtures independently of the guest."""
from decimal import Decimal as D, localcontext
import json
from verify_workload import references

grid=[-3,-2,-1,0,1,2,3]
irregular=[-3,-2,-1.5,-.5,1,2,3]
def line(center,s,g):return dict(center_ghz=center,sigma_ghz=s,gamma_ghz=g)
p=line(-.75,.5,0)
q=line(.5,.5,.2)
far=line(0,0,.7)
bare=line(0,.75,.1)

def case(i,x,lines,uv=None,observed=None):
    c=dict(id=i,offset_ghz=x,observed_uw_per_ghz=[0]*len(x),lines=lines)
    if uv is not None:
        with localcontext() as ctx:
            ctx.prec=240
            _,_,(p,q),_=references(c)
            a,b=map(D,uv)
            y=[float(a*u+b*v) for u,v in zip(p,q,strict=True)]
        if min(y)<0:raise ValueError("fixture has negative observed power")
        c["observed_uw_per_ghz"]=y
    else:c["observed_uw_per_ghz"]=observed
    return c
if __name__=="__main__":
    cases=[case("calibrated-mixture",grid,[p,q],("2","5")),
           case("irregular-observed",irregular,[p,q],observed=[.08,.25,1.2,1.9,2.2,.4,.12]),
           case("identical-lines",grid,[q,q],("2","5")),
           case("nonphysical-negative",grid,[bare,far],("-0.15","5")),
           case("silent-detector",grid,[p,q],observed=[0]*7),
           case("unresolved-grid",[0,1,3,4,5],[p,q],observed=[1,0,0,0,0])]
    print(json.dumps({"schema":1,"cases":cases},indent=2))
