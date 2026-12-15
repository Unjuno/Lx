"""A distinct upstream optimize dependency probe; no stats-overlay retry."""
import _imp
import importlib.util
import json
import traceback
import numpy as np
import scipy
import scipy.optimize
from scipy.sparse import csc_array,issparse,vstack
assert (scipy.__version__,np.__version__)==("1.18.1","2.5.4")
sp=vstack([csc_array([[2,3]]),csc_array([[5,7]])])
assert issparse(sp) and sp.sum()==17
assert all(not hasattr(scipy.optimize,n) for n in ("milp","LinearConstraint"))
scipy.optimize.__path__.append("/work/project.zip/scipy/optimize")
modules=("scipy.optimize._milp","scipy.optimize._constraints","scipy.optimize.elementwise")
origin={n:importlib.util.find_spec(n).origin for n in modules}
assert all(v.startswith("/work/project.zip/scipy/optimize/") for v in origin.values())
names=("scipy.optimize._highspy._core","scipy.optimize._highspy._highs_options","scipy.stats._stats",
       "scipy.stats._sobol","scipy.stats._qmc_cy","scipy.stats._rcont.rcont",
       "scipy.stats._unuran.unuran_wrapper","scipy.stats._ansari_swilk_statistics",
       "scipy.stats._biasedurn","scipy.stats._qmvnt_cy","scipy.stats._levy_stable.levyst",
       "scipy.sparse._sparsetools","scipy.linalg._fblas")
observed={"scipy":scipy.__version__,"numpy":np.__version__,"origins":origin,"sparse_control":int(sp.sum()),
          "registered":{n:bool(_imp.is_builtin(n)) for n in names}}
def examine(action):
    try:
        value=action()
    except ImportError as exc:
        return {"status":"blocked","kind":type(exc).__name__,"module":exc.name,"message":str(exc),
                "frames":[[f.filename,f.lineno] for f in traceback.extract_tb(exc.__traceback__)[-4:]]}
    return {"status":"pass","value":value}
def direct_milp():
    from scipy.optimize._milp import milp
    assert callable(milp)
    return "real implementation imported"
def direct_constraint():
    from scipy.optimize._constraints import LinearConstraint
    c=LinearConstraint([[2.,3.]],1.,8.)
    got=[a.tolist() for a in c.residual([1.,1.])]
    assert got==[[4.],[3.]]
    return got
def direct_elementwise():
    from scipy.optimize.elementwise import find_root
    import numpy as np
    target=np.array([9.,16.])
    r=find_root(lambda x,y:x*x-y,(np.array([1.,2.]),np.array([5.,6.])),args=(target,))
    assert np.all(r.success) and np.max(np.abs(r.x-np.array([3.,4.])))<=1e-12
    return r.x.tolist()
observed.update(milp=examine(direct_milp),linear_constraint=examine(direct_constraint),
                elementwise_find_root=examine(direct_elementwise))
print(json.dumps(observed,sort_keys=True,separators=(",",":"),allow_nan=False))
