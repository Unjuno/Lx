"""Distinct SCS exponential-cone workload; bounded no-fallback fixture."""
import json
import math
import sys

sys.path.insert(0, "/work/project.zip")

def check(x,y,u,v,f,lam,du,dv):
    vals=(x,y,u,v,f,lam,*du,*dv)
    if len(du)!=3 or len(dv)!=3 or not all(math.isfinite(z) for z in vals):
        raise ValueError("invalid result")
    h=math.log(2)
    qu,qv=math.exp(x),math.exp(y)
    exact=(-2,2*(h-1),1)
    error=max(abs(x-h),abs(y-h),abs(u-2),abs(v-2),abs(f-4),abs(lam+2),
              abs(x+y-2*h),abs(f-u-v),max(0,qu-u,qv-v),
              *(abs(k-z) for q in (du,dv) for k,z in zip(q,exact)),
              abs(du[0]*x+du[1]+du[2]*u),abs(dv[0]*y+dv[1]+dv[2]*v))
    if error>1e-5: raise ValueError("exponential-cone certificate")
    return error

def solve():
    import cvxpy as cp
    import scs
    if cp.__version__!="1.6.5" or scs.__version__!="3.3.2" or sys.platform!="wasi":
        raise ValueError("unexpected runtime")
    if "scs._scs_direct" not in sys.builtin_module_names:
        raise ValueError("expected static direct extension")
    x,y,u,v=(cp.Variable() for _ in range(4))
    eq=x+y==2*math.log(2)
    c1,c2=cp.ExpCone(x,1,u),cp.ExpCone(y,1,v)
    p=cp.Problem(cp.Minimize(u+v),[eq,c1,c2])
    opts=dict(solver=cp.SCS,canon_backend=cp.SCIPY_CANON_BACKEND)
    data,_,_=p.get_problem_data(**opts)
    dims=data["dims"]
    counts=dict(exp=dims.exp,soc=list(dims.soc),psd=list(dims.psd),
                zero=dims.zero,nonneg=dims.nonneg,p3d=list(dims.p3d))
    if counts!=dict(exp=2,soc=[],psd=[],zero=1,nonneg=0,p3d=[]):
        raise ValueError("unexpected conic dimensions")
    f=p.solve(**opts,linear_solver=scs.LinearSolver.QDLDL,
              eps_abs=1e-8,eps_rel=1e-8,max_iters=3000,verbose=False)
    stats=p.solver_stats
    backend=stats.extra_stats["info"]["lin_sys_solver"]
    if p.status!="optimal" or stats.solver_name!="SCS" or backend!="sparse-direct-amd-qdldl":
        raise ValueError("unexpected status or backend")
    x,y,u,v,f,lam=map(float,(x.value,y.value,u.value,v.value,f,eq.dual_value))
    du,dv=[float(t) for t in c1.dual_value],[float(t) for t in c2.dual_value]
    return dict(x=x,y=y,u=u,v=v,value=f,equality_dual=lam,cone_duals=[du,dv],
                cones=counts,backend=backend,solver=stats.solver_name,status=p.status,
                iterations=int(stats.num_iters),max_error=check(x,y,u,v,f,lam,du,dv))

if __name__=="__main__":
    try:
        print(json.dumps(solve(),sort_keys=True,allow_nan=False))
    except Exception as err:
        print(json.dumps({"error":type(err).__name__,"message":str(err)[:400]}),file=sys.stderr)
        raise SystemExit(1) from None
