import json
import numpy as np
import scipy
from scipy.interpolate import interp1d

assert scipy.__version__ == "1.18.1"
assert interp1d.__module__ == "scipy.interpolate._interpolate"
assert interp1d.__init__.__code__.co_filename.endswith(
    "/python315.zip/scipy/interpolate/_interpolate.py"
)
x = [4.0, -8.0, 12.0, 0.0, -4.0]
y = [[5.0, 1.0, 9.0, 1.0, -7.0], [-6.0, 2.0, -14.0, -2.0, 6.0]]
query = [-8.0, -6.0, -4.0, -2.0, 0.0, 3.0, 4.0, 8.0, 12.0]
strict = interp1d(x, y, axis=1, kind="linear", assume_sorted=False,
                  bounds_error=True)
values = strict(query)
assert values.shape == (2, 9) and values.dtype == np.float64
refused = 0
for adjacent in (np.nextafter(-8.0, -np.inf), np.nextafter(12.0, np.inf)):
    try:
        strict([0.0, adjacent])
    except ValueError:
        refused += 1
    else:
        raise AssertionError("one-ULP outside point in mixed query accepted")
filled = interp1d(x, y, axis=1, kind="linear", assume_sorted=False,
                  bounds_error=False,
                  fill_value=(np.array([-11.0,17.0]), np.array([13.0,-19.0])))
fills = filled([-9.0, -8.0, 12.0, 13.0])
assert fills.shape == (2,4) and fills.dtype == np.float64
print(json.dumps(dict(values=values.tolist(), fills=fills.tolist(),
                     version=scipy.__version__, shape=list(values.shape),
                     dtype=str(values.dtype), boundary_rejects=refused),
                 sort_keys=True, separators=(",", ":")))

