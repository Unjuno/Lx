import json
import math
import sys
import traceback


def emit(data):
    print(json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False), flush=True)


def statistics_case():
    import scipy
    from scipy.stats import sem, t

    values = [2., 4., 5., 7.]
    se = float(sem(values))
    interval = [float(v) for v in t.interval(.95, df=3, loc=4.5, scale=se)]
    # Previously computed by independent 80-digit Student-density quadrature.
    reference = [1.1876048655821426, 7.812395134417857]
    err = max(abs(a - b) for a, b in zip(interval, reference))
    if not math.isclose(se, math.sqrt(13/12), rel_tol=0, abs_tol=5e-14) or err > 5e-12:
        raise AssertionError(f"confidence interval outside tolerance: {interval!r}, sem={se!r}")
    return {"scipy": scipy.__version__, "api": [sem.__module__, type(t).__module__],
            "input": values, "df": 3, "confidence": .95, "standard_error": se,
            "interval": interval, "reference": reference, "max_abs_error": err}


def integer_case():
    import scipy
    from scipy.optimize import Bounds, LinearConstraint, milp
    from scipy.optimize._highspy import _core

    feasible = sorted((-4*x-3*y, [x,y]) for x in range(5) for y in range(5) if 3*x+2*y <= 7)
    assert feasible[0] == (-10, [1,2]) and feasible[1][0] > -10
    outcome = milp([-4.,-3.], integrality=[1,1], bounds=Bounds([0.,0.],[4.,4.]),
                   constraints=LinearConstraint([[3.,2.]], [0.], [7.]))
    if outcome.status != 0 or not outcome.success:
        raise AssertionError(f"invalid solver status={outcome.status!r}: {outcome.message!r}")
    x = [float(v) for v in outcome.x]
    objective = float(outcome.fun)
    if max(abs(a-b) for a,b in zip(x,feasible[0][1])) > 1e-8 or abs(objective+10) > 1e-8:
        raise AssertionError(f"wrong assignment or objective: {x!r}, {objective!r}")
    gap = float(outcome.mip_gap)
    if not math.isfinite(gap) or gap > 1e-8:
        raise AssertionError(f"invalid MIP gap: {gap!r}")
    return {"scipy": scipy.__version__, "api": milp.__module__, "highs_init": _core.__spec__.origin,
            "x": x, "objective": objective, "oracle": feasible[0], "integrality": [1,1],
            "inequality_lhs": 3*x[0]+2*x[1], "mip_gap": gap, "status_code": int(outcome.status),
            "feasible_integer_points": len(feasible), "continuous_objective_lower_bound": -10.5}


all_ok = True
for name, check in (("stats", statistics_case), ("milp", integer_case)):
    try:
        value = check()
    except Exception as exc:
        all_ok = False
        frames = [[x.filename, x.lineno, x.name] for x in traceback.extract_tb(exc.__traceback__, limit=-4)]
        emit({"case": name, "status": "blocked", "class": type(exc).__name__,
              "message": str(exc)[:350], "missing_name": getattr(exc, "name", None), "frames": frames})
    else:
        emit({"case": name, "status": "pass", "values": value})
sys.exit(0 if all_ok else 1)
