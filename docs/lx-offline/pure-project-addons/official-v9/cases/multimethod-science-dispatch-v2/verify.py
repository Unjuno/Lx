import json
from fractions import Fraction
import sys
raw=sys.stdin.buffer.read(4001)
assert 0<len(raw)<4000 and raw.endswith(b'\n') and raw.count(b'\n')==1
p=json.loads(raw)
assert set(p)=={"schema","version","registered","resolved_table_entries","results","unregistered_rejected"}
assert p["schema"]=="lx.scientific-dispatch/v1" and p["version"]=="1.12"
assert p["registered"]==4 and p["resolved_table_entries"]==5 and p["unregistered_rejected"] is True
q=Fraction(5,2)
expected=[("scalar-scalar",[-3*4]),("scalar-vector",[q*4,q*(-2)]),
          ("vector-scalar",[4*(-2),(-2)*(-2)]),("vector-vector",[2*(-4)+5*3])]
assert len(p["results"])==len(expected)
n=0
for result,(route,values) in zip(p["results"],expected):
    assert set(result)=={"route","values"} and result["route"]==route and len(result["values"])==len(values)
    for x,y in zip(result["values"],values):
        assert type(x) in (int,float) and Fraction(x)==y
        n+=1
print(json.dumps({"dispatch_routes":len(expected),"exact_numeric_values":n,
                  "includes_inherited_type_dispatch":True,"unregistered_rejected":True},sort_keys=True))
