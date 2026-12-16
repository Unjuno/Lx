"""Frozen sparse capacitated transport LP and MILP via SciPy HiGHS."""
import json
import warnings
import numpy as np
import scipy
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.optimize._highspy import _core, _highs_options
from scipy.sparse import csc_array

MODEL = {
 'supply': [7,7,13,5,7,5,5,4,9,3,7,4],
 'demand': [2,5,5,4,4,7,3,8,5,6,4,7,2,6,4,4],
 'lanes': [
  [0,0,7,7],
  [0,1,6,10],
  [0,5,1,7],
  [0,7,5,11],
  [0,10,5,11],
  [0,12,7,8],
  [1,1,7,11],
  [1,2,6,14],
  [1,8,5,17],
  [1,11,5,17],
  [1,13,7,12],
  [2,2,7,15],
  [2,3,6,11],
  [2,7,3,6],
  [2,9,5,18],
  [2,12,5,16],
  [2,14,7,9],
  [3,3,7,12],
  [3,4,6,15],
  [3,10,5,17],
  [3,13,5,17],
  [3,15,7,13],
  [4,4,7,16],
  [4,5,6,12],
  [4,9,2,15],
  [4,11,5,18],
  [4,14,5,16],
  [5,5,7,8],
  [5,6,6,11],
  [5,12,5,12],
  [5,15,5,12],
  [6,0,5,11],
  [6,6,7,12],
  [6,7,6,8],
  [6,11,1,12],
  [6,13,5,18],
  [7,1,5,17],
  [7,7,7,9],
  [7,8,6,12],
  [7,14,5,12],
  [8,2,5,18],
  [8,8,7,13],
  [8,9,6,16],
  [8,13,3,11],
  [8,15,5,18],
  [9,0,5,17],
  [9,3,5,17],
  [9,9,7,17],
  [9,10,6,13],
  [10,1,5,13],
  [10,4,5,18],
  [10,10,7,9],
  [10,11,6,12],
  [10,15,2,8],
  [11,2,5,19],
  [11,5,5,12],
  [11,11,7,13],
 ],
}

supply, demand, lanes = (MODEL[k] for k in ("supply", "demand", "lanes"))
m, n, cols = len(supply), len(demand), len(lanes)
rows = np.array([i for i, _, _, _ in lanes] + [m + j for _, j, _, _ in lanes], dtype=np.int32)
indices = np.tile(np.arange(cols, dtype=np.int32), 2)
A = csc_array((np.ones(2 * cols), (rows, indices)), shape=(m + n, cols))
rhs = np.array(supply + demand, dtype=np.float64)
def solve(discrete):
    options = {"threads": 1, "presolve": True}
    if discrete:
        options["mip_rel_gap"] = 0.0
    with warnings.catch_warnings(record=True) as notices:
        r = milp([c for _, _, _, c in lanes], integrality=np.full(cols, discrete, dtype=np.uint8),
                 bounds=Bounds(np.zeros(cols), [cap for _, _, cap, _ in lanes]),
                 constraints=LinearConstraint(A, rhs, rhs), options=options)
    return {
        "status": int(r.status), "success": bool(r.success),
        "objective": None if r.fun is None else float(r.fun),
        "x": None if r.x is None else r.x.tolist(),
        "notices": [str(note.message) for note in notices],
    }


print(json.dumps({
    "scipy": scipy.__version__, "native": [_core.__name__, _highs_options.__name__],
    "shape": list(A.shape), "nnz": A.nnz, "format": A.format,
    "cases": {"continuous_lp": solve(0), "integer_milp": solve(1)},
}, sort_keys=True, allow_nan=False))
