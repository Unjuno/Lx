"""Reconcile sensor values and neighboring-gradient readings without a dense matrix."""
from math import isfinite

def infer(c):
    import numpy as np
    from scipy.sparse.linalg import lsmr
    from scipy.sparse.linalg._interface import BoundedOperator
    obs,w,g,s=(c[k] for k in ("obs","w","gradient","edge_weight"))
    n=len(obs)
    lam=c["damp"]; cap=c["maxiter"]
    if not (2<=n<=16 and len(w)==n and len(g)==len(s)==n-1 and type(cap) is int and 1<=cap<=64
            and type(lam) in (float,int) and isfinite(lam) and 0<=lam<=1e3):
        raise ValueError("invalid dimensions, damping or iteration cap")
    if not all(type(v) in (int,float) and isfinite(v) and abs(v)<=1e6 for v in [*obs,*w,*g,*s]):
        raise ValueError("nonfinite or out-of-bound measurement")
    if min(w)<0 or min(s)<=0:
        raise ValueError("point weights must be nonnegative; edge weights must be positive")
    if lam==0 and not any(w):
        return dict(state="unanchored")
    w,s=np.asarray(w,dtype=float),np.asarray(s,dtype=float)
    rhs=np.r_[w*obs,s*g]
    def matvec(x):
        return np.r_[w*x,s*np.diff(x)]
    def rmatvec(y):
        out=w*y[:n]
        t=s*y[n:]
        out[:-1]-=t
        out[1:]+=t
        return out
    operator=BoundedOperator((2*n-1,n),matvec,rmatvec)
    probe_x=np.arange(1,n+1,dtype=float)
    probe_y=np.arange(1,2*n,dtype=float)
    adjoint_error=abs(float(np.dot(matvec(probe_x),probe_y)-np.dot(probe_x,rmatvec(probe_y))))
    x,code,it,normr,normar,*_=lsmr(operator,rhs,damp=lam,maxiter=cap,atol=1e-12,btol=1e-12)
    if int(code) in (3,6,7):
        return dict(state="iteration-cap" if code==7 else "condition-limit",stop=int(code),iterations=int(it))
    if not all(isfinite(float(v)) for v in [*x,normr,normar,adjoint_error]):
        raise ArithmeticError("nonfinite LSMR result")
    return dict(state="solved",x=x.tolist(),stop=int(code),iterations=int(it),
                residual_norm=float(normr),normal_residual_norm=float(normar),adjoint_error=adjoint_error)
