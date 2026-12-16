"""Restart a calibrated two-node thermal ODE using saved state, not solver history."""
from decimal import Decimal
from hashlib import sha256
from math import isfinite
import json

MAX_BYTES=8192

def require(ok,msg):
    if not ok:raise ValueError(msg)

def rejected_constant(_):
    raise ValueError("nonfinite input")

def object_from_pairs(pairs):
    d={}
    for k,v in pairs:
        require(k not in d,"duplicate key")
        d[k]=v
    return d

def canonical(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()

def digest(x):
    return sha256(canonical(x)).hexdigest()

def scalar(x,lo,hi):
    require(type(x) in (float,int,Decimal),"expected number")
    y=float(x)
    require(isfinite(y) and lo<=y<=hi,"out of bounds")
    return y

def read_workload(raw):
    require(type(raw) is bytes and 0<len(raw)<=MAX_BYTES,"invalid input size")
    x=json.loads(raw,parse_float=Decimal,parse_constant=rejected_constant,object_pairs_hook=object_from_pairs)
    require(type(x) is dict and type(x.get("schema")) is int and x["schema"]==1,"bad schema")
    mode=x.get("mode")
    require(mode in ("start","continue"),"bad mode")
    require(set(x)==({"schema","mode","model","initial","times"} if mode=="start" else
                    {"schema","mode","model","checkpoint","checkpoint_sha256","times"}),"unexpected fields")
    model=x["model"]
    require(type(model) is dict and set(model)=={"coupling","loss","power"},"bad model")
    model={"coupling":scalar(model["coupling"],10,40),"loss":scalar(model["loss"],.2,1.),
           "power":scalar(model["power"],.2,5.)}
    if mode=="start":
        require(type(x["initial"]) is list and len(x["initial"])==2,"bad initial state")
        initial=[scalar(z,-20,30) for z in x["initial"]]; t0=0.
    else:
        c=x["checkpoint"]
        require(type(c) is dict and set(c)=={"schema","model_sha256","time","state","origin_sha256"} and c["schema"]=="lx.bdf-state/v1","bad checkpoint")
        require(type(c["state"]) is list and len(c["state"])==2,"invalid checkpoint state")
        initial=[scalar(z,-30,60) for z in c["state"]]; t0=scalar(c["time"],.01,7.99)
        c=dict(c,state=initial,time=t0)
        require(c["model_sha256"]==digest(model),"checkpoint belongs to another model")
        require(type(c["origin_sha256"]) is str and len(c["origin_sha256"])==64 and all(q in "0123456789abcdef" for q in c["origin_sha256"]),"invalid source job binding")
        require(x["checkpoint_sha256"]==digest(c),"checkpoint digest mismatch")
    require(type(x["times"]) is list and 1<=len(x["times"])<=8,"bad sample times")
    times=[scalar(t,.01,8) for t in x["times"]]
    require(times[0]>t0 and all(a<b for a,b in zip(times,times[1:])),"sample times must exceed segment start")
    result=dict(id="stiff-restart",mode=mode,model=model,t0=t0,initial=initial,times=times)
    if mode=="continue":result["checkpoint_sha256"]=x["checkpoint_sha256"]
    else:result["origin_sha256"]=sha256(raw).hexdigest()
    return [result]

def solve(cases):
    import numpy as np
    import scipy
    from scipy.integrate import solve_ivp
    c=cases[0]; m=c["model"]; k=m["coupling"]; d=-(m["loss"]+k)
    A=np.array([[d,k],[k,d]])
    forcing=np.array([m["power"],0.])
    t=c["times"]
    r=solve_ivp(lambda t,z:A@z+forcing,(c["t0"],t[-1]),c["initial"],method="BDF",jac=A,t_eval=t,rtol=2e-8,atol=2e-10)
    row=dict(id=c["id"],mode=c["mode"],start_time=c["t0"],times=t,nfev=int(r.nfev))
    if not r.success or r.nfev>1800 or r.y.shape!=(2,len(t)):
        row.update(state="failed",reason="ode-failed-or-budget")
    else:
        row.update(state="ok",trajectory=r.y.T.tolist())
        if c["mode"]=="start":
            checkpoint={"schema":"lx.bdf-state/v1","model_sha256":digest(m),"time":t[-1],
                        "state":row["trajectory"][-1],"origin_sha256":c["origin_sha256"]}
            row.update(checkpoint=checkpoint,checkpoint_sha256=digest(checkpoint))
        else:row["consumed_checkpoint_sha256"]=c["checkpoint_sha256"]
    return {"schema":1,"outcome":"passed" if row["state"]=="ok" else "failed","scipy":scipy.__version__,"cases":[row]}
