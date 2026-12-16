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


def solve(cases):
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
