"""Independent analytic check, using Decimal and no SciPy or NumPy."""
from decimal import Decimal as D, localcontext

def check_results(cases,out):
    if out.get("outcome")!="passed" or out.get("api_module")!="scipy.differentiate._differentiate":
        raise ValueError("missing original derivative")
    rows=[]
    with localcontext() as ctx:
        ctx.prec=80
        for c,r in zip(cases,out["cases"],strict=True):
            if c["id"]!=r["id"] or r["status"]!=0 or r["df"] is None:
                raise ValueError("wrong or unconverged case")
            A,k,t=map(D,(c["amplitude"],c["rate"],c["time"]))
            ref=A*k*(-k*t).exp() if c["model"]=="exp-response" else A*k/(1+k*t)
            delta=abs(D(r["df"])-ref)
            if delta > D("2e-10")*max(1,abs(ref)): raise ValueError("slope mismatch")
            lo,hi=map(D,(r["sample_min"],r["sample_max"]))
            center=D(float(t))
            d=1 if center<D(".125") else (-1 if center>D("3.875") else 0)
            if not (0<=lo<=center<=hi<=4 and hi>lo and r["direction"]==d and
                    (lo==center if d==1 else hi==center if d==-1 else lo<center<hi) and
                     0<r["samples"]==r["nfev"]<=25):
                raise ValueError("invalid sample bounds or step direction")
            rows.append(dict(id=c["id"],max_error=float(delta),direction=d,nfev=r["nfev"],
                             sample_min=str(lo),sample_max=str(hi)))
    return dict(scipy=out["scipy"],cases=rows)
