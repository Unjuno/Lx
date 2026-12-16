"""Independent exact rational certificate for one second-order-cone fixture."""
from decimal import Decimal
from fractions import Fraction as Q
from pathlib import Path
import json,sys
EPS=Q(1,10**6)
EXACT_X=[Q(5),Q(3),Q(4)]
EXACT_S=[Q(0),Q(0),*EXACT_X]
EXACT_Y=[Q(-3,5),Q(-4,5),Q(1),Q(-3,5),Q(-4,5)]
def need(ok, msg):
    if not ok:raise ValueError(msg)
def uniq(items):
    out={}
    for k,v in items:
        need(k not in out,"duplicate key");out[k]=v
    return out
def num(x):
    need(type(x) in (int,Decimal),"numerical value")
    need(abs(x)<=100 and (type(x) is int or (x.is_finite() and abs(x.adjusted())<=60 and len(x.as_tuple().digits)<=40)),"bad numerical value")
    return Q(x)
def limit_const(x):
    raise ValueError("unsupported number "+x)
def cone(r):
    a,b,c=r
    return max(Q(0),-a,b*b+c*c-a*a)
def metrics(x,s,y,reported_p,reported_d):
    t,a,b=x
    cone_p=cone(s[2:]);cone_d=cone(y[2:])
    ap=[a,b,-t,-a,-b]
    bound=-(3*y[0]+4*y[1])
    return dict(primal_eq=max(abs(aa+ss-bb) for aa,ss,bb in zip(ap,s,[3,4,0,0,0],strict=True)),
                primal_zero=max(abs(v) for v in s[:2]),primal_cone_squared=cone_p,dual_cone_squared=cone_d,
                stationarity=max(abs(v) for v in [1-y[2],y[0]-y[3],y[1]-y[4]]),
                complementarity=abs(sum(a*b for a,b in zip(s,y,strict=True))),
                objective=abs(t-reported_p),dual_bound=abs(bound-reported_d),gap=abs(t-bound),
                exact_reference=max(abs(t-5),abs(bound-5)))
def certify(raw):
    need(type(raw) is bytes and 0<len(raw)<=2000 and raw.count(b"\n")==1 and raw.endswith(b"\n"),"one bounded JSON line required")
    r=json.loads(raw,parse_float=Decimal,parse_constant=limit_const,object_pairs_hook=uniq)
    need(type(r) is dict and set(r)=={"schema","solver","status","iter","x","s","y","pobj","dobj"},"schema envelope")
    need(r["schema"]=="lx.scs.soc.radius.v1" and r["solver"]=="3.2.7" and type(r["status"]) is int and r["status"]==1 and type(r["iter"]) is int and 0<r["iter"]<=2000,"not solved by pinned SCS")
    for key,n in [("x",3),("s",5),("y",5)]:need(type(r[key]) is list and len(r[key])==n,"result shape")
    exact=metrics(EXACT_X,EXACT_S,EXACT_Y,Q(5),Q(5))
    need(max(exact.values())==0,"exact reference invalid")
    m=metrics(*(list(map(num,r[k])) for k in ("x","s","y")),num(r["pobj"]),num(r["dobj"]))
    need(max(m.values())<=EPS,"rational certificate failed")
    return {"exact_primal":"5","exact_dual":"5","metrics":{k:str(v) for k,v in m.items()},"verified":True}
if __name__=="__main__":
    with Path(sys.argv[1]).open("rb") as f:print(json.dumps(certify(f.read(2001)),sort_keys=True))
