from pathlib import Path
import scipy,json
scipy.__path__.insert(0,str(Path("mhost/scipy").resolve()))
from infer_lsmr import infer
from oracle_lsmr import certify
base=dict(obs=[1,0,3,0,6],w=[2,0,1,0,3],gradient=[1,1,.5,2],edge_weight=[1,2,1,1],damp=0,maxiter=32)
cases={"anchored-noisy":base,"damped":dict(base,damp=.5),"gradient-only-damped":dict(base,w=[0]*5,damp=.5),
       "unanchored":dict(base,w=[0]*5),"iteration-cap":dict(base,maxiter=1),
       "zero":dict(base,obs=[0]*5,gradient=[0]*4)}
out={}
for k,c in cases.items():
    r=infer(c);out[k]=dict(output=r,certificate=certify(c,r))
rejected=0
for c in [dict(base,damp=-1),dict(base,edge_weight=[1,0,1,1]),dict(base,obs=[1,2]),dict(base,maxiter=65)]:
    try:infer(c)
    except ValueError:rejected+=1
assert rejected==4
print(json.dumps(dict(host=scipy.__version__,guest_instances=0,cases=out,refusals=rejected)))
