"""Analytic bounded minimizer tests; no interpolation or CVXPY claim."""
import json
import math

def check(minimize):
    r = minimize(lambda x,c: (x-c)**2+2, bounds=(-2,4), args=(1.125,), method="Bounded",
                 options={"xatol":1e-10})
    assert r.success and r.status == 0 and abs(r.x-1.125) < 1e-7 and abs(r.fun-2)<1e-12
    e = minimize(lambda x: x, bounds=(2,5), method="bounded", options={"xatol":1e-9})
    assert e.success and 0 <= e.x-2 < 1e-6
    limit = minimize(lambda x: (x-.9)**2, bounds=(0,1), method="bounded", options={"maxiter":2})
    assert not limit.success and limit.status == 1 and limit.nfev == 2
    nan = minimize(lambda x: math.nan, bounds=(0,1), method="bounded")
    assert not nan.success and nan.status == 2 and math.isnan(nan.fun)
    for b in [(3,2),(0,math.inf),(1,)]:
        try:
            minimize(lambda x: x, bounds=b, method="bounded")
        except ValueError:
            pass
        else:
            raise AssertionError("invalid bounds accepted")
    return dict(interior=float(r.x), endpoint=float(e.x), convergence_calls=int(r.nfev),
                capped_status=int(limit.status), nan_status=int(nan.status), invalid_bounds=3)

"""Test genuine public make_interp_spline against an exact manufactured cubic."""
import json
from scipy.interpolate import make_interp_spline

def exact(x):
    return x**3 - 2*x + 1

nodes = [-1., 0., 0.5, 2.]
points = [-1., -0.75, -0.25, 0., 0.25, 0.5, 1., 1.5, 2.]
s = make_interp_spline(nodes, [exact(x) for x in nodes], k=3,
                       bc_type=([(1, 1.)], [(1, 10.)]))
if type(s).__module__ != "scipy.interpolate._bsplines":
    raise ValueError("not the genuine SciPy BSpline")
errors = [max(abs(float(s(x, nu)) - ref(x)) for x in points)
          for nu, ref in enumerate((exact, lambda x: 3*x*x-2, lambda x: 6*x))]
if not all(e <= 2e-12 for e in errors):
    raise ValueError(errors)
from scipy.optimize import minimize_scalar
print(json.dumps({"spline":{"checks":27,"max_error_by_derivative":errors},"bounded":check(minimize_scalar)},sort_keys=True,allow_nan=False))
