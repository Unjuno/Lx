"""Exact, bounded, single-budget diagonal QP. Not a generic QP solver."""
from fractions import Fraction as F
import json

MAX_DIM = 8
MAX_COEFF = 1000
MAX_WEIGHT = 128
ZERO = F(0)


def checked(t,w,u,b):
    if type(t) not in (tuple,list) or not 1 <= len(t) <= MAX_DIM:
        raise ValueError("expected 1 to 8 coordinates")
    for sequence,lo,hi in (
            (t,-MAX_COEFF,MAX_COEFF),(w,1,MAX_WEIGHT),(u,0,MAX_COEFF)):
        if (type(sequence) not in (tuple,list) or len(sequence)!=len(t)
                or any(type(v) is not int or not lo<=v<=hi for v in sequence)):
            raise ValueError("invalid bounded integer coefficients")
    if type(b) not in (int,F):
        raise ValueError("budget must be an exact integer or Fraction")
    b=F(b)
    if b.denominator>1024 or abs(b)>10000:
        raise ValueError("budget outside the fraction limit")
    return b


def objective(x,t,w):
    return sum((F(wi,2)*(xi-ti)**2 for xi,ti,wi in zip(x,t,w)), ZERO)


def solve(t,w,u,b):
    """Return exact (allocation, objective, equality dual), or None if infeasible."""
    b=checked(t,w,u,b)
    if not 0<=b<=sum(u):
        return None

    def at(lam):
        return tuple(min(F(ui),max(ZERO,ti-F(lam,wi))) for ti,wi,ui in zip(t,w,u))

    knots=sorted({v for ti,wi,ui in zip(t,w,u) for v in (wi*(ti-ui),wi*ti)})
    # S(lam)=sum(at(lam)) is continuous and nonincreasing. Between
    # these knots it is affine, so one exact interpolation is sufficient.
    previous=None
    for lam in knots:
        x=at(lam)
        used=sum(x)
        if used==b:
            return x,objective(x,t,w),F(lam)
        if previous is not None and used<b:
            lo,high=previous
            value=lo+(lam-lo)*(high-b)/(high-used)
            x=at(value)
            if sum(x)!=b:
                raise ArithmeticError("budget interpolation did not close")
            return x,objective(x,t,w),value
        previous=(lam,used)
    raise ArithmeticError("feasible budget not bracketed")


def certify(t,w,u,b,result):
    """Validate exact primal feasibility, objective, stationarity and complementarity."""
    b=checked(t,w,u,b)
    if type(result) is not tuple or len(result)!=3:
        raise ArithmeticError("absent exact allocation")
    x,f,lam=result
    if (type(x) not in (tuple,list) or len(x)!=len(t)
            or any(type(v) not in (int,F) for v in (*x,f,lam))
            or any(not 0<=xi<=ui for xi,ui in zip(x,u))
            or sum(x)!=b or objective(x,t,w)!=f):
        raise ArithmeticError("wrong primal feasibility or objective")
    lower,upper=[],[]
    for xi,ti,wi,ui in zip(x,t,w,u):
        g=wi*(xi-ti)+lam
        lo=max(ZERO,g) if xi==0 else ZERO
        hi=max(ZERO,-g) if xi==ui else ZERO
        if g-lo+hi!=0 or lo*xi!=0 or hi*(ui-xi)!=0:
            raise ArithmeticError("wrong dual stationarity or complementarity")
        lower.append(lo)
        upper.append(hi)
    return tuple(lower),tuple(upper)


def fixture():
    t,w,u,b=(4,-1,2,1),(1,2,4,8),(1,5,3,3),F(29,8)
    result=solve(t,w,u,b)
    lower,upper=certify(t,w,u,b,result)
    x,f,lam=result
    if (x,f,lam,lower,upper)!=((1,0,F(7,4),F(7,8)),F(91,16),1,(0,3,0,0),(2,0,0,0)):
        raise ArithmeticError("fixed independent oracle disagrees")
    return {"budget":str(b),"point":list(map(str,x)),"objective":str(f),
            "feasibility_residual":str(sum(x)-b),"equality_dual":str(lam),
            "lower_dual":list(map(str,lower)),"upper_dual":list(map(str,upper))}


if __name__=="__main__":
    print(json.dumps(fixture(),sort_keys=True,separators=(",",":"),allow_nan=False))
