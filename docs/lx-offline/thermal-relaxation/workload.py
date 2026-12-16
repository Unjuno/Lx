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
    require(type(data) is bytes and 0<len(data)<=MAX_BYTES,"invalid input size")
    try:
        root=json.loads(data.decode("utf8"),parse_float=Decimal,parse_constant=rejected_constant,
                        object_pairs_hook=object_from_pairs)
    except (UnicodeError,RecursionError) as e:
        raise ValueError("invalid JSON") from e
    require(type(root) is dict and set(root)=={"schema","cases"} and type(root["schema"]) is int
            and root["schema"]==1 and type(root["cases"]) is list and len(root["cases"])==1,
            "expected one fit case")
    case=root["cases"][0]
    require(type(case) is dict and set(case)=={"id","observations","decay_span_bounds"},"invalid case keys")
    require(type(case["id"]) is str and re.fullmatch(r"[A-Za-z0-9_-]{1,48}",case["id"]),"invalid id")
    rows=case["observations"]
    require(type(rows) is list and 6<=len(rows)<=30,"expected 6 to 30 [time,value,sigma] rows")
    observed=[]
    for row in rows:
        require(type(row) is list and len(row)==3,"invalid observation")
        t,y,s=bounded(row[0],0,1000000),bounded(row[1],-1000000,1000000),bounded(row[2],"0.000001",1000000)
        require(not observed or t-observed[-1][0]>=Decimal("0.000001"),"times must strictly increase")
        observed.append((t,y,s))
    require(observed[-1][0]-observed[0][0]>=Decimal("0.0001"),"observation span too short")
    bounds=case["decay_span_bounds"]
    require(type(bounds) is list and len(bounds)==2,"expected two rate-span bounds")
    lo,hi=[bounded(x,"0.05",20) for x in bounds]
    require(hi-lo>=Decimal("0.01"),"rate-span bounds are reversed or too narrow")
    return [{"id":case["id"],"observations":observed,"decay_span_bounds":[lo,hi]}]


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
    from scipy.linalg import lstsq, svd
    brentq=scipy_brentq()
    case=cases[0]
    samples=case["observations"]
    origin=samples[0][0]
    elapsed=np.array([float(row[0]-origin) for row in samples],dtype=float)
    y,sigma=np.array([(row[1],row[2]) for row in samples],dtype=float).T
    span=float(elapsed[-1])
    scaled_time=elapsed/span
    lo,hi=map(float,case["decay_span_bounds"])
    weights=1/sigma
    yw=y*weights
    solves={}

    def profile(k):
        if k not in solves:
            if len(solves)>=MAX_SOLVES:
                raise FitFailure("evaluation-budget")
            x=np.exp(-k*scaled_time)
            design=np.column_stack((weights,x*weights))
            coef,_,rank,_=lstsq(design,yw,lapack_driver="gelsy",check_finite=False)
            if rank!=2:
                raise FitFailure("linear-rank-deficient")
            r=(coef[0]+coef[1]*x-y)*weights
            chi2=float(r@r)
            grad=float(2*(r@(-coef[1]*scaled_time*x*weights)))
            if not np.isfinite(chi2) or not np.isfinite(grad):
                raise FitFailure("nonfinite-profile")
            solves[k]=(chi2,grad,coef,x)
        return solves[k]

    def root(f,a,b):
        x,_,_,status=brentq(f,a,b,1e-11,1e-13,60,(),True,False)
        if status!=0 or not np.isfinite(x):
            raise FitFailure("brent-nonconvergence")
        return x

    row={"id":case["id"]}
    try:
        if float(np.ptp(y))<=1e-8*max(1.0,float(np.max(np.abs(y)))):
            raise FitFailure("unidentifiable-flat-data")
        xs=list(map(float,np.geomspace(lo,hi,49)))
        ds=[profile(k)[1] for k in xs]
        signchanges=[(xs[i],xs[i+1]) for i in range(len(xs)-1)
                     if ds[i]<0 and ds[i+1]>=0]
        if len(signchanges)!=1:
            raise FitFailure("no-unique-internal-rate")
        k=root(lambda v:profile(v)[1],*signchanges[0])
        chi2,_,coef,x=profile(k)
        if not lo+1e-8<k<hi-1e-8 or min(profile(lo)[0],profile(hi)[0])<=chi2:
            raise FitFailure("rate-at-bound")
        if coef[1]<=1e-8*max(1.0,float(np.max(np.abs(y)))):
            raise FitFailure("unidentifiable-positive-amplitude")
        # Absolute caller sigma sets the weights; do not rescale by chi2/dof.
        jac=np.column_stack((weights,x*weights,-coef[1]*scaled_time*x*weights))
        scale=np.sqrt(np.sum(jac**2,axis=0))
        _,s,vt=svd(jac/scale,full_matrices=False,lapack_driver="gesvd",check_finite=False)
        if s[-1]<=1e-7*s[0]:
            raise FitFailure("ill-conditioned-covariance")
        inv=(vt.T/s)/scale[:,None]
        inv[2,:]/=span
        covariance=inv@inv.T
        std=np.sqrt(np.diag(covariance))
        fun=lambda v:profile(v)[0]-chi2-PROFILE_CUTOFF
        lower=root(fun,lo,k)/span if fun(lo)>=0 else None
        upper=root(fun,k,hi)/span if fun(hi)>=0 else None
        residuals=coef[0]+coef[1]*x-y
        dof=len(elapsed)-3
        row.update(state="ok",parameters=dict(zip(PARAMS,map(float,[coef[0],coef[1],k/span]))),
                   local_standard_errors=dict(zip(PARAMS,map(float,std))),
                   covariance=covariance.tolist(),profile95_rate=[lower,upper],
                   chi2=chi2,dof=dof,reduced_chi2=chi2/dof,
                   rmse=float(np.sqrt(np.mean(residuals**2))),residuals=residuals.tolist(),
                   weighted_residuals=(residuals*weights).tolist(),
                   scaled_jacobian_condition=float(s[0]/s[-1]),profile_evaluations=len(solves))
    except FitFailure as e:
        row.update(state="failed",reason=str(e),profile_evaluations=len(solves))
    except (ArithmeticError,ValueError,np.linalg.LinAlgError):
        row.update(state="failed",reason="linear-algebra-or-arithmetic-failure",profile_evaluations=len(solves))
    return {"schema":1,"outcome":"passed" if row["state"]=="ok" else "failed","scipy":scipy.__version__,
            "optimizer":"SciPy LAPACK gelsy + SciPy Brent (native _zeros)","cases":[row]}
