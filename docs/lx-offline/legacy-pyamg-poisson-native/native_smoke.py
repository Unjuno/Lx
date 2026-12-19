"""Authentic original PyAMG Poisson fixture, host-only."""
import importlib.machinery,json,sys,time
from pathlib import Path
p=Path(__file__).resolve().parent
sys.path.insert(0,str(p/"host"))
import numpy as np, scipy, pyamg
from hashlib import sha256
assert pyamg.__version__=="5.3.0"
t=time.perf_counter()
A=pyamg.gallery.poisson((64,64),format='csr')
truth=np.ones(A.shape[0])
b=A@truth
ml=pyamg.smoothed_aggregation_solver(A)
x=ml.solve(b,tol=1e-10,maxiter=100)
r=float(np.linalg.norm(A@x-b)/np.linalg.norm(b))
mx=float(np.max(np.abs(x-truth)))
wall=time.perf_counter()-t
assert A.shape==(4096,4096) and r<1e-9 and mx<1e-7
X=x.reshape(64,64)
P=np.pad(X,1)
fixed_rhs=np.zeros((64,64))
fixed_rhs[0,:]+=1; fixed_rhs[-1,:]+=1; fixed_rhs[:,0]+=1; fixed_rhs[:,-1]+=1
Ax=4*X-P[2:,1:-1]-P[:-2,1:-1]-P[1:-1,2:]-P[1:-1,:-2]
ind=float(np.sqrt(np.sum((Ax-fixed_rhs)**2)/264))
assert A.nnz==20224 and np.array_equal(b.reshape(64,64),fixed_rhs) and int(fixed_rhs.sum())==256
assert ind<1e-9 and abs(ind-r)<1e-14
ss=(json.dumps(x.tolist(),separators=(",",":"),allow_nan=False)+"\n").encode()
actual_native=sorted(n for n,k in sys.modules.items() if n.startswith("pyamg.") and any(
 (getattr(k,"__file__",None) or "").endswith(i) for i in importlib.machinery.EXTENSION_SUFFIXES))
out={"schema":"lx.legacy-pyamg-native-evidence/v1","scope":"native host original wheel and original numerical calls; not WASI/L1",
 "unknowns":A.shape[0],"matrix_entries":A.nnz,"rhs_sum":256,"rhs_norm_squared":264,
 "relative_residual":r,"independent_stencil_relative_residual":ind,"max_solution_error":mx,
 "elapsed_s":round(wall,6),"native_stats":{"pyamg":pyamg.__version__,"scipy":scipy.__version__,"numpy":np.__version__,"python":".".join(map(str,sys.version_info[:3])),"platform":sys.platform,
 "pyamg_native_extension_modules":actual_native},"solution_sha256":sha256(ss).hexdigest(),"solution_bytes":len(ss),
 "guest_starts":0,"site_calls":0}
(p/"solution.json").write_bytes(ss)
(p/"host-evidence.json").write_text(json.dumps(out,sort_keys=True,indent=2)+"\n",encoding="utf-8")
print(json.dumps(out,sort_keys=True))