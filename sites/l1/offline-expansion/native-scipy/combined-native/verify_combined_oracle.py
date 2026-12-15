"""Independent exact references; does not import NumPy/SciPy or start a guest."""
import hashlib
import itertools
import json
import sys
from decimal import Context, Decimal
from fractions import Fraction
from pathlib import Path

TOL = 2e-12
SHA_WASM = "57725f4dbeb6cff303383e0ed5823f57bd3b3c0298b915ee5d8c8e65370a7db7"
SHA_ZIP = "17e4ab661d118734e07537a1113f74bebb1fdeaa1f06d87e392cfe861e48a79e"
SHA_SOURCE = "43b1ab71e0c8f15853ef9c1697d1188a6b9057855604ca5d0e4dbe95d9d6e5e3"
RULES=((1,1,5),(2,1,8),(1,3,12),(-1,0,0),(0,-1,0))
def lp_ref():
    xy=set()
    for (a,b,q),(c,d,r) in itertools.combinations(RULES,2):
        det=a*d-b*c
        if det:
            x,y=Fraction(q*d-b*r,det),Fraction(a*r-q*c,det)
            if all(u*x+v*y<=w for u,v,w in RULES):
                xy.add((x,y))
    vals=sorted((-3*x-2*y,x,y) for x,y in xy)
    assert vals[0]==(-13,3,2) and vals[1][0]>vals[0][0]
    assert [(x,y,f) for f,x,y in vals]==[(3,2,-13),(4,0,-12),(Fraction(3,2),Fraction(7,2),Fraction(-23,2)),(0,4,-8),(0,0,0)]
    return [3,2],-13,[0,0,3],[[str(x),str(y),str(f)] for f,x,y in vals]

def dft_i4(xs,inverse=False):
    # Exact fourth roots and Gaussian integer multiplication, not an FFT.
    roots=((1,0),(0,1 if inverse else -1),(-1,0),(0,-1 if inverse else 1))
    rows=[]
    for k in range(4):
        terms=[]
        for j,(a,b) in enumerate(xs):
            u,v=roots[(j*k)%4]
            terms.append((a*u-b*v,a*v+b*u))
        rows.append([sum(terms_i)/(4 if inverse else 1) for terms_i in zip(*terms)])
    return rows

P=((0,0),(2,0),(0,2),(-2,0),(0,-2),(5,5),(3,-2))
Q=(("unique-k3",(4,3),3),("tie-k3",(0,0),3),("tie-k5",(0,0),5))
K=[]
for key,q,k in Q:
    dist2={i:sum((u-v)**2 for u,v in zip(p,q)) for i,p in enumerate(P)}
    K.append((key,k,dist2,sorted(dist2.values())[:k]))

in_forward=((2,-1),(-1,3),(4,0),(0,-2))
in_inverse=((4,0),(0,4),(-4,0),(0,-4))
F=dft_i4(in_forward)
I=dft_i4(in_inverse,True)
R=dft_i4(F,True)
assert R==[list(pair) for pair in in_forward]
L=lp_ref()
def compact(x): return json.dumps(x,allow_nan=False,sort_keys=True,separators=(",",":"))
if len(sys.argv)==1:
    print(compact({"lp":{"x":L[0],"fun":L[1],"slack":L[2],"vertices_x_y_fun":L[3]},
        "fft":{"forward":F,"inverse":I,"roundtrip":R},
        "knn":[{"name":key,"size":k,"min_squared":r,"all_squared":d} for key,k,d,r in K], "tolerance":TOL}))
    sys.exit(0)

def require_close(a,b):
    if isinstance(b,(list,tuple)):
        assert isinstance(a,list) and len(a)==len(b),(a,b)
        return max((require_close(x,y) for x,y in zip(a,b)),default=0)
    assert type(a) in (int,float) and abs(a-b)<=TOL,(a,b)
    return abs(a-b)

receipt=Path(sys.argv[1]).read_bytes()
r=json.loads(receipt)
assert r["scope"]=="offline_restored_LX_WASI_SciPy_HiGHS_FFT_cKDTree_combined"
assert r["guest_starts"]==1 and r["interrupted_fixture_replayed"] is False
assert r["source_sha256"]==SHA_SOURCE and r["candidate_wasm_sha256"]==SHA_WASM and r["candidate_zip_sha256"]==SHA_ZIP
assert r["candidate_zip_bytes"]==17168097 and r["wasm_limits"]=={"memory":{"min":640,"max":1536},"autostart":False}
assert r["exit_code"]==0 and r["termination"] is None and r["stderr"]=="" and r["stderr_bytes"]==0
assert r["fuel_cap"]==650000000 and 0<r["fuel_used"]<=r["fuel_cap"]
std=r["stdout"].encode("utf-8")
assert r["stdout_sha256"]==hashlib.sha256(std).hexdigest() and r["stdout_bytes"]==len(std)<=4000
rows=[json.loads(s) for s in std.splitlines()]
assert [x["phase"] for x in rows]==["versions","lp","fft","knn"]
v,lp,ff,kn=rows
assert v=={"phase":"versions","scipy":"1.18.1","numpy":"2.5.4"}
assert all(row["backend"]=="built-in" for row in (lp,ff,kn))
assert lp["success"] is True and lp["status"]==0
lp_err=max(require_close(lp["x"],L[0]),require_close(lp["fun"],L[1]),require_close(lp["slack"],L[2]))
x,y=map(Fraction,lp["x"])
assert all(a*x+b*y<=c+Fraction(2,10**12) for a,b,c in RULES)
assert abs(Fraction(lp["fun"])-(-3*x-2*y))<=Fraction(2,10**12)
assert ff["norm"]=="backward" and ff["workers"]==1
fft_err={k:require_close(ff[k],want) for k,want in (("forward",F),("inverse",I),("roundtrip",R))}
assert (kn["n"],kn["m"],kn["leafsize"],kn["p"],kn["eps"],kn["workers"])==(7,2,2,2,0,1)
assert len(kn["rows"])==len(K)
kn_errors={}; observed={}
ctx=Context(prec=70)
for got,(key,k,d2,min2) in zip(kn["rows"],K):
    assert got["name"]==key
    ids,dist=got["indices"],got["distances"]
    assert len(ids)==len(dist)==k and all(type(i) is int and i in d2 for i in ids)
    assert len(set(ids))==k and [d2[i] for i in ids]==min2
    assert all(type(x) in (float,int) and x>=0 for x in dist)
    errors=[ctx.copy_abs(ctx.subtract(Decimal(x),ctx.sqrt(Decimal(z)))) for x,z in zip(dist,min2)]
    assert max(errors)<=Decimal("2e-12")
    kn_errors[key]=float(max(errors))
    observed[key]={"indices":ids,"distances":dist,"min_squared":min2}
print(compact({"status":"PASS","receipt_sha256":hashlib.sha256(receipt).hexdigest(),"lp":{"x":lp["x"],"fun":lp["fun"],
    "slack":lp["slack"],"max_abs_error":lp_err},"fft":{"forward":ff["forward"],"inverse":ff["inverse"],"roundtrip":ff["roundtrip"],"max_abs_error":fft_err},
    "knn":observed,"knn_max_abs_error":kn_errors,"fuel_used":r["fuel_used"],"fuel_cap":r["fuel_cap"],
    "guest_wall_ms":r["guest_wall_ms"],"tolerance":TOL}));
