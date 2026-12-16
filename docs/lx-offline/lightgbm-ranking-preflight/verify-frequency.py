"""Verify exact observed frequency terminal without a guest."""
import hashlib,json,math,pathlib,sys
from frequency_oracle import TABLE,expand,oracle
raw=pathlib.Path(sys.argv[1]).read_bytes()
assert hashlib.sha256(raw).hexdigest()=="1bf6e4409c9426141cc76b9b6126b218d6ef1657fe3e4213301fad757ec2ff01"
t=json.loads(raw);assert t["exit_code"]==0 and t["termination"] is None and t["stderr"]=="" and 0<t["fuel_used"]<=100_000_000
z=json.loads(t["stdout"]); assert (z["compressed_rows"],z["expanded_rows"])==(6,20)
for k,rows in (("compressed",TABLE),("expanded",expand()),("scaled",[(x,y,4*w) for x,y,w in TABLE])):
    a=z[k]; expected=oracle(rows)
    assert a["leaves"]==[[i] for i in expected["partition"]]
    assert all(math.isclose(x,y,abs_tol=2e-7,rel_tol=1e-6) for x,y in zip(a["scores"],expected["scores"],strict=True))
    assert math.isclose(a["gain"][0],expected["gain"],abs_tol=2e-7,rel_tol=1e-6) and a["gain"][1]==0
a,b,c=(z[k] for k in ("compressed","expanded","scaled"))
for k in ("scores","leaves","gain"):assert a[k]==b[k]
assert c["leaves"]==a["leaves"] and c["gain"]==[4*g for g in a["gain"]]
assert all(abs(x-y)<=2.3e-15 for x,y in zip(a["scores"],c["scores"],strict=True))
print("PASS: immutable frequency terminal, exact Fraction references, measured gain scaling")
