"""Independent conic Farkas witness; no solver or capability imports."""
from fractions import Fraction as Q
from decimal import Decimal
import json
from data_soc import SCHEMA,EPS,certify,cone,exact,no_constant,pairs,parse,require

def metrics(raw, y):
    n,z,l,q,rows,_=parse(raw)
    require(len(y)==len(rows),"Farkas dimension")
    ay=[Q(0)]*n
    bt=Q(0)
    for r,yi in zip(rows,y,strict=True):
        bt+=r["b"]*yi
        for k,v in zip(r["columns"],r["values"],strict=True):
            ay[k]+=v*yi
    return {"stationarity":max(map(abs,ay)),
            "dual_orthant":max([Q(0)]+[-v for v in y[z:z+l]]),
            "dual_soc_squared":cone(y[-q:]),
            "separation_normalization":abs(bt+1)},bt

def verify(raw, stdout):
    require(type(stdout) is bytes and 0<len(stdout)<=2000 and stdout.endswith(b"\n") and stdout.count(b"\n")==1,
            "bounded solver line")
    obj=json.loads(stdout.decode(),parse_float=Decimal,parse_constant=no_constant,object_pairs_hook=pairs)
    require(type(obj) is dict and obj.get("schema")==SCHEMA and obj.get("solver")=="3.2.7" and type(obj.get("status")) is int,
            "unexpected solver identity/status")
    if obj["status"]==1:
        return {"result":"optimal","certificate":certify(raw,stdout)}
    require(obj["status"]==-2 and set(obj)=={"schema","solver","status","result","certificate_y"}
            and obj["result"]=="primal_infeasible","unsupported status or invalid certificate envelope")
    require(type(obj["certificate_y"]) is list,"witness shape")
    y=list(map(exact,obj["certificate_y"]))
    errors,bt=metrics(raw,y)
    require(bt<0 and max(errors.values())<=EPS,"not an independent Farkas certificate")
    # The exact rational recomputation still applies the documented numerical
    # tolerance. Do not misrepresent a rounded witness as literally exact.
    return {"result":"primal_infeasible","verified":True,"b_dot_y":str(bt),
            "metrics":{k:str(v) for k,v in errors.items()}}
