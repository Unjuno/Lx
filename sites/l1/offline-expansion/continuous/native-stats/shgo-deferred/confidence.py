"""One synthetic exact analytic Student-t confidence interval, actual SciPy API."""
import json
import math
import sys
import traceback


def say(value):
    print(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False), flush=True)


X = [1., 3., 7., 9.]
center = 5.0
# Student-t df=3 with q=t/sqrt(3)=1/2 has central mass 2/pi*(atan(1/2)+2/5).
# Here the centered sum of squares is 40, so SE^2=40/12 and t*SE=sqrt(10)/2.
confidence = (2/math.pi)*(math.atan(0.5) + 0.4)
expected_standard_error = math.sqrt(10/3)
half_width = math.sqrt(10)/2
reference = [center - half_width, center + half_width]
say({"phase": "start", "fixture": "student3-half-slope-central-v2", "input": X,
     "confidence": confidence, "df": 3, "expected_interval": reference})
try:
    import scipy
    from scipy.stats import sem, t
    se = float(sem(X))
    interval = [float(x) for x in t.interval(confidence, df=3, loc=center, scale=se)]
    critical = float(t.ppf((1 + confidence) / 2, df=3))
    err = max(abs(a - b) for a, b in zip(interval, reference))
    if abs(se - expected_standard_error) > 5e-14 or err > 5e-12 or abs(critical - math.sqrt(3)/2) > 5e-12:
        raise AssertionError(f"invalid results: sem={se!r}, interval={interval!r}, critical={critical!r}")
except Exception as exc:
    frames = [[x.filename, x.lineno, x.name] for x in traceback.extract_tb(exc.__traceback__, limit=-6)]
    say({"phase": "terminal", "status": "blocked", "class": type(exc).__name__,
         "message": str(exc)[:350], "missing_name": getattr(exc, "name", None), "frames": frames})
    sys.exit(1)
say({"phase": "terminal", "status": "pass", "scipy_version": scipy.__version__,
     "sem_api": sem.__module__, "distribution_api": type(t).__module__,
     "sem": se, "interval": interval, "critical_t": critical, "max_abs_interval_error": err,
     "independent_sem": expected_standard_error, "independent_critical_t": math.sqrt(3)/2})
