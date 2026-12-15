#!/usr/bin/env python3
"""Exact exhaustive squared Euclidean distances; Decimal square-root comparison."""
import ast
import hashlib
import json
import math
from decimal import Decimal as D, localcontext
from fractions import Fraction as F
from pathlib import Path
import sys

TOL=D("1e-12")
def sha(b):return hashlib.sha256(b).hexdigest()
def expected(source):
    found={}
    for s in ast.parse(source).body:
        if isinstance(s,ast.Assign) and len(s.targets)==1:
            name=getattr(s.targets[0],"id",None)
            if name in {"POINTS","QUERIES"}:
                assert name not in found
                found[name]=ast.literal_eval(s.value)
    pts,queries=found["POINTS"],found["QUERIES"]
    assert len(pts)==len(set(pts))==7 and all(len(q)==3 for q in pts)
    exp=[]
    for name,q,k in queries:
        assert len(q)==3 and 1<=k<=len(pts)
        all_d=[sum(((F(str(a))-F(str(b)))**2 for a,b in zip(p,q,strict=True)),F(0)) for p in pts]
        cut=sorted(all_d)[k-1]
        near={i for i,d in enumerate(all_d) if d<cut}
        tied={i for i,d in enumerate(all_d) if d==cut}
        exp.append((name,k,all_d,near,tied))
    assert [e[0] for e in exp]==["unique-k3","tie-k3","tie-k4"]
    assert [e[3] for e in exp]==[{0,1},{0},{0}]
    assert [e[4] for e in exp]==[{2},{1,2,3},{1,2,3}]
    assert [sorted(e[2])[:e[1]] for e in exp]==[
        [F(9,16),F(41,16),F(57,16)],[F(3,4),F(11,4),F(11,4)],[F(3,4),F(11,4),F(11,4),F(11,4)],
    ]
    return exp

def check(e,actual):
    name,k,all_d,near,tied=e
    assert name==actual["id"] and k==actual["k"]
    ids,dist=actual["indices"],actual["distances"]
    assert len(ids)==len(set(ids))==len(dist)==k
    assert all(type(i) is int and 0<=i<len(all_d) for i in ids)
    assert near<=set(ids)<=near|tied
    sq=[all_d[i] for i in ids]
    assert sq==sorted(all_d)[:k]
    assert all(type(v) is float and math.isfinite(v) and v>=0 for v in dist)
    diff=[abs(D.from_float(got)-(D(x.numerator)/D(x.denominator)).sqrt())
          for got,x in zip(dist,sq,strict=True)]
    assert max(diff)<=TOL
    return {"id":name,"indices":ids,"distances":dist,"squared":[str(x) for x in sq],
            "strictly_nearer_ids":sorted(near),"boundary_tied_ids":sorted(tied),"max_abs_error":float(max(diff))}

def main():
    source=Path(sys.argv[1]).read_bytes()
    exp=expected(source)
    if len(sys.argv)==2:
        print("Independent rational ranking and tie expectations verified")
        return
    p=Path(sys.argv[2]); r=json.loads(p.read_bytes())
    assert r["guest_starts"]==1 and r["interrupted_fixture_replayed"] is False
    assert r["source_sha256"]==sha(source)
    assert r["candidate_wasm_sha256"]=="57725f4dbeb6cff303383e0ed5823f57bd3b3c0298b915ee5d8c8e65370a7db7"
    assert r["candidate_zip_sha256"]=="17e4ab661d118734e07537a1113f74bebb1fdeaa1f06d87e392cfe861e48a79e"
    assert r["exit_code"]==0 and r["termination"] is None and r["stderr"]==""
    assert r["fuel_used"]<=r["fuel_cap"]==650000000
    assert len(r["stdout"].encode())==r["stdout_bytes"]<=4000
    assert sha(r["stdout"].encode())==r["stdout_sha256"]
    result=json.loads(r["stdout"])
    assert result["backend"]=="built-in" and result["scipy"]=="1.18.1"
    assert (result["n"],result["m"],result["leafsize"],result["p"],result["eps"],result["workers"])==(7,3,2,2.0,0.0,1)
    assert result["tree_size"]>1
    with localcontext() as ctx:
        ctx.prec=80
        rows=[check(e,a) for e,a in zip(exp,result["rows"],strict=True)]
    assert rows[0]["indices"]==[0,1,2]
    assert set(rows[2]["indices"])=={0,1,2,3}
    print(json.dumps({"rows":rows,"max_abs_error":max(x["max_abs_error"] for x in rows),
         "receipt_sha256":sha(p.read_bytes()),"oracle":"exhaustive Fraction squares and Decimal80 square roots",
         "ties":"equal-distance order and k-boundary subset are observations, not guarantees"},
        sort_keys=True,separators=(",",":")))

if __name__=="__main__":
    main()
