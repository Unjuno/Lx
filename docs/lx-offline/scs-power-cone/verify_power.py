"""Rational interval oracle for SCS's nonpolyhedral power cone."""
from fractions import Fraction as Q
from decimal import Decimal
import json
EPS=Q(1,10**6)
SCHEMA="lx.scs.power.capacity.v1"
def need(ok,msg):
    if not ok:raise ValueError(msg)
def uniq(items):
    d={}
    for k,v in items:
        need(k not in d,"duplicate key");d[k]=v
    return d
def bad_const(tok):
    raise ValueError("invalid constant "+tok)
def exact(x):
    need(type(x) in (int,Decimal),"not a number")
    need(abs(x)<=64 and (type(x) is int or x.is_finite() and abs(x.adjusted())<=60 and len(x.as_tuple().digits)<=40),"number range")
    return Q(x)
def power_gap(a,b,t):
    need(a>=0 and b>=0,"power cone requires nonnegative first components")
    left=a*b**3;right=t**4
    return max(Q(0),right-left)/max(Q(1),left,right)
def certify(raw):
    need(type(raw) is bytes and 0<len(raw)<=2000 and raw.endswith(b"\n") and raw.count(b"\n")==1,"bounded solver line")
    o=json.loads(raw.decode(),parse_float=Decimal,parse_constant=bad_const,object_pairs_hook=uniq)
    need(type(o) is dict and set(o)=={"schema","solver","status","iter","x","s","y","pobj","dobj"},"output schema")
    need(o["schema"]==SCHEMA and o["solver"]=="3.2.7" and type(o["status"]) is int and o["status"]==1 and type(o["iter"]) is int and 0<o["iter"]<=2000,"not solved by pinned SCS")
    for k,n in (("x",3),("s",5),("y",5)):need(type(o[k]) is list and len(o[k])==n,"result shape")
    x,s,y=(list(map(exact,o[k])) for k in ("x","s","y"))
    t,a,b=x; px,py,pz=s[2:];u,v,w=y[2:]
    primal=-t; dual=-(y[0]+16*y[1])
    residual={
      "primal_eq":max(abs(vv) for vv in (a+s[0]-1,b+s[1]-16,-a+px,-b+py,-t+pz)),
      "primal_zero":max(map(abs,s[:2])),
      "primal_power_relative":power_gap(px,py,pz),
      "dual_power_relative":power_gap(4*u,Q(4,3)*v,w),
      "stationarity":max(abs(vv) for vv in (-1-w,y[0]-u,y[1]-v)),
      "complementarity":abs(sum(aa*bb for aa,bb in zip(s,y,strict=True))),
      "objective_report":max(abs(primal-exact(o["pobj"])),abs(dual-exact(o["dobj"]))),
      "gap":abs(primal-dual),"reference":max(abs(primal+8),abs(dual+8))}
    need(max(residual.values())<=EPS,"power cone or duality witness failed")
    return {"verified":True,"exact_primal":"-8","exact_dual":"-8","weighted_capacity":"8","metrics":{k:str(v) for k,v in residual.items()}}
