"""Fixed public OSQP Python API fixture; not a CVXPY probe."""
import json
import math
import sys


def check(x, y, value):
    # f=(x0+2)^2+2(x1-2)^2+3(x2-3)^2, sum(x)=4 and 0<=x<=10.
    # f - 26/5 = sum_i (i+1)*(x_i-x*_i)^2 + (32/5)*x0 for feasible x.
    if len(x) != 3 or len(y) != 4 or not all(math.isfinite(v) for v in [*x,*y,value]):
        raise ValueError("invalid solution")
    target = (-2., 2., 3.)
    expected = (0., 7/5, 13/5)
    dual = (12/5, -32/5, 0., 0.)
    residuals = [
        abs(sum(x)-4), max(0.,-min(x),max(x)-10),
        abs(value-26/5), abs(value-sum((i+1)*(x[i]-target[i])**2 for i in range(3))),
        *(abs(a-b) for a,b in zip(x,expected)), *(abs(a-b) for a,b in zip(y,dual)),
        *(abs(2*(i+1)*(x[i]-target[i]) + y[0] + y[i+1]) for i in range(3)),
        *(abs(x[i]*y[i+1]) for i in range(3)),
    ]
    if max(residuals) > 1e-6:
        raise ValueError("failed quadratic certificate")
    return max(residuals)


def solve():
    import numpy as np
    import scipy.sparse as spa
    import osqp
    if osqp.__version__ != "1.0.4" or "osqp.ext_builtin" not in sys.builtin_module_names:
        raise ValueError("expected pinned module and static extension")
    model = osqp.OSQP(algebra="builtin")
    model.setup(P=spa.csc_matrix(np.diag([2.,4.,6.])), q=np.array([4.,-8.,-18.]),
                A=spa.csc_matrix(np.vstack([np.ones(3), np.eye(3)])),
                l=np.array([4.,0.,0.,0.]), u=np.array([4.,10.,10.,10.]),
                verbose=False, eps_abs=1e-9, eps_rel=1e-9, max_iter=1000)
    r = model.solve(raise_error=True)
    if r.info.status_val != osqp.SolverStatus.OSQP_SOLVED:
        raise ValueError("not solved")
    x, y = r.x.tolist(), r.y.tolist()
    value = float(r.info.obj_val) + 39
    return dict(osqp=osqp.__version__, backend=model.algebra, iterations=int(r.info.iter),
                x=x, dual=y, value=value, max_error=check(x,y,value))


if __name__ == "__main__":
    print(json.dumps(solve(), allow_nan=False, sort_keys=True))
