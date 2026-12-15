"""One distinct Student-t smoke case and original public object identity checks."""
import json
import math
import sys
import traceback


def say(value):
    print(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False), flush=True)


X = [0., 1., 3., 4.]
center = 2.0
# Student t, df=3: setting q=t/sqrt(3)=2 gives central mass
# 2/pi*(atan(q)+q/(1+q*q)). This sample's centered squared sum is 10.
# Therefore SEM^2=10/12 and (2*sqrt(3))*SEM=sqrt(10).
coverage = (2/math.pi)*(math.atan(2) + 0.4)
oracle = [center-math.sqrt(10), center+math.sqrt(10)]
say({"phase":"start","fixture":"student3-double-slope-v3","input":X,"df":3,
     "confidence":coverage,"oracle":oracle})
try:
    import scipy
    from scipy import stats
    from scipy.stats import sem, t
    from scipy.stats._stats_py import sem as original_sem
    from scipy.stats._continuous_distns import t as original_t
    identities = {"sem": sem is original_sem, "t": t is original_t}
    if not all(identities.values()) or stats.__all__ != ("sem", "t"):
        raise AssertionError(f"facade does not expose the declared genuine API: {identities!r}")
    if hasattr(stats,"fit") or hasattr(stats,"gmean"):
        raise AssertionError("facade exposes unrelated statistics API")
    standard_error = float(sem(X))
    interval = [float(v) for v in t.interval(coverage, 3, loc=center, scale=standard_error)]
    critical = float(t.ppf((1+coverage)/2, 3))
    max_error = max(abs(a-b) for a,b in zip(interval,oracle))
    if max_error > 5e-12 or abs(standard_error-math.sqrt(10/12)) > 5e-14 or abs(critical-2*math.sqrt(3)) > 5e-12:
        raise AssertionError(f"interval={interval!r}, sem={standard_error!r}, t={critical!r}")
except Exception as e:
    say({"phase":"terminal","status":"blocked","class":type(e).__name__,"message":str(e)[:350],
         "missing_name":getattr(e,"name",None),
         "frames":[[k.filename,k.lineno,k.name] for k in traceback.extract_tb(e.__traceback__,limit=-6)]})
    sys.exit(1)
say({"phase":"terminal","status":"pass","scipy_version":scipy.__version__,"same_public_objects":identities,
     "sem":standard_error,"interval":interval,"critical_t":critical,"max_abs_interval_error":max_error})
