"""Fixed documented SciPy legacy inputs, real standard symmetric eigensolve."""
import _imp
import json
import numpy as np
import scipy
from scipy.linalg import _flapack, eigh
from scipy.sparse import identity

# scipy 1.15.3 scipy/linalg/_decomp.py documented eigh example;
# scipy/linalg/tests/test_decomp.py TestEigh.test_eigh_integer (standard A only).
CASES = (
    ("legacy-doc-4", ((6,3,1,5),(3,0,5,1),(1,5,6,2),(5,1,2,2))),
    ("legacy-integer-2", ((1,2),(2,7))),
)
assert scipy.__version__ == "1.18.1"
assert np.__version__ == "2.5.4"
assert _imp.is_builtin("scipy.linalg._flapack") == 1
assert _flapack.__spec__.origin == "built-in" and callable(_flapack.dsyevr)
rows=[]
for label,a in CASES:
    a=np.array(a)
    w,v=eigh(a)
    rows.append({"id":label,"w":w.tolist(),"v":v.tolist(),"w_dtype":str(w.dtype),"v_dtype":str(v.dtype)})
rejected={}
for label,bad in (
    ("nonsquare",np.ones((1,2))),
    ("sparse_csc",identity(2,format="csc")),
    ("nonfinite",np.array([[1,np.nan],[np.nan,2]])),
):
    try:
        eigh(bad)
    except ValueError as exc:
        rejected[label]={"type":type(exc).__name__,"message":str(exc)}
    else:
        raise AssertionError(label+" was not rejected")
print(json.dumps({"rows":rows,"rejected":rejected,"scipy":scipy.__version__,
                  "numpy":np.__version__,"native_lapack":"built-in",
                  "standard_real_dense":True},allow_nan=False,sort_keys=True,separators=(",",":")))
