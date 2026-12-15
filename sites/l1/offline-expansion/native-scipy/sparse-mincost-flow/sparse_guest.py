"""One fixed sparse bounded min-cost flow using genuine SciPy/HiGHS."""
import _imp
import hashlib
import json
import numpy as np
import scipy
from scipy.optimize import linprog
from scipy.sparse import csc_matrix,issparse

PIN="2ec44a326f67a7f924d4aadc6e495bab01c677736986dc2b236a966b88151acc"
with open("/work/dataset.bin","rb") as f:
    raw=f.read(1895)
assert len(raw)==1894 and hashlib.sha256(raw).hexdigest()==PIN
assert scipy.__version__=="1.18.1" and np.__version__=="2.5.4"
assert _imp.is_builtin("scipy.optimize._highspy._core")==1
assert _imp.is_builtin("scipy.optimize._highspy._highs_options")==1
input=json.loads(raw)
n,arcs,b=input["n"],input["arcs"],input["b"]
m=len(arcs)
assert n==48 and m==138 and len(b)==n and sum(b)==0
rows,cols,val=[],[],[]
for j,(u,v,c,cap) in enumerate(arcs):
    assert 0<=u<n and 0<=v<n and u!=v and cap>0
    if u<n-1:
        rows.append(u); cols.append(j); val.append(1.)
    if v<n-1:
        rows.append(v); cols.append(j); val.append(-1.)
matrix=csc_matrix((val,(rows,cols)),shape=(n-1,m),dtype=np.float64)
assert issparse(matrix) and matrix.format=="csc" and matrix.nnz==273
r=linprog([a[2] for a in arcs],A_eq=matrix,b_eq=b[:-1],
    bounds=[(0,a[3]) for a in arcs],method="highs",options={"presolve":False})
def vals(a):
    return a.tolist() if a is not None else None
print(json.dumps({"scipy":scipy.__version__,"numpy":np.__version__,"backend":"built-in",
  "input_sha256":PIN,"shape":list(matrix.shape),"nnz":int(matrix.nnz),"format":matrix.format,
  "presolve":False,"status":int(r.status),"success":bool(r.success),"nit":int(r.nit),
  "x":vals(r.x),"fun":float(r.fun) if r.fun is not None else None,
  "dual_y":vals(r.eqlin.marginals),"dual_lower":vals(r.lower.marginals),"dual_upper":vals(r.upper.marginals)},
  allow_nan=False,sort_keys=True,separators=(",",":")),flush=True)
assert r.success and r.status==0
