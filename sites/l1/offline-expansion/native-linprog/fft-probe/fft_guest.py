"""Three fixed double-precision transforms through the real SciPy API."""
import _imp
import json
import numpy as np
import scipy
from scipy.fft import fft, ifft, irfft, rfft
from scipy.fft._duccfft import pyduccfft

COMPLEX7 = ((1, 2), (-3, 0.5), (0.25, -1.5), (2.5, 0), (-1.25, 3), (0.75, -0.5), (-2, -2.25))
REAL8 = (3, -1, 4, 1, -5, 9, -2, 6)
HALF8 = ((2, 0), (0.5, -1), (-2, 1.5), (3, -0.25), (-1.25, 0))
assert scipy.__version__ == "1.18.1"
assert np.__version__ == "2.5.4"
assert pyduccfft.__spec__.origin == "built-in"
assert _imp.is_builtin("scipy.fft._duccfft.pyduccfft") == 1

def pack(z):
    return [[float(v.real), float(v.imag)] for v in z]

kw = {"norm": "backward", "workers": 1}
x = np.array([complex(*z) for z in COMPLEX7], dtype=np.complex128)
y = fft(x, **kw)
rows = [{"id": "c7", "n": 7, "forward": pack(y),
         "inverse": pack(ifft(x, **kw)), "roundtrip": pack(ifft(y, **kw))}]
for n in (8, 7):
    r = np.array(REAL8[:n], dtype=np.float64)
    h = np.array([complex(*z) for z in HALF8[:n//2+1]], dtype=np.complex128)
    t = rfft(r, **kw)
    rows.append({"id": "r"+str(n), "n": n, "forward": pack(t),
                 "inverse": irfft(h, n=n, **kw).tolist(), "roundtrip": irfft(t, n=n, **kw).tolist()})
print(json.dumps({"backend": pyduccfft.__spec__.origin, "numpy": np.__version__,
                  "scipy": scipy.__version__, "norm": "backward", "workers": 1, "rows": rows},
                 allow_nan=False, sort_keys=True, separators=(",", ":")))
