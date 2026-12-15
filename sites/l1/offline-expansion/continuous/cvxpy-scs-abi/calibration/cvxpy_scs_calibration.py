"""Deterministic 64-parameter graph-regularized robust conic calibration."""
import json
import math
import sys

N = 64
TOL = 1e-4
target = tuple(((7*i)%23-11)/8 for i in range(N))
weights = tuple(1+i%3 for i in range(N))
optimum = 10*sum(weights)+2*(N-1)


def independently_check_primal(x, t, value):
    if len(x)!=N or any(len(a)!=n for a,n in zip(t,(N,N,N-1))) or len(t)!=3:
        raise ValueError("bad lengths")
    if not all(math.isfinite(z) for z in [*x,*t[0],*t[1],*t[2],value]):
        raise ValueError("nonfinite")
    z=[a-b for a,b in zip(x,target)]
    a=[math.hypot(q+3,4) for q in z]
    b=[math.hypot(q-3,4) for q in z]
    c=[math.hypot(z[i+1]-z[i],2) for i in range(N-1)]
    # Triangle inequality for paired data terms, plus the edge lower bounds.
    direct=sum(w*(p+q) for w,p,q in zip(weights,a,b))+sum(c)
    errors=dict(solution=max(map(abs,z)),objective=abs(value-optimum),
                objective_check=abs(value-direct),equality=abs(math.fsum(z)),
                cone=max(0.,*(u-v for x,y in zip((a,b,c),t) for u,v in zip(x,y))))
    if max(errors.values())>TOL:
        raise ValueError("primal certificate failed")
    return errors


def solve():
    sys.path.insert(0,"/work/project.zip")
    import cvxpy as cp
    import numpy as np
    import scs
    if sys.platform!="wasi" or cp.__version__!="1.6.5" or scs.__version__!="3.3.2":
        raise ValueError("expected pinned WASI runtime")
    if "scs._scs_direct" not in sys.builtin_module_names:
        raise ValueError("expected static solver")
    x=cp.Variable(N)
    z=x-np.array(target)
    a,b,c=cp.Variable(N),cp.Variable(N),cp.Variable(N-1)
    eq=cp.sum(z)==0
    ones=np.ones(N)
    groups=[cp.SOC(a,cp.vstack([z+3,4*ones]),axis=0),
            cp.SOC(b,cp.vstack([z-3,4*ones]),axis=0),
            cp.SOC(c,cp.vstack([z[1:]-z[:-1],2*np.ones(N-1)]),axis=0)]
    p=cp.Problem(cp.Minimize(np.array(weights)@(a+b)+cp.sum(c)),[eq,*groups])
    opts=dict(solver=cp.SCS,canon_backend=cp.SCIPY_CANON_BACKEND)
    data,_,_=p.get_problem_data(**opts)
    dims=data["dims"];shape=list(data["A"].shape)
    if dims.zero!=1 or dims.soc!=[3]*(3*N-1) or any((dims.exp,dims.psd,dims.nonneg,dims.p3d)):
        raise ValueError("wrong cone structure")
    if shape!=[1+3*(3*N-1),4*N-1]:
        raise ValueError("unexpected canonical matrix shape")
    f=p.solve(**opts,linear_solver=scs.LinearSolver.QDLDL,max_iters=1500,
              eps_abs=1e-8,eps_rel=1e-8,verbose=False)
    stats=p.solver_stats
    backend=stats.extra_stats["info"]["lin_sys_solver"]
    if p.status!="optimal" or stats.solver_name!="SCS" or backend!="sparse-direct-amd-qdldl":
        raise ValueError("wrong backend/status")
    errors=independently_check_primal(x.value.tolist(),[a.value.tolist(),b.value.tolist(),c.value.tolist()],float(f))
    dual=float(eq.dual_value)
    signs=(-1,1,0)
    dual_error=max(abs(dual),*(float(np.max(np.abs(con.dual_value[0]-np.array(w))))
                  for con,w in zip(groups,(weights,weights,[1]*(N-1)))),
                  *(float(np.max(np.abs(con.dual_value[1]-np.array([
                    [sign*3*ww/5 for ww in w],
                    [-4*ww/5 if sign else -ww for ww in w]
                  ])))) for con,w,sign in zip(groups,(weights,weights,[1]*(N-1)),signs)))
    if not math.isfinite(dual_error) or dual_error>TOL:
        raise ValueError("dual certificate failed")
    return dict(status=p.status,solver="SCS",backend=backend,
                shape=shape,soc_count=len(dims.soc),equalities=dims.zero,
                iterations=int(stats.num_iters),value=float(f),oracle=optimum,
                errors=errors,dual_error=dual_error)

if __name__=="__main__":
    try:
        print(json.dumps(solve(),sort_keys=True,allow_nan=False))
    except Exception as e:
        print(json.dumps(dict(error=type(e).__name__,message=str(e)[:400])),file=sys.stderr)
        raise SystemExit(1) from None
