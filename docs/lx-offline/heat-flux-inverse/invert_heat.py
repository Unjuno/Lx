"""Monotone inverse surface temperature with original SciPy elementwise root."""
from math import isfinite

def invert(case):
    from scipy.optimize.elementwise import find_root
    import numpy as np
    t0,h,a,q,lo,hi=(case[k] for k in ("reference_k","h","alpha","flux","lo_k","hi_k"))
    if not all(type(v) in (float,int) and isfinite(v) for v in (t0,h,a,q,lo,hi)):
        raise ValueError("all quantities must be finite")
    if not (150<=lo<hi<=1800 and lo<=t0<=hi and 0<=h<=10000 and 0<=a<=1e-6 and abs(q)<=1e7):
        raise ValueError("invalid physical domain")
    if h==a==0:
        return dict(state="unidentifiable")
    def residual(d):
        t=t0+d
        return d*(h+a*(t+t0)*(t*t+t0*t0))-q
    left,right=lo-t0,hi-t0
    bracket=[float(residual(left)),float(residual(right))]
    if not bracket[0]<=0<=bracket[1]:
        return dict(state="outside-bracket")
    if bracket[0]==0 or bracket[1]==0:
        d=left if bracket[0]==0 else right
        return dict(state="bound",delta_k=d,temp_k=t0+d,residual=float(residual(d)))
    r=find_root(residual,(left,right),tolerances=dict(xatol=3e-14,xrtol=2e-15,fatol=0.,frtol=0.),maxiter=100)
    if not r.success or not np.isfinite(r.x):
        raise ArithmeticError("bounded inversion did not converge")
    d=float(r.x)
    return dict(state="solved",delta_k=d,temp_k=t0+d,residual=float(residual(d)),
                evaluations=int(r.nfev))
