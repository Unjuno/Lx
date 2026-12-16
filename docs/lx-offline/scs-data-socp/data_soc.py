"""Canonical bounded input and independent signed SOCP certificate."""
import json,struct
from decimal import Decimal
from fractions import Fraction as Q
SCHEMA="lx.scs.user-soc.v1"
LIMIT=64
EPS=Q(1,10**6)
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
    require(type(raw) is bytes and 0<len(raw)<=4096,"bounded UTF-8 JSON required")
    d=json.loads(raw.decode(),object_pairs_hook=pairs,parse_constant=no_constant)
    require(type(d) is dict and set(d)=={"schema","n","z","l","q","rows","objective"} and d["schema"]==SCHEMA,"unsupported schema")
    n,z,l,q=(d[k] for k in ("n","z","l","q"))
    require(all(type(v) is int for v in (n,z,l,q)) and 1<=n<=6 and min(z,l)>=0 and z+l<=8 and 3<=q<=5,"unsupported dimensions")
    m=z+l+q; rows,c=d["rows"],d["objective"]
    require(type(rows) is list and len(rows)==m and type(c) is list and len(c)==n,"row or objective shape")
    require(all(type(v) is int and abs(v)<=LIMIT for v in c),"bounded objective")
    nz=0
    for r in rows:
        require(type(r) is dict and set(r)=={"b","columns","values"},"row schema")
        b,ix,v=r["b"],r["columns"],r["values"]
        require(type(b) is int and abs(b)<=LIMIT,"row bound")
        require(type(ix) is list and type(v) is list and 1<=len(ix)==len(v)<=n,"row nonempty")
        require(all(type(j) is int and 0<=j<n for j in ix) and all(a<b for a,b in zip(ix,ix[1:])),"ordered unique column indices")
        require(all(type(w) is int and 0<abs(w)<=LIMIT for w in v),"bounded nonzero entries")
        nz+=len(ix)
    require(nz<=36,"nnz cap")
    return n,z,l,q,rows,c
def frame(raw):
    n,z,l,q,rows,c=parse(raw)
    br=[];ptr=[0];col=[];vals=[]
    for r in rows:
        br.append(r["b"]);col.extend(r["columns"]);vals.extend(r["values"]);ptr.append(len(col))
    words=[*br,*c,*ptr,*col,*vals]
    return struct.pack("<8sIIIII"+"i"*len(words),b"LXSCSU01",n,z,l,q,len(col),*words)
def exact(v):
    require(type(v) in (int,Decimal),"finite decimal required")
    if type(v) is Decimal:
        require(v.is_finite() and abs(v.adjusted())<=60 and len(v.as_tuple().digits)<=40,"decimal out of bounds")
    else:
        require(abs(v)<=10**60,"integer out of bounds")
    return Q(v)
def cone(v):
    t,*tail=v
    return max(Q(0),-t,sum(a*a for a in tail)-t*t)
def certify(raw,stdout):
    n,z,l,q,rows,c=parse(raw);m=len(rows)
    require(type(stdout) is bytes and 0<len(stdout)<=2000 and stdout.endswith(b"\n") and stdout.count(b"\n")==1,"bounded JSONL")
    out=json.loads(stdout.decode(),parse_float=Decimal,parse_constant=no_constant,object_pairs_hook=pairs)
    require(type(out) is dict and set(out)=={"schema","solver","status","iter","x","s","y","pobj","dobj"},"unknown solver output")
    require(out["schema"]==SCHEMA and out["solver"]=="3.2.7" and type(out["status"]) is int and out["status"]==1 and type(out["iter"]) is int and 0<out["iter"]<=2000,"not solved by pinned solver")
    for k,lng in (("x",n),("s",m),("y",m)):require(type(out[k]) is list and len(out[k])==lng,"result shape")
    x,s,y=(list(map(exact,out[k])) for k in ("x","s","y"))
    at=list(c); residual=[]
    for r,si,yi in zip(rows,s,y,strict=True):
        pairs_here=list(zip(r["columns"],r["values"],strict=True))
        residual.append(abs(sum(v*x[k] for k,v in pairs_here)+si-r["b"]))
        for k,v in pairs_here:at[k]+=v*yi
    pobj=sum(v*a for v,a in zip(c,x,strict=True))
    dobj=-sum(r["b"]*yi for r,yi in zip(rows,y,strict=True))
    metrics={"primal_eq":max(residual),"dual_eq":max(map(abs,at)),"primal_zero":max([Q(0)]+list(map(abs,s[:z]))),
      "primal_orthant":max([Q(0)]+[-v for v in s[z:z+l]]),"dual_orthant":max([Q(0)]+[-v for v in y[z:z+l]]),
      "primal_soc_squared":cone(s[-q:]),"dual_soc_squared":cone(y[-q:]),
      "complementarity":abs(sum(a*b for a,b in zip(s,y,strict=True))),"gap":abs(pobj-dobj),
      "primal_report":abs(pobj-exact(out["pobj"])),"dual_report":abs(dobj-exact(out["dobj"]))}
    require(max(metrics.values())<=EPS,"independent cone/KKT certificate failed")
    return {"verified":True,"primal":str(pobj),"dual":str(dobj),"metrics":{k:str(v) for k,v in metrics.items()}}
