"""Closed-form reference for either segment, conditional on initial state."""
from decimal import Decimal
from math import isfinite

def require(ok,msg):
    if not ok:raise ValueError(msg)

def analytic(model, initial, elapsed):
    import mpmath as mp
    a,b=map(lambda x:mp.mpf(str(x)),initial)
    k,h,p=(mp.mpf(str(model[j])) for j in ("coupling","loss","power"))
    t=mp.mpf(str(elapsed))
    def propagate(rate,z):return z*mp.exp(-rate*t)-p*mp.expm1(-rate*t)/(2*rate)
    u=propagate(h,(a+b)/2);v=propagate(h+2*k,(a-b)/2)
    return u+v,u-v

def check_results(cases,out):
    import mpmath as mp
    from hashlib import sha256
    import json
    def dig(x):
        return sha256(json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
    require(out.get("outcome")=="passed" and len(out.get("cases",[]))==1,"incomplete result")
    v=out["cases"][0];c=cases[0]
    require(v["state"]=="ok" and v["id"]==c["id"] and v["mode"]==c["mode"],"wrong segment")
    require(float(v["start_time"])==c["t0"] and list(map(float,v["times"]))==c["times"],"segment clock changed")
    require(0<v["nfev"]<=1800 and len(v["trajectory"])==len(c["times"]),"invalid integration diagnostics")
    err=mp.mpf(0)
    with mp.workdps(60):
        for t,row in zip(c["times"],v["trajectory"]):
            ref=analytic(c["model"],c["initial"],mp.mpf(str(t))-mp.mpf(str(c["t0"])))
            require(type(row) is list and len(row)==2 and all(type(x) in (float,int,Decimal) and isfinite(x) for x in row),"bad trajectory")
            err=max(err,max(abs(mp.mpf(str(x))-r) for x,r in zip(row,ref)))
        require(err<mp.mpf("2e-6"),"analytic trajectory mismatch")
    if c["mode"]=="start":
        expected=dict(schema="lx.bdf-state/v1",model_sha256=dig(c["model"]),time=c["times"][-1],
                      state=list(map(float,v["trajectory"][-1])),origin_sha256=c["origin_sha256"])
        require(v["checkpoint"]==dict(expected,time=v["checkpoint"]["time"],state=v["checkpoint"]["state"])
                and float(v["checkpoint"]["time"])==expected["time"]
                and list(map(float,v["checkpoint"]["state"]))==expected["state"]
                and v["checkpoint_sha256"]==dig(expected),"checkpoint mismatch")
    else: require(v["consumed_checkpoint_sha256"]==c["checkpoint_sha256"],"wrong consumed checkpoint")
    return {"scipy":out["scipy"],"cases":[{"id":c["id"],"segment":c["mode"],"analytic_abs_error":mp.nstr(err,16)}]}
