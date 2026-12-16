"""New, unexecuted SciPy 1.18.1 probe; not the lost four-case fixture."""
import json
import math
import numpy as np
import scipy
from scipy.integrate import nsum, tanhsinh


def row(result, field):
    error = float(result.error)
    return dict(value=float(getattr(result, field)),
                estimate=error if math.isfinite(error) else str(error),
                status=int(result.status), success=bool(result.success),
                nfev=int(result.nfev))


def telescoping_sixth(x):
    # (1/x)^6 - (1/(x+1))^6, factored to avoid cancellation.
    u, v = 1/x, 1/(x+1)
    u2, v2 = u*u, v*v
    return u*v*(u+v)*(u2*u2+u2*v2+v2*v2)


tests = [
    ("log_gaussian", tanhsinh(lambda x: -800-x*x, -np.inf, np.inf,
                             log=True, rtol=math.log(1e-11)),
     "integral", -800+math.log(math.pi)/2, 2e-10),
]
with np.errstate(divide="ignore"):
    tests.append(("singular_endpoint",
                  tanhsinh(lambda x: 1/(np.sqrt(x)*(1+x)), 0., 1., rtol=1e-11),
                  "integral", math.pi/2, 2e-10))
tests.append(("finite_stride",
              nsum(lambda x: 1/(x*(x+3)), 2., 15., step=3., maxterms=32,
                   tolerances={"rtol": 1e-11}),
              "sum", 5/34, 2e-12))
tests.append(("infinite_tail",
              nsum(telescoping_sixth, 2., np.inf, maxterms=256,
                   tolerances={"rtol": 1e-9}),
              "sum", 1/64, 2e-10))

out = {}
for name, result, field, reference, atol in tests:
    rec = row(result, field)
    value = rec["value"]
    out[name] = rec | dict(reference=reference, atol=atol,
                           passed=rec["status"] == 0 and rec["success"]
                           and rec["nfev"] > 0 and math.isfinite(value)
                           and abs(value-reference) <= atol)
print(json.dumps(dict(scipy=scipy.__version__, cases=out),
                 sort_keys=True, allow_nan=False))
if scipy.__version__ != "1.18.1" or not all(r["passed"] for r in out.values()):
    raise SystemExit(1)
