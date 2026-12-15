import json,numpy as np,lxscience as lx
assert lx.__file__.startswith('/work/dependency-')
def _interpolation_boundaries(linear):
    """Piecewise slopes, exact knots, arbitrary query order; never clamp."""
    x = [-2.0, 0.0, 1.0, 4.0]
    y = [6.0, 2.0, -1.0, 5.0]
    q = [4.0, -2.0, -0.5, 0.25, 2.5, 0.0, 1.0]
    want = [5.0, 6.0, 3.0, 1.25, 2.0, 2.0, -1.0]
    if not np.array_equal(linear(x, y, q), want):
        raise AssertionError("piecewise result or endpoint differs")
    low = np.nextafter(x[0], -np.inf)
    high = np.nextafter(x[-1], np.inf)
    for query in ([low], [high], [x[0], low, x[-1]], [x[-1], high]):
        try:
            linear(x, y, query)
        except ValueError:
            pass
        else:
            raise AssertionError("out-of-range query accepted")

_interpolation_boundaries(lx.linear_interp)
print('interp bounds ok')