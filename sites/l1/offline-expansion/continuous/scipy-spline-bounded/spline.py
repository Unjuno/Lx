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
print(json.dumps({"checks": 27, "max_error_by_derivative": errors}))
