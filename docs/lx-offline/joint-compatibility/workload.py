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
    p=json.loads(data.decode("utf8"),parse_float=Decimal,parse_constant=rejected_constant,object_pairs_hook=object_from_pairs)
    require(type(p) is dict and set(p)=={"schema","series","decay_span_bounds"} and type(p["schema"]) is int and p["schema"]==1,"invalid schema")
    require(type(p["series"]) is list and 2<=len(p["series"])<=3,"expected two or three series")
    series=[]; used=set()
    for item in p["series"]:
        require(type(item) is dict and set(item)=={"id","observations"},"invalid series")
        name=item["id"]
        require(type(name) is str and re.fullmatch(r"[A-Za-z0-9_-]{1,32}",name) and name not in used,"invalid series ID")
        used.add(name)
        require(type(item["observations"]) is list and 6<=len(item["observations"])<=18,"expected 6 to 18 observations")
        rows=[]
        for row in item["observations"]:
            require(type(row) is list and len(row)==3,"expected time, reading, sigma")
            t,y,s=bounded(row[0],0,1000000),bounded(row[1],-1000000,1000000),bounded(row[2],"0.000001",1000000)
            require(not rows or t-rows[-1][0]>=Decimal("0.000001"),"times must increase")
            rows.append((t,y,s))
        require(rows[-1][0]-rows[0][0]>=Decimal("0.0001"),"observation span too short")
        series.append({"id":name,"observations":rows})
    require(type(p["decay_span_bounds"]) is list and len(p["decay_span_bounds"])==2,"expected bounds")
    lo,hi=[bounded(x,"0.05",20) for x in p["decay_span_bounds"]]
    require(hi-lo>=Decimal("0.01"),"bounds reversed or too narrow")
    return [{"id":"joint-relaxation","series":series,"decay_span_bounds":[lo,hi]}]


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


def solve_pooled(cases):
    import numpy as np
    import scipy
    from scipy.linalg import lstsq, svd
    brentq=scipy_brentq()
    case=cases[0]
    series=case["series"]
    span=float(max(s["observations"][-1][0]-s["observations"][0][0] for s in series))
    lo,hi=map(float,case["decay_span_bounds"])
    blocks=[]
    for sensor in series:
        rows=sensor["observations"]
        u=np.array([float(t-rows[0][0])/span for t,_,_ in rows])
        y=np.array([float(y) for _,y,_ in rows])
        w=np.array([1/float(s) for _,_,s in rows])
        blocks.append((u,y,w))
    cache={}
    n=sum(len(u) for u,_,_ in blocks)
    dim=2*len(blocks)+1

    def profile(k):
        if k not in cache:
            if len(cache)>=220: raise FitFailure("evaluation-budget")
            q=grad=0.
            fitted=[]
            for u,y,w in blocks:
                x=np.exp(-k*u)
                X=np.column_stack((w,x*w))
                c,_,rank,_=lstsq(X,y*w,lapack_driver="gelsy",check_finite=False)
                if rank!=2: raise FitFailure("linear-rank-deficient")
                residual=c[0]+c[1]*x-y
                z=-c[1]*u*x*w
                wr=residual*w
                q+=float(wr@wr)
                grad+=float(2*(wr@z))
                fitted.append((c,residual,X,z))
            cache[k]=(q,grad,fitted)
        return cache[k]

    def root(f,a,b):
        x,_,_,status=brentq(f,a,b,1e-11,1e-13,60,(),True,False)
        if status!=0 or not np.isfinite(x): raise FitFailure("brent-nonconvergence")
        return x

    row={"id":case["id"]}
    try:
        grid=list(map(float,np.geomspace(lo,hi,49)))
        slopes=[profile(k)[1] for k in grid]
        brackets=[(a,b) for a,b,fa,fb in zip(grid,grid[1:],slopes,slopes[1:]) if fa<0<=fb]
        if len(brackets)!=1: raise FitFailure("no-unique-internal-rate")
        k=root(lambda v:profile(v)[1],*brackets[0])
        q,_,fitted=profile(k)
        if not lo+1e-8<k<hi-1e-8 or min(profile(lo)[0],profile(hi)[0])<=q:
            raise FitFailure("rate-at-bound")
        J=np.zeros((n,dim)); estimates=[]; cursor=0
        for i,(c,residual,X,z) in enumerate(fitted):
            if c[1]<=1e-8*max(1.,float(np.max(np.abs(blocks[i][1])))):
                raise FitFailure("unidentifiable-positive-amplitude")
            end=cursor+len(residual)
            J[cursor:end,2*i:2*i+2]=X
            J[cursor:end,-1]=z
            estimates.append({"id":series[i]["id"],"offset":float(c[0]),"amplitude":float(c[1]),
                              "residuals":residual.tolist()})
            cursor=end
        norm=np.sqrt(np.sum(J**2,axis=0))
        if np.any(norm==0): raise FitFailure("ill-conditioned-covariance")
        _,s,vt=svd(J/norm,full_matrices=False,lapack_driver="gesvd",check_finite=False)
        if s[-1]<=1e-7*s[0]: raise FitFailure("ill-conditioned-covariance")
        inv=(vt.T/s)/norm[:,None]
        inv[-1,:]/=span
        errors=np.sqrt(np.sum(inv*inv,axis=1))
        for i,estimate in enumerate(estimates):
            estimate["offset_se"],estimate["amplitude_se"]=map(float,errors[2*i:2*i+2])
        fn=lambda v:profile(v)[0]-q-PROFILE_CUTOFF
        left=root(fn,lo,k)/span if fn(lo)>=0 else None
        right=root(fn,k,hi)/span if fn(hi)>=0 else None
        row.update(state="ok",shared_decay_rate=k/span,shared_decay_rate_se=float(errors[-1]),
                   profile95_rate=[left,right],chi2=q,dof=n-dim,series=estimates,
                   profile_evaluations=len(cache))
    except FitFailure as e:
        row.update(state="failed",reason=str(e))
    except (ArithmeticError,ValueError,np.linalg.LinAlgError):
        row.update(state="failed",reason="linear-algebra-or-arithmetic-failure")
    return {"schema":1,"outcome":"passed" if row["state"]=="ok" else "failed","scipy":scipy.__version__,"cases":[row]}

