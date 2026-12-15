#!/usr/bin/env python3
"""Exact rational certificates and captured SciPy status/shape checks, no SciPy."""
import ast
from fractions import Fraction as F
from pathlib import Path
import hashlib
import json
import math
import re
import sys

TOL=1e-9

def fixtures(source):
    m=ast.parse(source)
    a,=[s for s in m.body if isinstance(s,ast.Assign) and
          any(getattr(x,"id",None)=="CASES" for x in s.targets)]
    return ast.literal_eval(a.value)

def dot(a,b): return sum((x*y for x,y in zip(a,b,strict=True)),F(0))

def verify_math(src):
    x=F(1),F(3); lam=F(1,2),F(1,2)
    (n,c,a,b),(n2,c2,a2,b2),(n3,c3,a3,b3)=fixtures(src)
    assert [n,n2,n3]==["optimal","infeasible","unbounded"]
    # lambda A = -c; theta = lambda b, so -c^T x ≤ theta.
    assert all(l>=0 for l in lam)
    assert tuple(dot(lam,col) for col in zip(*a,strict=True))==tuple(-q for q in c)
    assert tuple(dot(row,x) for row in a)==b and all(t>=0 for t in x)
    # Equality with both positive multipliers makes both constraints tight.
    assert a[0][0]*a[1][1]-a[1][0]*a[0][1]!=0
    f=dot(c,x)
    assert f==-dot(lam,b)==-5
    # Nonnegative Farkas combination: 0^T x ≤ -1.
    assert tuple(sum(col) for col in zip(*a2,strict=True))==(0,) and sum(b2)==-1
    # Feasible x0 and nonnegative improving ray d within nonnegative domain.
    x0=d=(F(1),)
    assert all(q>=0 for q in (*x0,*d))
    assert all(dot(row,x0)<=lim and dot(row,d)<=0 for row,lim in zip(a3,b3,strict=True))
    assert dot(c3,d)==-1
    return x,f,a,b,c

def code(x):
    found=re.search(r"HiGHS Status ([0-9]+):",x)
    assert found, x
    return int(found[1])

def capture(row, expected, native_status, success):
    assert type(row["status"]) is int and row["status"]==expected and row["success"] is success
    assert type(row["message"]) is str and 0<len(row["message"])<600
    assert code(row["message"])==native_status
    return {"case":row["case"],"scipy_status":expected,"highs_status":native_status,
            "success":success,"x":row["x"],"fun":row["fun"],"slack":row["slack"],"message":row["message"]}

def main():
    src=Path(sys.argv[1]).read_bytes()
    x,f,a,b,c=verify_math(src)
    if len(sys.argv)==2:
        print("Independent exact optimum, Farkas infeasibility, improving ray PASS")
        return
    path=Path(sys.argv[2]); r=json.loads(path.read_text())
    assert r["guest_starts"]==1 and r["exit_code"]==0 and r["termination"] is None and r["stderr"]==""
    assert r["fuel_used"]<=r["fuel_cap"]==650_000_000
    assert r["wasm_limits"]=={"memory":{"min":640,"max":1536},"autostart":False}
    assert hashlib.sha256(src).hexdigest()==r["source_sha256"]
    assert hashlib.sha256(r["stdout"].encode()).hexdigest()==r["stdout_sha256"]
    assert len(r["stdout"].encode())==r["stdout_bytes"]<=4000
    package=json.loads(r["stdout"])
    assert package["scipy"]=="1.18.1" and package["backends"]==["built-in","built-in"]
    assert package["method"]=="highs"
    opt,inf,unb=package["rows"]
    assert [q["case"] for q in (opt,inf,unb)]==["optimal","infeasible","unbounded"]
    assert len(opt["x"])==len(opt["slack"])==2
    assert all(type(z) is float and math.isfinite(z) for z in (*opt["x"],*opt["slack"],opt["fun"]))
    assert all(abs(z-float(t))<=TOL and z>=-TOL for z,t in zip(opt["x"],x,strict=True))
    assert abs(opt["fun"]-float(f))<=TOL and abs(float(dot(c,opt["x"]))-opt["fun"])<=TOL
    for row,bi,si in zip(a,b,opt["slack"],strict=True):
        slack=bi-float(dot(row,opt["x"]))
        assert slack>=-TOL and abs(slack-si)<=TOL and abs(si)<=TOL
    for notsol in (inf,unb):
        assert notsol["x"] is None and notsol["fun"] is None and notsol["slack"] is None
    result=[capture(opt,0,7,True),capture(inf,2,8,False),capture(unb,3,10,False)]
    data={"oracle":"exact Fraction certificates","absolute_tolerance":TOL,
          "rows":result,"receipt_sha256":hashlib.sha256(path.read_bytes()).hexdigest()}
    print(json.dumps(data,sort_keys=True,separators=(",",":")))

if __name__=="__main__":
    main()
