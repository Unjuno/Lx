"""Read-only, bounded two-dimensional triangle solving using trianglesolver 1.2."""
import json
import math
from trianglesolver import solve


def _unique(pairs):
    values={}
    for key,value in pairs:
        if key in values: raise ValueError("duplicate triangle key")
        values[key]=value
    return values


def _invalid(_):
    raise ValueError("invalid real input")


def solve_input(raw):
    if type(raw) is not bytes or not 0<len(raw)<=4096:
        raise ValueError("triangle input byte limit")
    x=json.loads(raw.decode("utf-8"),object_pairs_hook=_unique,parse_constant=_invalid)
    if type(x) is not dict or set(x)!={"triangles"} or type(x["triangles"]) is not list or not 1<=len(x["triangles"])<=8:
        raise ValueError("expected one to eight triangles")
    answer=[]
    for row in x["triangles"]:
        if type(row) is not dict or type(row.get("mode")) is not str:
            raise ValueError("expected an SSS or SAS entry")
        mode=row["mode"]
        want={"mode","sides"} if mode=="sss" else {"mode","sides","included_degrees"}
        size=3 if mode=="sss" else 2
        if mode not in ("sss","sas") or set(row)!=want or type(row["sides"]) is not list or len(row["sides"])!=size:
            raise ValueError("only all three sides or two sides and included angle are supported")
        lengths=row["sides"]
        if any(type(i) not in (int,float) or not 1e-6<=i<=1e6 or not math.isfinite(i) for i in lengths):
            raise ValueError("expected positive finite sides in the supported numeric domain")
        a,b=lengths[:2]
        if mode=="sss":
            c=lengths[2]
            short,mid,long=sorted(lengths)
            if not short+mid>long:
                raise ValueError("degenerate side lengths")
            kw={"a":a,"b":b,"c":c}
        else:
            k=row["included_degrees"]
            if type(k) not in (int,float) or not 0<k<180 or not math.isfinite(k):
                raise ValueError("invalid included angle")
            kw={"a":a,"b":b,"C":math.radians(k)}
        try:
            p,q,r,A,B,C=solve(**kw)
        except (AssertionError,ValueError,ZeroDivisionError) as error:
            raise ValueError("triangle is not numerically resolvable") from error
        area=0.5*p*q*math.sin(C)
        if not all(math.isfinite(v) and v>0 for v in (p,q,r,A,B,C,area)):
            raise ValueError("degenerate output")
        answer.append({"mode":mode,"sides":[p,q,r],"angles_deg":[math.degrees(z) for z in (A,B,C)],"area":area})
    return answer
