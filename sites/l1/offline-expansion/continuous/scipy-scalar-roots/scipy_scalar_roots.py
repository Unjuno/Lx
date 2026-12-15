"""Exact SciPy 1.18.1 scalar/elementwise roots; no fallback implementation."""
import json
import math
import sys

def certificate(a,b,c):
    refs=(math.log(5),7**(1/3),math.sqrt(2),math.sqrt(3),math.sqrt(7))
    actual=(a,b,*c)
    if len(actual)!=5 or not all(math.isfinite(v) for v in actual):
        raise ValueError("invalid root output")
    error=max(abs(x-y) for x,y in zip(actual,refs))
    if error>1e-10:raise ValueError("analytic root error")
    return error

def solve():
    import scipy
    import numpy as np
    from scipy.optimize import root_scalar, brentq, elementwise
    from scipy.optimize import _zeros, _group_columns
    if scipy.__version__!="1.18.1" or sys.platform!="wasi":
        raise ValueError("expected pinned upstream SciPy WASI")
    if any(x.__spec__.origin!="built-in" or x.__name__ not in sys.builtin_module_names
           for x in (_zeros,_group_columns)):
        raise ValueError("expected native registered extensions")
    u=root_scalar(lambda t: math.exp(t)-5,bracket=(0,3),method="brentq",xtol=1e-13)
    v,vr=brentq(lambda t,h:t**3-h,1,3,args=(7,),xtol=1e-13,full_output=True)
    vq=np.array([2.,3.,7.])
    w=elementwise.find_root(lambda t,h:t*t-h,(np.ones(3),3*np.ones(3)),args=(vq,),
                            tolerances=dict(xatol=1e-13,xrtol=1e-13))
    if not (u.converged and vr.converged and np.all(w.success) and np.all(w.status==0)):
        raise ValueError("did not converge")
    for method in (lambda:root_scalar(lambda t:t*t+1,bracket=(-1,1),method="brentq"),
                   lambda:brentq(lambda t:t*t+1,-1,1)):
        try:method()
        except ValueError as e:
            if "sign" not in str(e):raise
        else:raise ValueError("invalid sign bracket accepted")
    wrong=elementwise.find_root(lambda t:t*t+1,(-1.,1.))
    if bool(wrong.success) or int(wrong.status)!=-1:
        raise ValueError("elementwise invalid bracket not reported")
    x,y,z=float(u.root),float(v),[float(a) for a in w.x]
    err=certificate(x,y,z)
    return dict(scipy=scipy.__version__,root_scalar=x,brentq=y,elementwise=z,invalid=3,
                root_scalar_calls=int(u.function_calls),brentq_calls=int(vr.function_calls),
                elementwise_calls=[int(k) for k in w.nfev],error=err,
                native=[_zeros.__name__,_group_columns.__name__])
if __name__=="__main__":
    try:
        print(json.dumps(solve(),sort_keys=True,allow_nan=False))
    except Exception as e:
        print(json.dumps(dict(error=type(e).__name__,message=str(e)[:400])),file=sys.stderr)
        raise SystemExit(1) from None
