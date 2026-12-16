import json,scipy,math
from invert_heat import invert
from oracle_heat import certify
a=2**-24
def flux(t,t0,h,a):
    return h*(t-t0)+a*(t**4-t0**4)
def case(t0,h,a,q,lo=150,hi=1000):
    return dict(reference_k=t0,h=h,alpha=a,flux=q,lo_k=lo,hi_k=hi)
cases={"mixed-heating":case(300,12,a,flux(450,300,12,a)),
       "mixed-cooling":case(300,5,a,flux(265,300,5,a)),
       "tiny-flux":case(300,0,a,2**-30),
       "radiation-only":case(500,0,a,flux(850,500,0,a)),
       "pure-convection-endpoint":case(300,8,0,-1200),
       "outside-bracket":case(300,8,0,6000),
       "unidentifiable":case(300,0,0,0)}
record={}
for k,c in cases.items():
    o=invert(c)
    record[k]=dict(output=o,certificate=certify(c,o))
rejected=0
for c in [case(300,-1,a,0),case(300,2,-a,0),case(300,0,a,float("nan")),case(300,1,a,0,hi=299)]:
    try:invert(c)
    except ValueError:rejected+=1
assert rejected==4
print(json.dumps(dict(host=scipy.__version__,guest_instances=0,cases=record,refusals=rejected)))