def fit_separate(cases):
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


def solve(cases):
    pooled=solve_pooled(cases)
    base=pooled["cases"][0]
    source=cases[0]
    fits=[]
    import scipy
    from scipy.special import chdtrc
    span=max(s["observations"][-1][0]-s["observations"][0][0] for s in source["series"])
    for item in source["series"]:
        ratio=(item["observations"][-1][0]-item["observations"][0][0])/span
        bounds=[v*ratio for v in source["decay_span_bounds"]]
        out=fit_separate([dict(item,decay_span_bounds=bounds)])["cases"][0]
        if out["state"]=="ok":
            fits.append({"id":item["id"],"state":"ok","rate":out["parameters"]["decay_rate"],
                         "rate_se":out["local_standard_errors"]["decay_rate"],"offset":out["parameters"]["offset"],
                         "amplitude":out["parameters"]["amplitude"],"chi2":out["chi2"],
                         "profile95_rate":out["profile95_rate"]})
        else:
            fits.append({"id":item["id"],"state":"failed","reason":out["reason"]})
    row={"id":source["id"],"state":"ok","separate":fits,"pooled":None,
         "delta_chi2":None,"p_value":None,"extra_parameters":len(fits)-1}
    if base["state"]!="ok" or any(f["state"]!="ok" for f in fits):
        row.update(decision="inconclusive",decision_reason="fit-unidentified-or-boundary")
    elif any(x is None for x in base["profile95_rate"]) or any(None in f["profile95_rate"] for f in fits):
        row.update(decision="inconclusive",decision_reason="profile-endpoint-not-resolved")
    else:
        delta=base["chi2"]-sum(f["chi2"] for f in fits)
        if delta < -1e-8:
            row.update(decision="inconclusive",decision_reason="inconsistent-model-objectives")
        else:
            delta=max(0.,delta)
            p=float(chdtrc(row["extra_parameters"],delta))
            row.update(delta_chi2=delta,p_value=p)
            if not 0<=p<=1:
                row.update(decision="inconclusive",decision_reason="invalid-test-probability",p_value=None)
            elif p<.05:
                row.update(decision="incompatible",decision_reason="separate-rates-improve-fit")
            else:
                row.update(decision="not-rejected",decision_reason="no-detected-common-rate-conflict",pooled=base)
    return {"schema":1,"outcome":"passed","scipy":scipy.__version__,"cases":[row]}
