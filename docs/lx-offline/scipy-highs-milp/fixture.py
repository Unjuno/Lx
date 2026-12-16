"""Pinned SciPy HiGHS fixture: run only after native admission."""
import json
import math
import warnings
import scipy
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.optimize._highspy import _core, _highs_options

bounds = Bounds([0., 0.], [math.inf, math.inf])
rows = LinearConstraint([[2., 1.], [1., 2.]], [-math.inf, -math.inf], [4., 4.])
cases = {}
for name, integrality in (("integer", [1, 1]), ("continuous", [0, 0])):
    with warnings.catch_warnings(record=True) as notices:
        result = milp([-3., -2.], integrality=integrality, bounds=bounds,
                      constraints=rows, options={"threads": 1})
    cases[name] = dict(success=bool(result.success), status=int(result.status),
                       x=None if result.x is None else result.x.tolist(),
                       objective=None if result.fun is None else float(result.fun),
                       notices=[str(item.message) for item in notices])
print(json.dumps({"scipy":scipy.__version__,
                  "providers":[_core.__name__, _highs_options.__name__],
                  "cases":cases}, sort_keys=True, allow_nan=False))
