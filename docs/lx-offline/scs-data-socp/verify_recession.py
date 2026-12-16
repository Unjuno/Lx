"""Independent recession certificate; primal unbounded requires an exact feasible anchor."""
import json
from decimal import Decimal
from fractions import Fraction as Q
from data_soc import SCHEMA,EPS,cone,exact,no_constant,pairs,parse,require
from verify_farkas import verify as previous_verify

def row_value(r,x):
    return sum(v*x[k] for k,v in zip(r["columns"],r["values"],strict=True))

def recession(raw,ray_x,ray_s,anchor_x,anchor_s):
    n,z,l,q,rows,c=parse(raw)
    require(len(ray_x)==len(anchor_x)==n and len(ray_s)==len(anchor_s)==len(rows),"ray or anchor dimension")
    require(all(row_value(r,anchor_x)+s==r["b"] for r,s in zip(rows,anchor_s,strict=True)),
            "anchor violates row equations")
    require(all(s==0 for s in anchor_s[:z]) and all(s>=0 for s in anchor_s[z:z+l]) and cone(anchor_s[-q:])==0,
            "anchor fails exact cone")
    descend=sum(a*b for a,b in zip(c,ray_x,strict=True))
    errors={"ray_stationarity":max(abs(row_value(r,ray_x)+s) for r,s in zip(rows,ray_s,strict=True)),
            "ray_zero":max([Q(0)]+list(map(abs,ray_s[:z]))),
            "ray_orthant":max([Q(0)]+[-v for v in ray_s[z:z+l]]),
            "ray_soc_squared":cone(ray_s[-q:]),"normalized_descent":abs(descend+1)}
    require(descend<0 and max(errors.values())<=EPS,"recession certificate failed")
    return {"result":"primal_unbounded","verified":True,
            "anchor_exact":True,"objective_direction":str(descend),"metrics":{k:str(v) for k,v in errors.items()}}

def verify(raw,stdout,anchor_x,anchor_s):
    require(type(stdout) is bytes and 0<len(stdout)<=2000 and stdout.endswith(b"\n") and stdout.count(b"\n")==1,
            "bounded solver line")
    obj=json.loads(stdout.decode(),parse_float=Decimal,parse_constant=no_constant,object_pairs_hook=pairs)
    require(type(obj) is dict and obj.get("schema")==SCHEMA and obj.get("solver")=="3.2.7" and type(obj.get("status")) is int,
            "bad result identity")
    if obj["status"] in (1,-2):
        return previous_verify(raw,stdout)
    require(obj["status"]==-1 and set(obj)=={"schema","solver","status","result","ray_x","ray_s"} and
            obj["result"]=="primal_unbounded" and type(obj["ray_x"]) is list and type(obj["ray_s"]) is list,
            "unsupported status or invalid recession envelope")
    return recession(raw,list(map(exact,obj["ray_x"])),list(map(exact,obj["ray_s"])),
                     list(map(exact,anchor_x)),list(map(exact,anchor_s)))
