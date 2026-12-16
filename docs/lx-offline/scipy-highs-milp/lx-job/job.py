"""Fixed LX job source for bounded sparse LP/MILP; inputs are data, not code."""
import hashlib
import json
import math
from pathlib import Path

SCHEMA = "lx.highs.sparse.v1"
MAX_BYTES = 32768
MAX_COLS = 64
MAX_ROWS = 64
MAX_NNZ = 512
MAX_ABS = 100000
TARGET_SCIPY = "1.18.1"
NATIVE = ["scipy.optimize._highspy._core", "scipy.optimize._highspy._highs_options"]


def guard(ok, why):
    if not ok:
        raise ValueError(why)


def unique(items):
    out = {}
    for k, v in items:
        guard(k not in out, "duplicate_key")
        out[k] = v
    return out


def bad_constant(_):
    raise ValueError("nonfinite_json")


def shape(obj, keys):
    return type(obj) is dict and set(obj) == set(keys.split())


def integer(x, limit=MAX_ABS):
    return type(x) is int and abs(x) <= limit


def load_model(raw):
    guard(0 < len(raw) <= MAX_BYTES, "input_size")
    model = json.loads(raw.decode("utf-8"), object_pairs_hook=unique,
                       parse_constant=bad_constant)
    guard(shape(model, "schema objective lower upper integrality rows entries"), "input_schema")
    guard(model["schema"] == SCHEMA, "input_version")
    c, lo, hi, integrality, rows, entries = (
        model[k] for k in ("objective", "lower", "upper", "integrality", "rows", "entries"))
    guard(all(type(v) is list for v in (c, lo, hi, integrality, rows, entries)), "input_array")
    n, m = len(c), len(rows)
    guard(1 <= n <= MAX_COLS and 1 <= m <= MAX_ROWS and len(entries) <= MAX_NNZ, "matrix_shape")
    guard(n == len(lo) == len(hi) == len(integrality), "column_shape")
    guard(all(integer(x) for v in (c, lo, hi) for x in v), "numeric_bounds")
    guard(all(a <= b for a,b in zip(lo,hi)), "variable_bound_order")
    guard(all(type(x) is int and x in (0, 1) for x in integrality), "integrality")
    for row in rows:
        guard(type(row) is list and len(row) == 2, "row_shape")
        a, b = row
        guard((a is None or integer(a)) and (b is None or integer(b)) and
              (a is not None or b is not None) and (a is None or b is None or a <= b), "row_bound")
    prior = (-1, -1)
    touched = set()
    for elt in entries:
        guard(type(elt) is list and len(elt)==3, "entry_shape")
        i, j, value = elt
        guard(integer(i) and integer(j) and 0 <= i < m and 0 <= j < n, "entry_index")
        guard(integer(value) and value != 0, "entry_value")
        guard(prior < (i,j), "entry_duplicate_or_unsorted")
        prior = i,j
        touched.add(i)
    guard(len(touched) == m, "empty_constraint")
    return model


def solve(raw, model, *, wanted=TARGET_SCIPY):
    import warnings
    import numpy as np
    import scipy
    from scipy.optimize import Bounds, LinearConstraint, milp
    from scipy.optimize._highspy import _core, _highs_options
    from scipy.sparse import csc_array

    providers = [_core.__name__, _highs_options.__name__]
    guard(scipy.__version__ == wanted and providers == NATIVE, "unsupported_highs_profile")
    rows, columns, coefficients = zip(*model["entries"])
    A = csc_array((np.asarray(coefficients,dtype=float), (rows,columns)),
                  shape=(len(model["rows"]), len(model["objective"])))
    low = [float("-inf") if a is None else a for a,_ in model["rows"]]
    up = [float("inf") if b is None else b for _,b in model["rows"]]
    options = {"threads": 1, "presolve": True}
    if any(model["integrality"]):
        options["mip_rel_gap"] = 0.0
    with warnings.catch_warnings(record=True) as notes:
        result = milp(model["objective"], integrality=model["integrality"],
                      bounds=Bounds(model["lower"], model["upper"]),
                      constraints=LinearConstraint(A, low, up), options=options)
    guard(all("Unrecognized options detected" in str(n.message) and "threads" in str(n.message)
              for n in notes), "unexpected_solver_warning")
    status = int(result.status)
    guard(status in (0, 1, 2, 3, 4) and bool(result.success)==(status==0), "unexpected_solver_status")
    solution = result.x.tolist() if status==0 and result.x is not None else None
    objective = float(result.fun) if status==0 and result.fun is not None else None
    if status==0:
        guard(solution is not None and len(solution)==A.shape[1] and
              all(map(math.isfinite, solution)) and objective is not None and math.isfinite(objective),
              "invalid_optimal_output")
    return {"schema":"lx.highs.result.v1", "problem_sha256":hashlib.sha256(raw).hexdigest(),
            "backend":"scipy.optimize.milp", "native":providers, "scipy":scipy.__version__,
            "shape":list(A.shape), "nnz":int(A.nnz), "status":status,
            "x":solution, "objective":objective}


def main():
    try:
        with Path("/work/dataset.bin").open("rb") as f:
            raw = f.read(MAX_BYTES+1)
        model = load_model(raw)
    except (ValueError, UnicodeError, RecursionError, OSError):
        print('{"error":"invalid_sparse_problem","schema":"lx.highs.error.v1"}')
        return 2
    try:
        result = solve(raw,model)
        rendered = json.dumps(result, allow_nan=False, separators=(",",":"), sort_keys=True)
        guard(len(rendered.encode("utf-8")) <= 3500, "stdout_budget")
    except (ImportError, ValueError, OSError):
        print('{"error":"verified_highs_profile_unavailable","schema":"lx.highs.error.v1"}')
        return 3
    print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
