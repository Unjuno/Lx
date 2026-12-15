"""Fixed real CVXPY/OSQP test on LX with the upstream SCIPY canonicalizer."""
import json
import math
import sys

sys.path.insert(0, "/work/project.zip")
phase = "entry"


def certificate(x, y, f, mu):
    if not all(math.isfinite(v) for v in (x,y,f,mu)):
        raise ValueError("nonfinite")
    slack = 8 - 2*x - y
    actual = (x-4)**2 + (y-5)**2
    # On the feasible set, f-5=(x-2)^2+(y-4)^2+2*slack >= 0.
    error = max(abs(x-2), abs(y-4), abs(f-5), abs(actual-f),
                abs(2*(x-4)+2*mu), abs(2*(y-5)+mu),
                max(0.,-x,-y,-slack,-mu), abs(mu-2), abs(mu*slack))
    if error > 1e-6:
        raise ValueError("bad primal/dual certificate")
    return error


def solve():
    global phase
    phase = "import cvxpy"
    import cvxpy as cp
    phase = "import and verify solver"
    import numpy as np
    import osqp
    if cp.__version__ != "1.6.5" or osqp.__version__ != "1.0.4":
        raise ValueError("wrong upstream versions")
    if sys.platform != "wasi" or "osqp.ext_builtin" not in sys.builtin_module_names:
        raise ValueError("expected pinned WASI native extension")
    phase = "model construction"
    var = cp.Variable(2)
    budget = 2*var[0]+var[1] <= 8
    problem = cp.Problem(cp.Minimize(cp.sum_squares(var-np.array([4.,5.]))),
                         [var>=0,budget])
    phase = "canonicalization or solve"
    result = problem.solve(solver=cp.OSQP, canon_backend=cp.SCIPY_CANON_BACKEND,
                           eps_abs=1e-8, eps_rel=1e-8, max_iter=1000, verbose=False)
    phase = "result and certificate"
    if problem.status != cp.OPTIMAL or problem.solver_stats.solver_name != "OSQP":
        raise ValueError("unexpected solver or status")
    if "osqp.ext_builtin" not in sys.modules:
        raise ValueError("builtin solver not loaded")
    x,y = map(float,var.value)
    mu, result = float(budget.dual_value), float(result)
    return dict(cvxpy=cp.__version__, osqp=osqp.__version__,
                backend=cp.SCIPY_CANON_BACKEND, solver=problem.solver_stats.solver_name,
                status=problem.status, iterations=int(problem.solver_stats.num_iters),
                x=[x,y], value=result, dual=mu, max_error=certificate(x,y,result,mu))


if __name__ == "__main__":
    try:
        print(json.dumps(solve(), sort_keys=True, allow_nan=False))
    except Exception as error:
        last = []
        trace = error.__traceback__
        while trace:
            code = trace.tb_frame.f_code
            location = code.co_filename.rsplit("/python315.zip/", 1)[-1][-105:]
            last.append([location, code.co_name[:48], trace.tb_lineno])
            trace = trace.tb_next
        message = str(error).encode("utf-8", "backslashreplace")[:450].decode("utf-8", "ignore")
        print(json.dumps({"error": type(error).__name__, "message": message,
                          "phase": phase, "frames": last[-6:]}, ensure_ascii=False),
              file=sys.stderr, flush=True)
        raise SystemExit(1) from None
