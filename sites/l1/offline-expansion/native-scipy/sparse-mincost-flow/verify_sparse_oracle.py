"""Independent exact bounded-flow oracle and receipt validation; no SciPy."""
from hashlib import sha256
import json
from math import fsum,isfinite
from pathlib import Path
import sys

INPUT="2ec44a326f67a7f924d4aadc6e495bab01c677736986dc2b236a966b88151acc"
SRC="5fe796b8003c363bf560c60bafa597c86db542621e0c9dca94de507a0d49ae83"
WASM="57725f4dbeb6cff303383e0ed5823f57bd3b3c0298b915ee5d8c8e65370a7db7"
ZIP="17e4ab661d118734e07537a1113f74bebb1fdeaa1f06d87e392cfe861e48a79e"
TOL=2e-10
if len(sys.argv) not in (2,3):
    raise SystemExit("usage: sparse_oracle INPUT [EXACT_RECEIPT]")
raw=Path(sys.argv[1]).read_bytes()
assert len(raw)==1894 and sha256(raw).hexdigest()==INPUT
model=json.loads(raw)
n,b,arcs=model["n"],model["b"],model["arcs"]
m=len(arcs)
assert (n,m,len(b),sum(b))==(48,138,48,0)
assert all(type(z) is int for z in b)
assert all(len(a)==4 and all(type(t) is int for t in a) and 0<=a[0]<n and 0<=a[1]<n and a[0]!=a[1] and a[3]>0 for a in arcs)
nnz=sum((u!=n-1)+(v!=n-1) for u,v,c,h in arcs)
assert nnz==273

# Determine unique dual potentials from the chain costing constraints and the
# omitted sink's zero-potential gauge, independently of planted flow formula.
by_arc={(u,v):j for j,(u,v,c,cap) in enumerate(arcs)}
assert len(by_arc)==m
tree=[by_arc[j,j+1] for j in range(n-1)]
yt=[0]*n
for u in range(n-2,-1,-1):
    yt[u]=arcs[tree[u]][2]+yt[u+1]
rc=[c-(yt[u]-yt[v]) for u,v,c,cap in arcs]

# Non-tree flows pin to the signed reduced-cost bounds. A cumulative cut
# balance, not numerical optimization or a replay of input generation, gives
# the remaining chain flows.
rem=b[:]
xr=[None]*m
tree_set=set(tree)
for j,(u,v,c,cap) in enumerate(arcs):
    if j in tree_set:
        assert rc[j]==0
    else:
        assert rc[j]!=0
        xr[j]=cap if rc[j]<0 else 0
        rem[u]-=xr[j]
        rem[v]+=xr[j]
assert sum(rem)==0
prefix=0
for u,j in enumerate(tree):
    prefix+=rem[u]
    xr[j]=prefix
    assert 0<xr[j]<arcs[j][3]
lr=[max(0,r) for r in rc]
ur=[min(0,r) for r in rc]
primal=sum(c*z for (u,v,c,cap),z in zip(arcs,xr))
dual=sum(y*d for y,d in zip(yt,b))+sum(cap*g for (u,v,c,cap),g in zip(arcs,ur))
assert primal==dual==73

balance=[0]*n
for (u,v,c,cap),x,l,h in zip(arcs,xr,lr,ur):
    assert 0<=x<=cap and l>=0 and h<=0
    assert (c-(yt[u]-yt[v])-l-h,l*x,h*(cap-x))==(0,0,0)
    balance[u]+=x
    balance[v]-=x
assert balance==b
def compact(x):
    return json.dumps(x,allow_nan=False,sort_keys=True,separators=(",",":"))
reference={"primal":primal,"dual":dual,"x":xr,"y":yt[:-1],"lower":lr,"upper":ur,
    "unique_from_chain_and_strict_nontree_reduced_cost":True,"independent_constraints":n-1,
    "arcs":m,"nnz":nnz,"interior":sum(0<x<cap for (u,v,c,cap),x in zip(arcs,xr)),
    "lower_active":sum(x==0 for x in xr),"upper_active":sum(x==cap for (u,v,c,cap),x in zip(arcs,xr))}
