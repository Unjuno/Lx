"""Independent exact-rational line segments; no SciPy or guest execution."""
from fractions import Fraction
import json

KNOTS = (-8, -4, 0, 4, 12)
ROWS = ((1, -7, 1, 5, 9), (2, 6, -2, -6, -14))
QUERIES = (-8, -6, -4, -2, 0, 3, 4, 8, 12)

def line(y, q):
    for i, (left, right) in enumerate(zip(KNOTS, KNOTS[1:])):
        if left <= q <= right:
            return Fraction(y[i] * (right-q) + y[i+1] * (q-left), right-left)
    raise ValueError("outside closed interval")

expected={
    "boundary_rejects":2,
    "dtype":"float64",
    "fills":[[-11.0, float(ROWS[0][0]), float(ROWS[0][-1]), 13.0],
             [17.0, float(ROWS[1][0]), float(ROWS[1][-1]), -19.0]],
    "shape":[2,9],
    "values":[[float(line(y, q)) for q in QUERIES] for y in ROWS],
    "version":"1.18.1",
}
print(json.dumps(expected,sort_keys=True,separators=(",",":")))

