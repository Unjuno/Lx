"""Verify all sparse-solve outputs using exact rational arithmetic, no SciPy."""
import base64
from fractions import Fraction as F
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
import struct
import sys
import zlib

D="dd4e620ec739d5e0725b72fd5f1c895af84e06a2c834528bd3239a91e8eb2ed6"
SRC="866f2edb794fc50e5fbac435060beadcd2ae3ce5bde7db30b793981bf57fa11b"
WASM="57725f4dbeb6cff303383e0ed5823f57bd3b3c0298b915ee5d8c8e65370a7db7"
ZIP="17e4ab661d118734e07537a1113f74bebb1fdeaa1f06d87e392cfe861e48a79e"
N=512
TOL=F(2,10**12)
if len(sys.argv) not in (2,3):
    raise SystemExit("usage: verify_direct INPUT [EXACT_RECEIPT]")
raw=Path(sys.argv[1]).read_bytes()
assert len(raw)==19156 and sha256(raw).hexdigest()==D
magic,version,n,nnz=struct.unpack_from("<4sHHI",raw)
assert (magic,version,n,nnz)==(b"LS52",1,N,2508)
rhs_float=struct.unpack_from("<512d",raw,12+6*nnz)
assert len(rhs_float)==N and all(map(isfinite,rhs_float))
rhs=list(map(F,rhs_float))
rows=[{} for _ in range(n)]
for i,j,a in struct.iter_unpack("<HHh",raw[12:12+6*nnz]):
    assert 0<=i<n and 0<=j<n and j not in rows[i] and a
    assert j-i in (-25,-1,0,1,25)
    rows[i][j]=a
assert sum(map(len,rows))==nnz
assert any(a!=rows[j].get(i) for i,row in enumerate(rows) for j,a in row.items())
dominance=min(abs(row[i])-sum(abs(a) for j,a in row.items() if j!=i)
    for i,row in enumerate(rows))
assert dominance==2
x_ref=[F(((17*i+3)%31)-15,8) for i in range(n)]
def residual(x):
    return [sum(a*x[j] for j,a in row.items())-b for row,b in zip(rows,rhs)]
assert all(r==0 for r in residual(x_ref))
norm=max(map(abs,rhs))
assert norm==F(51,2)
expected_hash=sha256(struct.pack("<512d",*x_ref)).hexdigest()
def compact(x):
    print(json.dumps(x,allow_nan=False,sort_keys=True,separators=(",",":")))
if len(sys.argv)==2:
    compact({"matrix_shape":[n,n],"nnz":nnz,"input_bytes":len(raw),"input_sha256":D,"minimum_strict_diagonal_margin":dominance,
        "exact_manufactured_solution_sha256_f64le":expected_hash,"exact_residual_inf":0,"b_norm_inf":float(norm),
        "selected_exact_x":{"0":float(x_ref[0]),"255":float(x_ref[255]),"511":float(x_ref[511])}})
    sys.exit(0)

blob=Path(sys.argv[2]).read_bytes()
r=json.loads(blob)
assert r["scope"]=="offline_restored_LX_WASI_real_SuperLU_sparse_512" and r["guest_starts"]==1
assert r["interrupted_fixture_replayed"] is False and r["source_sha256"]==SRC
assert r["candidate_wasm_sha256"]==WASM and r["candidate_zip_sha256"]==ZIP and r["candidate_zip_bytes"]==17168097
assert r["dataset_sha256"]==D and r["dataset_bytes"]==len(raw)
assert r["wasm_limits"]=={"memory":{"min":640,"max":1536},"autostart":False}
assert r["exit_code"]==0 and r["termination"] is None and r["stderr_bytes"]==0 and r["stderr"]==""
assert r["fuel_cap"]==650000000 and 0<r["fuel_used"]<=r["fuel_cap"]
std=r["stdout"].encode("utf-8")
assert r["stdout_sha256"]==sha256(std).hexdigest() and r["stdout_bytes"]==len(std)<4000
out=json.loads(std)
assert out["input_sha256"]==D and out["scipy"]=="1.18.1" and out["numpy"]=="2.5.4" and out["native_superlu"]=="built-in"
assert (out["shape"],out["nnz"],out["format"],out["dtype"],out["permc_spec"],out["use_umfpack"])==([n,n],nnz,"csc","float64","COLAMD",False)
assert out["solution_bytes"]==8*n and out["solution_encoding"]=="zlib+base64+f64le"
compressed=base64.b64decode(out["solution_b64"],validate=True)
assert len(compressed)==out["compressed_bytes"] and len(compressed)<2950
unzip=zlib.decompressobj()
unpacked=unzip.decompress(compressed,8*n+1)
assert len(unpacked)==8*n and unzip.eof and not unzip.unused_data and not unzip.unconsumed_tail
assert sha256(unpacked).hexdigest()==out["solution_sha256"]
xs=struct.unpack("<512d",unpacked)
assert len(xs)==n and all(map(isfinite,xs))
a=list(map(F,xs))
xerr=max(abs(x-y) for x,y in zip(a,x_ref))
res=max(map(abs,residual(a)))
rel=res/norm
bound=res/dominance
assert xerr<=TOL and rel<=TOL and xerr<=bound
assert out["b_norm_inf"]==float(norm)
assert type(out["max_abs_residual"]) in (int,float) and isfinite(out["max_abs_residual"])
assert abs(F(out["max_abs_residual"])-res)<=TOL
compact({"status":"PASS","shape":[n,n],"nnz":nnz,"minimum_strict_diagonal_margin":dominance,
    "max_abs_solution_error":float(xerr),"max_abs_residual":float(res),"relative_inf_residual":float(rel),
    "guest_matrix_residual_inf":out["max_abs_residual"],"independent_residual_error_bound":float(bound),
    "raw_solution_sha256_f64le":out["solution_sha256"],"raw_solution_bytes":8*n,
    "compressed_bytes":len(compressed),"receipt_sha256":sha256(blob).hexdigest(),
    "fuel_used":r["fuel_used"],"fuel_cap":r["fuel_cap"],"guest_wall_ms":r["guest_wall_ms"]})
