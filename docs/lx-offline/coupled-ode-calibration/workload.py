"""Weighted nonlinear single-exponential relaxation on a bounded time range."""
from decimal import Decimal
from importlib.machinery import BuiltinImporter
from importlib.util import module_from_spec
import json
import re
import sys

MAX_BYTES=8192
PROFILE_CUTOFF=3.841458820694124
PARAMS=("offset","amplitude","decay_rate")
MAX_SOLVES=220


def require(ok,detail):
    if not ok:
        raise ValueError(detail)


def rejected_constant(_):
    raise ValueError("nonfinite number")


def object_from_pairs(items):
    out={}
    for k,v in items:
        require(k not in out,"duplicate JSON key")
        out[k]=v
    return out


def bounded(x,lo,hi):
    require(type(x) in (int,Decimal),"expected JSON number")
    d=Decimal(x)
    q=d.as_tuple()
    require(d.is_finite() and Decimal(lo)<=d<=Decimal(hi)
            and len(q.digits)<=18 and -16<=q.exponent<=8,"input outside bounds")
    return d


def read_workload(data):
    require(type(data) is bytes and 0<len(data)<=MAX_BYTES,"invalid data size")
    p=json.loads(data.decode("utf8"),parse_float=Decimal,parse_constant=rejected_constant,object_pairs_hook=object_from_pairs)
    require(type(p) is dict and set(p)=={"schema","initial","power","coupling","loss_bounds","measurements"} and type(p["schema"]) is int and p["schema"]==1,"invalid schema")
    for key,n in (("initial",2),("loss_bounds",2)):
        require(type(p[key]) is list and len(p[key])==n,"invalid "+key)
    initial=[bounded(x,-20,20) for x in p["initial"]]
    bounds=[bounded(x,"0.05",2) for x in p["loss_bounds"]]
    require(bounds[1]-bounds[0]>=Decimal("0.02"),"bounds too narrow")
    power=bounded(p["power"],"0.2",10)
    coupling=bounded(p["coupling"],"0.05",2)
    require(type(p["measurements"]) is list and 6<=len(p["measurements"])<=16,"need 6–16 measurements")
    rows=[]
    for row in p["measurements"]:
        require(type(row) is list and len(row)==5,"expected time, T1, T2, sigma1, sigma2")
        t=bounded(row[0],"0.01",6)
        require(not rows or t-rows[-1][0]>=Decimal("0.01"),"times must increase")
        rows.append([t,*[bounded(x,-30,60) for x in row[1:3]],*[bounded(x,"0.01",3) for x in row[3:]]])
    return [dict(id="coupled-calibration",initial=initial,power=power,coupling=coupling,bounds=bounds,rows=rows)]


def scipy_brentq():
    if sys.platform=="wasi":
        # The exact public core statically registers this original SciPy
        # extension. The compact Python overlay has no scipy.optimize package.
        name="scipy.optimize._zeros"
        spec=BuiltinImporter.find_spec(name)
        require(spec is not None,"SciPy Brent extension is not in this runtime")
        zeros=module_from_spec(spec)
        spec.loader.exec_module(zeros)
    else:
        from scipy.optimize import _zeros as zeros
    return zeros._brentq


class FitFailure(ValueError):
    pass


def solve(cases):
    import numpy as np
    import scipy
    from scipy.integrate import solve_ivp
    brent=scipy_brentq()
    c=cases[0]; a,b=map(float,c["bounds"]); p=float(c["power"]); k=float(c["coupling"])
    measurements=np.array(c["rows"],dtype=float); t=measurements[:,0]; y=measurements[:,1:3]; s=measurements[:,3:5]
    start=[*map(float,c["initial"]),0.,0.]
    forcing=np.array([p,0.,0.,0.])
    cache={}; calls=0
    def evaluate(loss,refined=False):
        nonlocal calls
        key=(loss,refined)
        if key in cache:return cache[key]
        d=-(loss+k)
        J=np.array([[d,k,0,0],[k,d,0,0],[-1,0,d,k],[0,-1,k,d]])
        ans=solve_ivp(lambda t,z:J@z+forcing,(0.,float(t[-1])),start,method="BDF",jac=J,t_eval=t,
                      rtol=2e-8 if refined else 4e-7,atol=2e-10 if refined else 4e-9)
        calls+=ans.nfev
        if calls>6500:raise FitFailure("ode-evaluation-budget")
        if not ans.success or ans.y.shape!=(4,len(t)):raise FitFailure("ode-failed")
        pred=ans.y[:2].T; deriv=ans.y[2:].T/s; res=(pred-y)/s
        result=(float(np.sum(res*res)),float(2*np.sum(res*deriv)),pred,deriv,res)
        cache[key]=result
        return result
    row={"id":c["id"]}
    try:
        if not evaluate(a)[1]<0<evaluate(b)[1]:raise FitFailure("unbracketed-minimum")
        fit,_,_,status=brent(lambda z:evaluate(z)[1],a,b,1e-8,1e-12,36,(),True,False)
        if status:raise FitFailure("brent-failed")
        q,gradient,pred,deriv,res=evaluate(fit)
        fine=evaluate(fit,True)
        difference=float(np.max(np.abs(pred-fine[2])))
        info=float(np.sum(deriv*deriv))
        if info<1e-6 or difference>2e-5 or not np.isfinite(q):raise FitFailure("insufficient-identification-or-solver-agreement")
        if min(evaluate(a)[0],evaluate(b)[0])<=q:raise FitFailure("not-better-than-bounds")
        row.update(state="ok",ambient_loss=fit,local_se=float(info**-.5),chi2=q,gradient=gradient,
                   predictions=pred.tolist(),refined_predictions=fine[2].tolist(),standardized_residuals=res.tolist(),
                   refinement_difference=difference,ode_rhs_calls=calls)
    except FitFailure as e:row.update(state="failed",reason=str(e),ode_rhs_calls=calls)
    return {"schema":1,"outcome":"passed" if row["state"]=="ok" else "failed","scipy":scipy.__version__,"cases":[row]}
