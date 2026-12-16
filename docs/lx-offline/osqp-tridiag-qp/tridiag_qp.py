"""Bounded user convex QP data and independent rational KKT certificate."""
import json, struct
from decimal import Decimal
from fractions import Fraction as Q

KEYS = {"schema","p_diag","p_offdiag","q","lower","upper","budget"}
SCHEMA = "lx.osqp.tridiag-budget.v1"
NMAX, LIMIT, EPS = 8, 256, Q(1,10**6)
def require(ok, msg):
    if not ok:
        raise ValueError(msg)
def pairs(items):
    ret={}
    for k,v in items:
        require(k not in ret,"duplicate key")
        ret[k]=v
    return ret
def no_constant(token):
    raise ValueError("invalid constant "+token)
def parse(raw):
    require(type(raw) is bytes and 0<len(raw)<=4096,"input must be bounded UTF-8 JSON")
    d=json.loads(raw.decode("utf-8"),object_pairs_hook=pairs,parse_constant=no_constant)
    require(type(d) is dict and set(d)==KEYS and d["schema"]==SCHEMA,"unsupported QP shape or schema")
    arrays=[d[k] for k in ("p_diag","p_offdiag","q","lower","upper")]
    require(all(type(a) is list for a in arrays),"vectors required")
    p,e,q,l,u=arrays
    n=len(p); b=d["budget"]
    require(1<=n<=NMAX and len(e)==n-1 and all(len(a)==n for a in (q,l,u)),"unsupported vector dimensions")
    require(all(type(v) is int and abs(v)<=LIMIT for v in [b,*p,*e,*q,*l,*u]),"bounded integers only")
    require(all(di>sum(abs(v) for v in e[max(0,i-1):i+1]) for i,di in enumerate(p)),"Hessian is not strictly diagonally dominant SPD")
    require(all(a<c for a,c in zip(l,u)),"strict box bounds required")
    require(sum(l)<b<sum(u),"only budgets strictly inside box capacity")
    return (p,e,q,l,u,b)
def frame(raw):
    p,e,q,l,u,b=parse(raw)
    return struct.pack("<8sIi"+"i"*(len(p)*5-1),b"LXOSQPT1",len(p),b,*p,*e,*q,*l,*u)
def exact(v):
    require(type(v) in (int,Decimal),"finite decimal required")
    if type(v) is Decimal:
        require(v.is_finite() and abs(v.adjusted())<=60 and len(v.as_tuple().digits)<=40,"decimal out of bounds")
    else:
        require(abs(v)<=10**60,"integer out of bounds")
    return Q(v)
def inverse_form(d,e,v):
    pivot=Q(d[0]); z=v[0]; total=z*z/pivot
    for di,ei,vi in zip(d[1:],e,v[1:],strict=True):
        k=Q(ei)/pivot
        z=vi-k*z
        pivot=di-k*k*pivot
        require(pivot>0,"nonpositive exact LDL pivot")
        total+=z*z/pivot
    return total
def certify(raw, stdout):
    p,e,q,l,u,b=parse(raw)
    require(type(stdout) is bytes and 0<len(stdout)<=2000 and stdout.endswith(b"\n") and stdout.count(b"\n")==1,"bounded JSONL required")
    out=json.loads(stdout.decode(),parse_float=Decimal,parse_constant=no_constant,object_pairs_hook=pairs)
    require(type(out) is dict and set(out)=={"schema","osqp","status","iter","x","dual","value"},"unknown solver output")
    require(out["schema"]==SCHEMA and out["osqp"]=="1.0.0" and type(out["status"]) is int and out["status"]==1 and type(out["iter"]) is int and 0<out["iter"]<=1000,"not solved")
    require(type(out["x"]) is list and len(out["x"])==len(p) and type(out["dual"]) is list and len(out["dual"])==len(p)+1,"result dimension mismatch")
    x=list(map(exact,out["x"])); yy=list(map(exact,out["dual"])); lam=yy[0]; y=yy[1:]; value=exact(out["value"])
    objective=sum(Q(pi,2)*xi*xi+qi*xi for pi,xi,qi in zip(p,x,q))
    objective+=sum(ei*xi*xj for ei,xi,xj in zip(e,x,x[1:]))
    gradient=[pi*xi+qi for pi,xi,qi in zip(p,x,q)]
    for i,ei in enumerate(e):
        gradient[i]+=ei*x[i+1]
        gradient[i+1]+=ei*x[i]
    support=sum(yi*(ui if yi>=0 else li) for yi,li,ui in zip(y,l,u))
    dual_bound=-lam*b-support-inverse_form(p,e,[qi+lam+yi for qi,yi in zip(q,y)])/2
    metrics={
      "feasibility":max([abs(sum(x)-b),Q(0)]+[max(li-xi,xi-ui) for li,xi,ui in zip(l,x,u)]),
      "stationarity":max(abs(gi+lam+yi) for gi,yi in zip(gradient,y)),
      "complementarity":max(abs(yi*(xi-(ui if yi>=0 else li))) for xi,yi,li,ui in zip(x,y,l,u)),
      "objective_report":abs(value-objective),
      "weak_duality_gap":abs(objective-dual_bound),
    }
    require(max(metrics.values())<=EPS,"independent KKT or dual bound failed")
    return {"status":"verified","objective":str(objective),"dual_bound":str(dual_bound),
            "metrics":{k:str(v) for k,v in metrics.items()}}
