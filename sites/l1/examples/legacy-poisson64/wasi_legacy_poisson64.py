"""Legacy finite-difference 64x64 Poisson fixture, without the PyAMG API."""
from hashlib import sha256
import json
from math import sqrt

import numpy as np

SIZE=64
RHS_SHA="82fb9f0845c56c938efe3909e4e60096e7f4da21e886b66edce58893d56a657a"


def legacy_rhs():
    # PyAMG gallery's unscaled FD Poisson A center is 4 and the in-grid
    # axis neighbors have weight -1. For old b=A@ones, each missing
    # exterior neighbor adds one: corners 2, edges 1, interior 0.
    f=np.zeros((SIZE,SIZE),dtype=np.float64)
    f[0,:]+=1
    f[-1,:]+=1
    f[:,0]+=1
    f[:,-1]+=1
    return f


def solve(f):
    if (type(f) is not np.ndarray or f.shape!=(SIZE,SIZE) or f.dtype.kind!="f"
            or not np.isfinite(f).all()):
        raise ValueError("expected a finite 64x64 real right-hand side")
    spacing=SIZE+1
    modes=np.arange(1,spacing)
    angle=modes*(np.pi/spacing)
    vectors=np.sin(np.outer(angle,modes))*sqrt(2/spacing)
    axis_eigen=4*np.sin(angle/2)**2
    eigen=axis_eigen[:,None]+axis_eigen[None,:]
    return vectors@((vectors.T@f@vectors)/eigen)@vectors.T


def apply_five_point(u):
    padded=np.zeros((SIZE+2,SIZE+2),dtype=np.float64)
    padded[1:-1,1:-1]=u
    # Zero is outside the grid. The 64-by-64 boundary rows are *unknowns*,
    # not prescribed zero values, just as in the legacy sparse operator.
    return (4*u-padded[:-2,1:-1]-padded[2:,1:-1]-padded[1:-1,:-2]-padded[1:-1,2:])


def byte_digest(a):
    return sha256(a.astype("<f8",copy=False).tobytes(order="C")).hexdigest()


def specimen():
    f=legacy_rhs()
    actual_sha=byte_digest(f)
    if (actual_sha!=RHS_SHA or f.nbytes!=32768 or np.count_nonzero(f)!=252
            or np.sum(f)!=256 or np.sum(f*f)!=264):
        raise ArithmeticError("legacy RHS bytes or checks changed")
    u=solve(f)
    residual=float(np.linalg.norm(apply_five_point(u)-f)/np.linalg.norm(f))
    maximum=float(np.max(np.abs(u-1)))
    if not (np.isfinite(u).all() and residual<1e-9 and maximum<1e-7):
        raise ArithmeticError("legacy residual or solution-error gate failed")
    return {"shape":[SIZE,SIZE],"unknowns":SIZE*SIZE,"rhs_bytes":f.nbytes,
            "rhs_sha256":actual_sha,"rhs_nonzeros":int(np.count_nonzero(f)),
            "rhs_sum":int(np.sum(f)),"rhs_squared_norm":int(np.sum(f*f)),
            "solution_sha256":byte_digest(u),"relative_residual_l2":residual,
            "max_solution_error":maximum,"pyamg_ran":False,"numpy_version":np.__version__}


if __name__=="__main__":
    print(json.dumps(specimen(),sort_keys=True,separators=(",",":"),allow_nan=False))
