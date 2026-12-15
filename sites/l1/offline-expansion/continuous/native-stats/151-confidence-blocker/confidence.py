"""One synthetic exact analytic Student-t confidence interval, actual SciPy API."""
import json
import math
import sys
import traceback


def say(value):
    print(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False), flush=True)


X = [-3., -1., 2., 4.]
center = 0.5
# Student-t df=3: P(|T|<=sqrt(3)) = 2/pi*(atan(1)+1/2)
# = 1/2 + 1/pi. The sample centered sum of squares is 29 and SE^2=29/12.
confidence = 0.5 + 1/math.pi
expected_standard_error = math.sqrt(29/12)
half_width = math.sqrt(29)/2
reference = [center - half_width, center + half_width]
say({"phase": "start", "fixture": "student3-closed-form-central-v1", "input": X,
     "confidence": confidence, "df": 3, "expected_interval": reference})
try:
    import scipy
    from scipy.stats import sem, t
    se = float(sem(X))
    interval = [float(x) for x in t.interval(confidence, df=3, loc=center, scale=se)]
    critical = float(t.ppf((1 + confidence) / 2, df=3))
    err = max(abs(a - b) for a, b in zip(interval, reference))
    if abs(se - expected_standard_error) > 5e-14 or err > 5e-12 or abs(critical - math.sqrt(3)) > 5e-12:
        raise AssertionError(f"invalid results: sem={se!r}, interval={interval!r}, critical={critical!r}")
except Exception as exc:
    frames = [[x.filename, x.lineno, x.name] for x in traceback.extract_tb(exc.__traceback__, limit=-6)]
    say({"phase": "terminal", "status": "blocked", "class": type(exc).__name__,
         "message": str(exc)[:350], "missing_name": getattr(exc, "name", None), "frames": frames})
    sys.exit(1)
say({"phase": "terminal", "status": "pass", "scipy_version": scipy.__version__,
     "sem_api": sem.__module__, "distribution_api": type(t).__module__,
     "sem": se, "interval": interval, "critical_t": critical, "max_abs_interval_error": err,
     "independent_sem": expected_standard_error, "independent_critical_t": math.sqrt(3)})