ref_bytes=(compact(reference)+"\n").encode("utf-8")
if len(sys.argv)==2:
    print(compact(reference))
    sys.exit(0)

def compare(a,truth):
    assert type(a) is list and len(a)==len(truth)
    assert all(type(x) in (int,float) and isfinite(x) for x in a)
    e=max(abs(x-y) for x,y in zip(a,truth))
    assert e<=TOL,(e,TOL)
    return e

receipt=Path(sys.argv[2]).read_bytes()
r=json.loads(receipt)
assert r["scope"]=="offline_restored_LX_WASI_real_HiGHS_sparse_min_cost_flow" and r["guest_starts"]==1
assert r["interrupted_fixture_replayed"] is False and r["source_sha256"]==SRC
assert r["candidate_wasm_sha256"]==WASM and r["candidate_zip_sha256"]==ZIP and r["candidate_zip_bytes"]==17168097
assert r["dataset_sha256"]==INPUT and r["dataset_bytes"]==1894
assert r["wasm_limits"]=={"memory":{"min":640,"max":1536},"autostart":False}
assert r["exit_code"]==0 and r["termination"] is None and r["stderr_bytes"]==0 and r["stderr"]==""
assert r["fuel_cap"]==650000000 and 0<r["fuel_used"]<=r["fuel_cap"]
std=r["stdout"].encode("utf-8")
assert r["stdout_sha256"]==sha256(std).hexdigest() and r["stdout_bytes"]==len(std)<4000
out=json.loads(std)
assert out["input_sha256"]==INPUT and out["scipy"]=="1.18.1" and out["numpy"]=="2.5.4" and out["backend"]=="built-in"
assert (out["shape"],out["nnz"],out["format"],out["presolve"])==([47,138],273,"csc",False)
assert out["status"]==0 and out["success"] is True and type(out["nit"]) is int and out["nit"]>0
x,y,lower,upper=(out[k] for k in ("x","dual_y","dual_lower","dual_upper"))
maxerr={k:compare(a,q) for k,a,q in (("x",x,xr),("y",y,yt[:-1]),("lower",lower,lr),("upper",upper,ur))}
y=y+[0.]
for j,((u,v,c,cap),z,l,h) in enumerate(zip(arcs,x,lower,upper)):
    assert z>=-TOL and z<=cap+TOL and l>=-TOL and h<=TOL
tot=[[] for unused in range(n)]
for (u,v,c,cap),z in zip(arcs,x):
    tot[u].append(z)
    tot[v].append(-z)
maxerr["balance"]=max(abs(fsum(xs)-d) for xs,d in zip(tot,b))
maxerr["stationarity"]=max(abs(c-(y[u]-y[v])-l-h) for (u,v,c,cap),l,h in zip(arcs,lower,upper))
maxerr["complementarity"]=max(max(abs(l*z),abs(h*(cap-z))) for (u,v,c,cap),z,l,h in zip(arcs,x,lower,upper))
actual_primal=fsum(c*z for (u,v,c,cap),z in zip(arcs,x))
actual_dual=fsum(y_i*b_i for y_i,b_i in zip(y,b))+fsum(cap*h for (u,v,c,cap),h in zip(arcs,upper))
maxerr["duality_gap"]=abs(actual_primal-actual_dual)
maxerr["objective_vs_reference"]=abs(actual_primal-primal)
assert type(out["fun"]) in (int,float) and abs(out["fun"]-actual_primal)<=TOL
assert all(e<=TOL for e in maxerr.values()),maxerr
print(compact({"status":"PASS","nit":out["nit"],"shape":out["shape"],"nnz":nnz,
   "primal_objective":actual_primal,"dual_objective":actual_dual,
   "active":{"lower":reference["lower_active"],"interior":reference["interior"],"upper":reference["upper_active"]},
   "reference_sha256":sha256(ref_bytes).hexdigest(),"receipt_sha256":sha256(receipt).hexdigest(),
   "absolute_tolerance":TOL,"max_abs_error":maxerr,"guest_wall_ms":r["guest_wall_ms"],
   "fuel_used":r["fuel_used"],"fuel_cap":r["fuel_cap"]}));
