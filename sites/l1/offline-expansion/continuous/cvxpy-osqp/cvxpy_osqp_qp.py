"""Bounded CVXPY + OSQP regression. No solver, model, or import fallback."""
import json
import math


def certify(x, y, value, multiplier, tolerance=1e-6):
    if not all(math.isfinite(v) for v in (x, y, value, multiplier)):
        raise ValueError("nonfinite")
    slack = 8 - 2*x - y
    if min(x, y, slack, multiplier) < -tolerance:
        raise ValueError("infeasible")
    # f(x,y)-5 = (x-2)^2 + (y-4)^2 + 2*(8-2*x-y).
    # All terms are nonnegative on the feasible triangle; equality is unique.
    actual = (x-4)**2 + (y-5)**2
    if max(abs(value-actual), abs(actual-5), abs(x-2), abs(y-4),
           abs(multiplier-2), abs(multiplier*slack)) > tolerance:
        raise ValueError("certificate mismatch")


def solve():
    import cvxpy as cp
    import numpy as np
    import osqp

    x = cp.Variable(2)
    budget = 2*x[0] + x[1] <= 8
    problem = cp.Problem(cp.Minimize(cp.sum_squares(x - np.array([4., 5.]))),
                         [x >= 0, budget])
    value = problem.solve(solver=cp.OSQP, eps_abs=1e-8, eps_rel=1e-8,
                          max_iter=1000, verbose=False)
    if problem.status != "optimal" or problem.solver_stats.solver_name != "OSQP":
        raise ValueError("non-optimal or wrong solver")
    a, b = map(float, x.value)
    dual = float(budget.dual_value)
    certify(a, b, float(value), dual)
    return dict(x=[a, b], value=float(value), dual=dual, status=problem.status,
                cvxpy=cp.__version__, osqp=osqp.__version__)


if __name__ == "__main__":
    print(json.dumps(solve(), sort_keys=True, allow_nan=False))
