"""Bounded BDF dense-Jacobian probe; compare output with independent analytic references."""
import json
import numpy as np
import scipy
from scipy.integrate import solve_ivp

A = np.array([[-1.0, 49.0], [0.0, -50.0]])
times = np.array([0.0, 0.02, 0.10, 0.50, 1.0])

def rhs(t, y):
    return A @ y

r = solve_ivp(rhs, (0.0, 1.0), [2.0, 1.0], method="BDF", jac=A,
              t_eval=times, rtol=2e-6, atol=2e-9)
print(json.dumps(dict(scipy=scipy.__version__, method="BDF",
                      success=bool(r.success), status=int(r.status),
                      nfev=int(r.nfev), njev=int(r.njev), nlu=int(r.nlu),
                      times=r.t.tolist(), state=r.y.tolist()),
                 sort_keys=True, allow_nan=False))
