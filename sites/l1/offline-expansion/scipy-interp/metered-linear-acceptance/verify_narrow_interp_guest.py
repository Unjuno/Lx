import json
import numpy as np
import scipy
from scipy.interpolate import interp1d

assert scipy.__version__ == "1.18.1"
assert interp1d.__module__ == "scipy.interpolate._interpolate"
assert interp1d.__init__.__code__.co_filename.endswith(
    "/python315.zip/scipy/interpolate/_interpolate.py"
)
x = [9.0, -7.0, 1.0, -3.0]
y = [12.0, 4.0, 8.0, 0.0]
q = [9.0, -7.0, -5.0, -1.0, 3.0, 7.0, -3.0, 1.0]
model = interp1d(x, y, kind="linear", assume_sorted=False, bounds_error=True)
values = model(q).tolist()
assert values == [12.0, 4.0, 2.0, 4.0, 9.0, 11.0, 0.0, 8.0]
boundary_rejects = 0
for outside in (np.nextafter(-7.0, -np.inf), np.nextafter(9.0, np.inf)):
    try:
        model([outside])
    except ValueError:
        boundary_rejects += 1
    else:
        raise AssertionError("one-ULP out-of-range sample was accepted")
f = interp1d(x, y, kind="linear", assume_sorted=False, bounds_error=False,
             fill_value=(-13.0, 17.0))
fills = f([-8.0, -7.0, 9.0, 10.0]).tolist()
assert fills == [-13.0, 4.0, 12.0, 17.0]
print(json.dumps(dict(version=scipy.__version__, values=values, fills=fills,
                     boundary_rejects=boundary_rejects),
                 sort_keys=True, separators=(",", ":")))

