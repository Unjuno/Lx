"""Independent exact half-line and linear objective checks, not HiGHS."""
from decimal import Decimal
from fractions import Fraction as F
import json
import sys

def verify(raw):
    def need(c,why):
        if not c:raise ValueError(why)
    def npairs(items):
        q={}
        for k,v in items:
            need(k not in q,"duplicate key")
            q[k]=v
        return q
    def bad(_):raise ValueError("nonfinite constant")
    need(type(raw) is bytes and 0<len(raw)<=2000,"wrong size")
    q=json.loads(raw,parse_float=Decimal,object_pairs_hook=npairs,parse_constant=bad)
    def f(x):
        need(type(x) in (int,Decimal) and abs(x)<=100,"not valid numeric")
        return F(x)
    def eq(x,expected):
        need(abs(f(x)-F(expected))<F(1,10**9),"incorrect optimum")
    need(q["schema"]==1 and q["case"]=="highs-old-and-counter" and type(q["schema"]) is int,"wrong case")
    v="1.10.0" if q["interface"]=="independent-highspy-package" else "1.12.0"
    need((q["platform"],q["interface"]) in (
        ("linux","independent-highspy-package"),("wasi","SciPy-vendored-native-core")),"wrong implementation boundary")
    for key,expected_cost in (("original_first",1),("negative_cost_counter",-1)):
        row=q[key]
        b=tuple(map(f,row["bounds"])); lowers=f(row["row_lower"]); coeff=f(row["row_coefficient"])
        cost=f(row["cost"])
        need(b==(0,10) and lowers==2 and coeff==1 and row["row_upper"]=="+inf" and cost==expected_cost and row["version"]==v,
             "different model read back")
        lo=max(b[0],lowers/coeff); hi=b[1]
        want=lo if cost>0 else hi
        eq(row["x"],want);eq(row["objective"],cost*want)
    p=q["original_scipy"]
    need(type(p["status"]) is int and p["status"]==0 and p["success"] is True and len(p["x"])==2,
         "original SciPy LP did not solve")
    # x+y >= 3, x,y >= 0 => x+2y >= 3, equality iff x=3, y=0.
    eq(p["x"][0],3);eq(p["x"][1],0);eq(p["objective"],3)
    return {"old_x":2,"old_cost":2,"counter_x":10,"counter_cost":-10,
            "second_x":[3,0],"second_cost":3,"highs_version":v,"interface":q["interface"]}

if __name__=="__main__":
    print(json.dumps(verify(sys.stdin.buffer.read(2001)),sort_keys=True))
