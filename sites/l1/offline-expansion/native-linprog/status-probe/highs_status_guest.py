"""Three fixed problems to qualify genuine SciPy HiGHS model statuses."""
import _imp
import json
import scipy
from scipy.optimize import linprog
from scipy.optimize._highspy import _core, _highs_options

CASES = (
    ("optimal", (-2, -1), ((1, 1), (3, 1)), (4, 6)),
    ("infeasible", (1,), ((1,), (-1,)), (1, -2)),
    ("unbounded", (-1,), ((-1,),), (-1,)),
)
assert scipy.__version__ == "1.18.1"
assert _core.__spec__.origin == _highs_options.__spec__.origin == "built-in"
assert _imp.is_builtin("scipy.optimize._highspy._core") == 1
assert _imp.is_builtin("scipy.optimize._highspy._highs_options") == 1

def numbers(values):
    return None if values is None else [float(x) for x in values]

rows = []
for name, c, a, b in CASES:
    r = linprog(c, A_ub=a, b_ub=b, bounds=(0, None), method="highs")
    rows.append({"case":name, "status":int(r.status), "success":bool(r.success),
                 "x":numbers(r.x), "fun":None if r.fun is None else float(r.fun),
                 "slack":numbers(r.slack), "message":str(r.message)})
print(json.dumps({"scipy":scipy.__version__, "backends":["built-in", "built-in"],
                  "method":"highs", "rows":rows}, sort_keys=True,
                 separators=(",", ":"), allow_nan=False))
