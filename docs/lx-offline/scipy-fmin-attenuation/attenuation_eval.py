"""Bounded derivative-free Huber calibration objective; observations are fixed."""
import math

def huber(d,delta):
    a=abs(d)
    return (a*a)/2 if a<=delta else delta*(a-delta/2)

def evaluate(fmin,fixture):
    rows=fixture["train"]
    bounds=fixture["bounds"]
    delta=fixture["huber_delta"]
    def objective(p):
        g,r=map(float,p)
        if not (math.isfinite(g) and math.isfinite(r)):
            raise ValueError("nonfinite candidate")
        if not all(lo<=x<=hi for (lo,hi),x in zip(bounds,(g,r),strict=True)):
            return 1.0e6
        return math.fsum(huber(g*r**d-u,delta)+huber(g*r**d-v,delta) for d,u,v in rows)
    out=[]
    for start in fixture["starts"]:
        x,value,iterations,calls,flag=fmin(objective,start,xtol=1e-9,ftol=1e-10,
                                            maxiter=400,maxfun=750,full_output=True,disp=False)
        g,r=map(float,x)
        out.append(dict(start=start,start_loss=objective(start),params=[g,r],loss=float(value),
            iterations=int(iterations),calls=int(calls),flag=int(flag),
            heldout_prediction=[g*r**d for d in fixture["heldout"]]))
    return out
