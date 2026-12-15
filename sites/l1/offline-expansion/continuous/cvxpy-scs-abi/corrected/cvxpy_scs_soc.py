"""Fixed SCS second-order cone test; no solver fallback."""
import json
import math
import sys
sys.path.insert(0, "/work/project.zip")

def certificate(x, y, t, eq_dual, cone_dual):
    if not all(math.isfinite(a) for a in (x,y,t,eq_dual,cone_dual)):
        raise ValueError("nonfinite result")
    r = math.hypot(x,y)
    error=max(abs(x-3),abs(y-4),abs(t-5),max(0,r-t,-cone_dual),
              abs(3*x+4*y-25),abs(eq_dual+0.2),abs(cone_dual-1),
              abs(cone_dual*(t-r)))
    if error > 1e-5:
        raise ValueError("failed SOC certificate")
    return error

def solve():
    import cvxpy as cp
    import scs
    if cp.__version__ != "1.6.5" or scs.__version__ != "3.3.2":
        raise ValueError("wrong versions")
    if sys.platform != "wasi" or "scs._scs_direct" not in sys.builtin_module_names:
        raise ValueError("expected WASI direct extension")
    x=cp.Variable(2)
    t=cp.Variable()
    e=3*x[0]+4*x[1]==25
    c=cp.norm(x,2)<=t
    p=cp.Problem(cp.Minimize(t),[e,c])
    value=p.solve(solver=cp.SCS,canon_backend=cp.SCIPY_CANON_BACKEND,
                  eps_abs=1e-8,eps_rel=1e-8,max_iters=3000,
                  linear_solver=scs.LinearSolver.QDLDL,verbose=False)
    if p.status!="optimal" or p.solver_stats.solver_name!="SCS":
        raise ValueError("not a successful SCS solve")
    backend=p.solver_stats.extra_stats["info"]["lin_sys_solver"]
    if backend!="sparse-direct-amd-qdldl":
        raise ValueError("unexpected SCS linear solver")
    x,y=map(float,x.value)
    t,eq,cone=map(float,(value,e.dual_value,c.dual_value))
    return dict(x=[x,y],objective=t,equality_dual=eq,cone_dual=cone,
                max_error=certificate(x,y,t,eq,cone),
                iterations=int(p.solver_stats.num_iters),solver="SCS",backend=backend)

if __name__=="__main__":
    print(json.dumps(solve(),sort_keys=True,allow_nan=False))
