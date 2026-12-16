"""Rational interval oracle for SCS's nonpolyhedral exponential cone."""
from fractions import Fraction as Q
from decimal import Decimal
import json
EPS=Q(1,10**6)
SCHEMA="lx.scs.mixed.risk-cost.v1"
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
# Independent row-major model, not the guest's sparse CSC arrays.
A=((0,0,1,1),(0,0,1,0),(0,-1,0,0),(0,0,-3,0),
   (0,0,0,-4),(0,0,-1,0),(0,0,0,0),(-1,0,0,0))
B=(2,1,0,0,0,-1,1,0)
C=(1,1,0,0)
def dot(a,b):
    return sum(x*y for x,y in zip(a,b,strict=True))
def soc_error(s):
    t,a,b=s
    return max(Q(0),-t,a*a+b*b-t*t)
def metrics(x,s,y,p_report,d_report):
    a,b,t=s[5:];u,v,w=y[5:]
    need(b>0 and u<0,"exponential domain branch")
    _,primal_exp_hi=exp_interval(a/b)
    _,dual_exp_hi=exp_interval(v/u-1)
    primal=dot(C,x);dual=-dot(B,y)
    return {"primal_eq":max(abs(dot(r,x)+si-bi) for r,si,bi in zip(A,s,B,strict=True)),
      "stationarity":max(abs(ci+dot(col,y)) for ci,col in zip(C,zip(*A),strict=True)),
      "primal_zero":abs(s[0]),"primal_linear":max(Q(0),-s[1]),"dual_linear":max(Q(0),-y[1]),
      "primal_soc":soc_error(s[2:5]),"dual_soc":soc_error(y[2:5]),
      "primal_exp":max(Q(0),b*primal_exp_hi-t),"dual_exp":max(Q(0),-u*dual_exp_hi-w),
      "complementarity":abs(dot(s,y)),"gap":abs(primal-dual),
      "reported_values":max(abs(primal-p_report),abs(dual-d_report)),
      "exact_optimum":max(abs(primal-6),abs(dual-6))}
def certify(raw):
    need(type(raw) is bytes and 0<len(raw)<=2000 and raw.endswith(b"\n") and raw.count(b"\n")==1,"bounded solver line")
    r=json.loads(raw.decode(),parse_float=Decimal,parse_constant=bad_const,object_pairs_hook=uniq)
    need(type(r) is dict and set(r)=={"schema","solver","status","iter","x","s","y","pobj","dobj"},"output schema")
    need(r["schema"]==SCHEMA and r["solver"]=="3.2.7" and type(r["status"]) is int and r["status"]==1 and type(r["iter"]) is int and 0<r["iter"]<=2000,"not solved")
    for k,n in (("x",4),("s",8),("y",8)):need(type(r[k]) is list and len(r[k])==n,"vector shape")
    v=metrics(*(list(map(exact,r[k])) for k in ("x","s","y")),exact(r["pobj"]),exact(r["dobj"]))
    need(max(v.values())<=EPS,"mixed primal/dual certificate failed")
    return {"verified":True,"exact_optimum":"6","metrics":{k:str(z) for k,z in v.items()}}
