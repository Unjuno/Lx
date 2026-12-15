"""Bounded, matrix-free screened diffusion solve on a fixed 96 by 96 grid."""
from hashlib import sha256
import json
from math import isfinite, sqrt
import numpy as np

N, MAX_STEPS = 96, 64
STOP, TRUE_LIMIT, SOLUTION_LIMIT = 5e-10, 1e-9, 1e-7
RHS_SHA = "dc804e98488318b949599fea7b8f571ca8e4f7ba992f3f5b78a8c4e1494d5cd1"
REFERENCE_SHA = "9bf7e4f64bce15797080808ab1aabc25415c00f6346b4daa972669763f94b468"


def array_sha(x):
    return sha256(x.astype("<f8",copy=False).tobytes(order="C")).hexdigest()


def dot(x,y):
    return float(np.dot(x.ravel(),y.ravel()))


def apply(x, out, scratch):
    # (I + 3 L)x, using a five-point stencil with zero Dirichlet boundary.
    np.multiply(x,13.0,out=out)
    for target,shift in ((np.s_[:-1,:],np.s_[1:,:]),(np.s_[1:,:],np.s_[:-1,:]),
                         (np.s_[:,:-1],np.s_[:,1:]),(np.s_[:,1:],np.s_[:,:-1])):
        np.multiply(x[shift],3.0,out=scratch[target])
        np.subtract(out[target],scratch[target],out=out[target])


def fixed_reference():
    i=np.arange(1,N+1,dtype=np.int64)[:,None]
    j=np.arange(1,N+1,dtype=np.int64)[None,:]
    truth=(((i*j)%73+17*i+29*j)%31-15)/16.0
    p=np.pad(truth,1)
    # Different expression from apply(). All these f64 values are exact dyadics.
    rhs=13.0*truth-3.0*(p[:-2,1:-1]+p[2:,1:-1]+p[1:-1,:-2]+p[1:-1,2:])
    if array_sha(truth)!=REFERENCE_SHA or array_sha(rhs)!=RHS_SHA:
        raise ValueError("independent manufactured-grid reference mismatch")
    return truth,rhs


def solve(rhs):
    x=np.zeros_like(rhs)
    r=rhs.copy()
    p=r.copy()
    ap=np.empty_like(rhs)
    scratch=np.empty_like(rhs)
    initial=rr=dot(r,r)
    if not isfinite(initial) or initial<=0:
        raise ValueError("invalid fixed right hand side")
    for step in range(1,MAX_STEPS+1):
        apply(p,ap,scratch)
        denominator=dot(p,ap)
        if not isfinite(denominator) or denominator<=0:
            raise ArithmeticError("non-positive or non-finite CG curvature")
        alpha=rr/denominator
        np.multiply(p,alpha,out=scratch); np.add(x,scratch,out=x)
        np.multiply(ap,alpha,out=scratch); np.subtract(r,scratch,out=r)
        new=dot(r,r)
        if not isfinite(new) or new<0:
            raise ArithmeticError("non-finite CG residual")
        if sqrt(new/initial)<=STOP:
            break
        np.multiply(p,new/rr,out=p); np.add(r,p,out=p)
        rr=new
    else:
        raise ArithmeticError("CG did not meet tolerance within 64 steps")
    apply(x,ap,scratch)
    np.subtract(rhs,ap,out=scratch)
    actual=sqrt(dot(scratch,scratch)/initial)
    if not isfinite(actual) or actual>TRUE_LIMIT:
        raise ArithmeticError("independently recomputed residual is too large")
    return x,step,actual


def run_case():
    ref,rhs=fixed_reference()
    x,steps,residual=solve(rhs)
    maximum=float(np.max(np.abs(x-ref)))
    if not isfinite(maximum) or maximum>SOLUTION_LIMIT:
        raise ArithmeticError("solution does not match the reference field")
    return {"grid":[N,N],"unknowns":N*N,"steps":steps,"step_limit":MAX_STEPS,
            "relative_residual":residual,"max_abs_error":maximum,
            "rhs_f64le_sha256":RHS_SHA,"reference_f64le_sha256":REFERENCE_SHA}


if __name__=="__main__":
    print(json.dumps(run_case(),sort_keys=True,separators=(",",":"),allow_nan=False))
