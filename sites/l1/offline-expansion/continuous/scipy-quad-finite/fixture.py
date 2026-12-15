import json
import math
import scipy
from scipy.integrate import quad


def collect(fn, low, high, **options):
    result = quad(fn, low, high, full_output=1, epsabs=1e-11, epsrel=1e-11, **options)
    assert len(result) == 3, result[3:]
    value, error, info = result
    out = dict(value=float(value), estimate=float(error), neval=int(info["neval"]))
    if "pts" in info:
        out["points"] = info["pts"].tolist()
    return out


print(json.dumps(dict(
    scipy=scipy.__version__,
    gaussian=collect(lambda x: math.exp(-x*x), -1.0, 2.0),
    breakpoint=collect(lambda x: abs(x-1/3), -1.0, 2.0, points=[1/3]),
    endpoint=collect(lambda x: 1/math.sqrt(x), 0.0, 1.0),
),sort_keys=True))
