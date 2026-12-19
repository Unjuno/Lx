"""Independent checks of the archived Optuna result, with no Optuna import."""
from decimal import Decimal
import json
import sys
def pairs(items):
    d={}
    for k,v in items:
        if k in d: raise ValueError("duplicate key")
        d[k]=v
    return d
def illegal(value):
    raise ValueError("non-finite payload")
def verify(raw):
    if not 0 < len(raw) <= 1024: raise ValueError("stdout length")
    q=json.loads(raw,parse_float=Decimal,parse_constant=illegal,object_pairs_hook=pairs)
    if type(q) is not dict or set(q)!={"case","version","best_params","best_value","trials"}:
        raise ValueError("payload shape")
    if q["case"]!="optuna" or q["version"]!="4.3.0": raise ValueError("distribution identity")
    traces=q["trials"]
    if type(traces) is not list or len(traces)!=4: raise ValueError("trial count")
    expected={i:(i-2)**2 for i in range(4)}
    seen=[]
    for row in traces:
        if type(row) is not dict or set(row)!={"state","x","v"} or row["state"]!="COMPLETE":
            raise ValueError("trial result shape or state")
        x,v=row["x"],row["v"]
        if type(x) is not int or x not in expected or type(v) not in (int,Decimal) or v!=expected[x]:
            raise ValueError("trial objective mismatch")
        seen.append(x)
    if seen!=[0,1,3,2] or set(seen)!=set(expected): raise ValueError("trial order/coverage")
    winner=min(expected,key=expected.__getitem__)
    best=q["best_params"]
    if type(best) is not dict or set(best)!={"x"} or type(best["x"]) is not int or best["x"]!=winner:
        raise ValueError("wrong argmin")
    if type(q["best_value"]) not in (int,Decimal) or q["best_value"]!=expected[winner]:
        raise ValueError("wrong minimum")
    return {"optuna":q["version"],"trial_order":seen,"expected_losses":[expected[x] for x in seen],
            "argmin":winner,"minimum":expected[winner]}
if __name__=="__main__":
    print(json.dumps(verify(sys.stdin.buffer.read(1025)),sort_keys=True))
