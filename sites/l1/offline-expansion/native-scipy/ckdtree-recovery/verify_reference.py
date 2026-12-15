#!/usr/bin/env python3
"""Exact fractional exhaustive distances; no NumPy, SciPy, or kd-tree oracle."""
import ast
import hashlib
import json
import math
from decimal import Decimal as D, localcontext
from fractions import Fraction as F
from pathlib import Path
import sys

def sha(b): return hashlib.sha256(b).hexdigest()

def squared(x,y):
    return sum(((F(str(a))-F(str(b)))**2 for a,b in zip(x,y,strict=True)),F(0))

def layout(old,new):
    assert new.startswith(old)
    a=ast.parse(old)
    tree,=[n for n in ast.walk(a) if isinstance(n,ast.Call) and getattr(n.func,"id",None)=="cKDTree"]
    q,=[n for n in ast.walk(a) if isinstance(n,ast.Call) and getattr(n.func,"attr",None)=="query"]
    assert {x.arg:ast.literal_eval(x.value) for x in tree.keywords}=={"leafsize":1}
    assert {x.arg:ast.literal_eval(x.value) for x in q.keywords}=={"k":2,"workers":1}
    points, queries=ast.literal_eval(tree.args[0]),ast.literal_eval(q.args[0])
    assert points==[[0,0],[2,0],[0,2],[2,2]] and len(queries)==2
    t,=[n for n in ast.parse(new).body if isinstance(n,ast.Assign) and
        any(getattr(v,"id",None)=="TIE_CASES" for v in n.targets)]
    ties=ast.literal_eval(t.value)
    return points,[(f"legacy-{j}",v,2) for j,v in enumerate(queries)]+list(ties)

def dec(f):return D(f.numerator)/D(f.denominator)

def check(points,spec,row):
    name,q,k=spec
    assert row["id"]==name and row["k"]==k
    ds=[squared(p,q) for p in points]
    kth=sorted(ds)[k-1]
    nearer={i for i,d in enumerate(ds) if d<kth}
    boundary={i for i,d in enumerate(ds) if d==kth}
    selected=row["indices"]; distances=row["distances"]
    assert len(selected)==len(set(selected))==len(distances)==k
    assert all(type(i) is int and 0<=i<len(points) for i in selected)
    assert nearer<=set(selected)<=nearer|boundary
    selected_sq=[ds[i] for i in selected]
    assert selected_sq==sorted(ds)[:k]
    assert all(type(d) is float and math.isfinite(d) for d in distances)
    errors=[abs(D.from_float(d)-dec(s).sqrt()) for d,s in zip(distances,selected_sq,strict=True)]
    assert max(errors)<D("1e-12")
    return {"id":name,"indices":selected,"distances":distances,
            "oracle_squared_distances":[str(v) for v in selected_sq],
            "all_ids_tied_at_k_boundary":sorted(boundary),"max_abs_error":float(max(errors))}

def main():
    old,new,provenance,path=map(Path,sys.argv[1:])
    src0,src=old.read_bytes(),new.read_bytes()
    pkg=json.loads(provenance.read_bytes())
    points,specs=layout(src0,src)
    r=json.loads(path.read_bytes())
    assert r["source_sha256"]==sha(src) and r["historical_source_sha256"]==sha(src0)==pkg["historical_fixture_sha256"]
    assert r["exit_code"]==0 and r["termination"] is None and r["stderr"]==""
    assert r["guest_starts"]==1 and r["fuel_used"]<=r["fuel_cap"]==650000000
    assert sha(r["stdout"].encode())==r["stdout_sha256"] and len(r["stdout"].encode())==r["stdout_bytes"]<=4000
    lines=r["stdout"].splitlines(keepends=True)
    assert len(lines)==2 and lines[0]==pkg["v51_legacy_stdout"]
    u=json.loads(lines[1])
    assert u["backend"]=="built-in" and u["scipy"]=="1.18.1"
    assert (u["n"],u["m"],u["leafsize"],u["workers"])==(4,2,1,1)
    assert u["size"]>1 and len(u["rows"])==len(specs)
    with localcontext() as ctx:
        ctx.prec=75
        rows=[check(points,s,q) for s,q in zip(specs,u["rows"],strict=True)]
        # The unrounded statuses attest to exact, uniquely ordered legacy nearest sets.
        assert [x["indices"] for x in rows[:2]]==[[1,0],[2,0]]
        assert [x["all_ids_tied_at_k_boundary"] for x in rows[2:]]==[[0,1,2,3],[0,1,2,3],[0,1]]
        assert set(rows[3]["indices"])=={0,1,2,3} and set(rows[4]["indices"])=={0,1}
    print(json.dumps({"rows":rows,"historical_rounded_stdout_matches":True,
                      "receipt_sha256":sha(path.read_bytes()),
                      "max_abs_error":max(q["max_abs_error"] for q in rows),
                      "oracle":"all points, exact Fraction squared distances; Decimal75 square root",
                      "tie_contract":"chosen sets valid; no promise of ordering or cutoff selection among ties"},
                     sort_keys=True,separators=(",",":")))

if __name__=="__main__":
    main()
