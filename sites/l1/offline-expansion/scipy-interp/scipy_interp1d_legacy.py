"""Actual SciPy interp1d on the earlier LX linear-boundary fixture."""
import json
import math
import sys

import numpy as np
import scipy
from scipy.interpolate import interp1d


def run_case(f):
    x,y,q=(np.asarray(f[k],dtype=np.float64) for k in ("x","y","q"))
    if (x.ndim!=1 or y.shape!=x.shape or q.ndim!=1 or not 2<=len(x)<=64
            or not 1<=len(q)<=128):
        raise ValueError("bounded one-dimensional interpolation")
    if not all(np.isfinite(item).all() for item in (x,y,q)):
        raise ValueError("finite coordinates and samples required")
    if not (np.diff(x)>0).all():
        raise ValueError("strictly increasing knots required")
    low=math.nextafter(float(x[0]),-math.inf)
    high=math.nextafter(float(x[-1]),math.inf)
    strict=interp1d(x,y,kind="linear",assume_sorted=True,bounds_error=True)
    val=strict(q).tolist()
    rejected=[]
    for label,trial in (("lower",[low]),("upper",[high]),
                        ("mixed_lower",[x[0],low,x[-1]]),("mixed_upper",[x[-1],high])):
        try:
            strict(trial)
        except ValueError:
            rejected.append(label)
        else:
            raise AssertionError("outside-domain input unexpectedly accepted")
    lower,upper=float(f["fill_low"]),float(f["fill_high"])
    if not math.isfinite(lower) or not math.isfinite(upper):
        raise ValueError("finite fill values required")
    filled=interp1d(x,y,kind="linear",assume_sorted=True,bounds_error=False,fill_value=(lower,upper))
    return {"in_range":val,"low_ulp":low,"high_ulp":high,"boundary_rejections":rejected,
            "asymmetric_fill":filled([high,x[0],low,x[-1]]).tolist()}


def main():
    raw=sys.stdin.buffer.read(4097)
    if len(raw)>4096:
        raise ValueError("input byte cap")
    r=run_case(json.loads(raw))
    r["package"]={"scipy":scipy.__version__,"numpy":np.__version__}
    r["platform"]=sys.platform
    print(json.dumps(r,sort_keys=True,separators=(",",":")),end="")


if __name__=="__main__":
    main()
