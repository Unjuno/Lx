"""Rational interval oracle for SCS's nonpolyhedral exponential cone."""
from fractions import Fraction as Q
from decimal import Decimal
import json
EPS=Q(1,10**6)
SCHEMA="lx.scs.exp.epigraph.v1"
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
def exp_interval(r):
    # For |r| <= 2, from term 41 onwards the absolute ratio is <= 1/21.
    # At n=40, twice the next absolute term bounds the positive remainder.
    need(abs(r)<=2,"exponential argument outside certificate domain")
    if r<0:
        a,b=exp_interval(-r)
        return 1/b,1/a
    term=s=Q(1)
    for n in range(1,41):
        term*=r/n;s+=term
    return s,s+2*term*r/41
def certify(raw):
    need(type(raw) is bytes and 0<len(raw)<=2000 and raw.endswith(b"\n") and raw.count(b"\n")==1,"bounded solver line")
    o=json.loads(raw.decode(),parse_float=Decimal,parse_constant=bad_const,object_pairs_hook=uniq)
    need(type(o) is dict and set(o)=={"schema","solver","status","iter","x","s","y","pobj","dobj"},"output schema")
    need(o["schema"]==SCHEMA and o["solver"]=="3.2.7" and type(o["status"]) is int and o["status"]==1 and type(o["iter"]) is int and 0<o["iter"]<=2000,"not solved by pinned SCS")
    for k,n in (("x",3),("s",5),("y",5)):need(type(o[k]) is list and len(o[k])==n,"result shape")
    x,s,y=(list(map(exact,o[k])) for k in ("x","s","y"))
    t,a,b=x; px,py,pz=s[2:];u,v,w=y[2:]
    need(py>0 and u<0,"exponential cone branch")
    # SCS slack rows after two zeros are ordered (a,b,t).
    _, exp_p=exp_interval(px/py)
    _, exp_d=exp_interval(v/u-1)
    elo,ehi=exp_interval(Q(1))
    primal=t; dual=-(y[0]+y[1])
    residual={
      "primal_eq":max(abs(v) for v in (a+s[0]-1,b+s[1]-1,-a+px,-b+py,-t+pz)),
      "primal_zero":max(map(abs,s[:2])),
      "primal_exp":max(Q(0),py*exp_p-pz),
      "dual_exp":max(Q(0),-u*exp_d-w),
      "stationarity":max(abs(v) for v in (1-w,y[0]-u,y[1]-v)),
      "complementarity":abs(sum(a*b for a,b in zip(s,y,strict=True))),
      "objective_report":max(abs(primal-exact(o["pobj"])),abs(dual-exact(o["dobj"]))),
      "gap":abs(primal-dual),
      "reference_primal":max(abs(primal-elo),abs(primal-ehi)),
      "reference_dual":max(abs(dual-elo),abs(dual-ehi))}
    need(max(residual.values())<=EPS,"exponential cone/duality certificate failed")
    return {"verified":True,"exact_optimum":"exp(1)","interval_width":str(ehi-elo),"metrics":{k:str(v) for k,v in residual.items()}}
