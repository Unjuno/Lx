"""Distinct real 2x2 PSD test; requires the separate LAPACK-enabled profile."""
import json
import math
import sys
sys.path.insert(0,"/work/project.zip")
TOL=1e-6

def certificate(x,d,l,val):
    v=[*x[0],*x[1],*d[0],*d[1],l,val]
    if not all(map(math.isfinite,v)):raise ValueError("nonfinite")
    def mineig(m):
        return (m[0][0]+m[1][1]-math.hypot(m[0][0]-m[1][1],2*m[0][1]))/2
    X=((1,1),(1,1));D=((1,-1),(-1,1))
    err=max(abs(val-2),abs(val-x[0][0]-x[1][1]),abs(l+2),
            max(0.,-mineig(x),-mineig(d)),abs(x[0][1]-x[1][0]),abs(d[0][1]-d[1][0]),
            abs(sum(x[i][j]*d[j][i] for i in range(2) for j in range(2))),
            *(abs(x[i][j]-X[i][j]) for i in range(2) for j in range(2)),
            *(abs(d[i][j]-D[i][j]) for i in range(2) for j in range(2)))
    if err>TOL:raise ValueError("independent SDP certificate failed")
    return err

def solve():
    import cvxpy as cp
    import scs
    if (sys.platform!="wasi" or cp.__version__!="1.6.5" or scs.__version__!="3.3.2"
            or "scs._scs_direct" not in sys.builtin_module_names):
        raise ValueError("wrong runtime")
    X=cp.Variable((2,2),symmetric=True)
    psd=X >> 0
    eq=X[0,1]==1
    problem=cp.Problem(cp.Minimize(cp.trace(X)),[psd,eq])
    opts=dict(solver=cp.SCS,canon_backend=cp.SCIPY_CANON_BACKEND)
    data,_,_=problem.get_problem_data(**opts)
    dims=data["dims"]
    cones=dict(psd=list(dims.psd),soc=list(dims.soc),exp=dims.exp,
               zero=dims.zero,nonneg=dims.nonneg,p3d=list(dims.p3d))
    if cones!=dict(psd=[2],soc=[],exp=0,zero=1,nonneg=0,p3d=[]):
        raise ValueError("wrong canonical cone dimensions")
    val=problem.solve(**opts,linear_solver=scs.LinearSolver.QDLDL,
                      eps_abs=1e-9,eps_rel=1e-9,max_iters=2000,
                      acceleration_lookback=0,verbose=False)
    stats=problem.solver_stats
    if problem.status!="optimal" or stats.solver_name!="SCS":
        raise ValueError("solver did not return optimal")
    backend=stats.extra_stats["info"]["lin_sys_solver"]
    if backend!="sparse-direct-amd-qdldl":raise ValueError("wrong native backend")
    x,d=X.value.tolist(),psd.dual_value.tolist()
    l,val=float(eq.dual_value),float(val)
    return dict(primal=x,psd_dual=d,eq_dual=l,value=val,cones=cones,status=problem.status,
                solver=stats.solver_name,backend=backend,iterations=int(stats.num_iters),
                max_error=certificate(x,d,l,val))

if __name__=="__main__":
    try:
        print(json.dumps(solve(),sort_keys=True,allow_nan=False))
    except Exception as e:
        print(json.dumps(dict(error=type(e).__name__,message=str(e)[:400])),file=sys.stderr)
        raise SystemExit(1) from None
