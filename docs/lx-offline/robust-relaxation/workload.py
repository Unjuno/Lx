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
    from scipy.linalg import lstsq, solve as lsolve
    root=scipy_brentq()
    case=cases[0]
    data=case["observations"]; origin=data[0][0]
    dt=np.array([float(t-origin) for t,_,_ in data]); span=float(dt[-1]); u=dt/span
    y,sigma=np.array([(float(y),float(s)) for _,y,s in data]).T
    lo,hi=map(float,case["decay_span_bounds"])
    tuning=1.345
    def fit(robust):
        cache={}
        def prof(k):
            if k in cache: return cache[k]
            x=np.exp(-k*u); A=np.column_stack((1/sigma,x/sigma)); b=y/sigma
            w=np.ones(len(y))
            for _ in range(80 if robust else 1):
                z=np.sqrt(w)
                c,_,rank,_=lstsq(A*z[:,None],b*z,lapack_driver="gelsy",check_finite=False)
                if rank!=2: raise FitFailure("rank-deficient")
                residual=A@c-b
                psi=np.clip(residual,-tuning,tuning) if robust else residual
                if not robust or np.max(np.abs(A.T@psi)) <= 2e-9*max(1,float(np.linalg.norm(A))):break
                inside=np.abs(residual)<=tuning
                M=A[inside]
                if len(M)>=3:
                    try:
                        trial=lsolve(M.T@M,M.T@b[inside]-A[~inside].T@psi[~inside],assume_a="pos")
                        tr=A@trial-b
                        tp=np.clip(tr,-tuning,tuning)
                        if np.max(np.abs(A.T@tp))<=2e-9*max(1,float(np.linalg.norm(A))):
                            c,residual,psi=trial,tr,tp
                            break
                    except (ValueError,np.linalg.LinAlgError): pass
                w=tuning/np.maximum(tuning,np.abs(residual))
            else: raise FitFailure("irls-nonconvergence")
            loss=float(np.sum(np.where(np.abs(residual)<=tuning,residual**2/2,tuning*(np.abs(residual)-tuning/2))) if robust else residual@residual/2)
            deriv=float((-c[1]*u*x/sigma)@psi)
            cache[k]=(loss,deriv,c,x,residual,psi)
            return cache[k]
        grid=list(map(float,np.geomspace(lo,hi,33)))
        slopes=[prof(k)[1] for k in grid]
        brackets=[(a,b) for a,b,fa,fb in zip(grid,grid[1:],slopes,slopes[1:]) if fa<0<=fb]
        if len(brackets)!=1: raise FitFailure("no-unique-interior-fit")
        k,_,_,flag=root(lambda z:prof(z)[1],*brackets[0],1e-10,1e-13,60,(),True,False)
        loss,_,c,x,r,psi=prof(k)
        if flag or c[1]<=0 or min(prof(lo)[0],prof(hi)[0])<=loss: raise FitFailure("unresolved-fit")
        out={"offset":float(c[0]),"amplitude":float(c[1]),"rate":k/span,"loss":loss,
             "standardized_residuals":r.tolist()}
        if robust:
            J=np.column_stack((1/sigma,x/sigma,-c[1]*dt*x/sigma))
            mask=np.abs(r)<tuning
            if np.count_nonzero(mask)<4 or np.min(np.abs(np.abs(r)-tuning))<1e-7:
                raise FitFailure("uncertainty-unresolved")
            # Exact local Huber bread includes residual-dependent curvature.
            H=J[mask].T@J[mask]
            H[1,2]+=np.sum(psi*(-dt*x/sigma))
            H[2,1]=H[1,2]
            H[2,2]+=np.sum(psi*(c[1]*dt**2*x/sigma))
            try: influence=lsolve(H,J.T*psi,assume_a="pos")
            except (ValueError,np.linalg.LinAlgError): raise FitFailure("uncertainty-unresolved")
            se=float(np.sqrt(np.sum(influence[-1]**2)*len(y)/(len(y)-3)))
            if not np.isfinite(se): raise FitFailure("uncertainty-unresolved")
            out.update(rate_sandwich_se=se,downweighted_indices=np.flatnonzero(~mask).tolist())
        return out
    row={"id":case["id"]}
    try:
        robust,ordinary=fit(True),fit(False)
        row.update(state="ok",robust=robust,ordinary=ordinary,
                   rate_shift=robust["rate"]-ordinary["rate"],huber_threshold=tuning)
    except (FitFailure,ValueError,np.linalg.LinAlgError) as e:
        row.update(state="failed",reason=str(e) if isinstance(e,FitFailure) else "numerical-failure")
    return {"schema":1,"outcome":"passed" if row["state"]=="ok" else "failed",
            "scipy":scipy.__version__,"cases":[row]}
