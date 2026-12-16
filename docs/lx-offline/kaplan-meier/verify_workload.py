"""Compare original Kaplan–Meier outputs to risk-set counting with exact fractions."""
from fractions import Fraction
from math import exp,log,sqrt,isnan,isclose
from statistics import NormalDist

def bounds(s,g,method):
    s=float(s)
    if g is None or (s in (0.,1.) and method=="log-log"):
        return None,None
    z=NormalDist().inv_cdf(.975)*sqrt(float(g))
    if method=="linear":
        return max(0.,s-s*z),min(1.,s+s*z)
    q=log(-log(s)); e=z/abs(log(s))
    return exp(-exp(q+e)),exp(-exp(q-e))

from decimal import Decimal

def check_results(cases,out):
    if out.get("outcome")!="passed" or out.get("api_module")!="scipy.stats._survival":
        raise ValueError("missing original SciPy ECDF")
    refs=[]
    for c,r in zip(cases,out["cases"],strict=True):
        if c["id"]!=r["id"]:raise ValueError("wrong cohort")
        ev,ce,queries=c["events"],c["censored"],c["query"]
        t=sorted(set(ev+ce));s=Fraction(1);g=Fraction(0)
        risk=[];died=[];surv=[];inter={"linear":[],"log-log":[]}
        for ti in t:
            n=sum(x>=ti for x in ev+ce);d=ev.count(ti)
            s*=Fraction(n-d,n)
            g=None if d==n else g+Fraction(d,n*(n-d))
            risk.append(n);died.append(d);surv.append(s)
            for m in inter:inter[m].append(bounds(s,g,m))
        sample=[next((s for ti,s in zip(t[::-1],surv[::-1]) if ti<=q),1) for q in queries]
        if r["times"]!=t or r["risk"]!=risk or r["deaths"]!=died:raise ValueError("risk bookkeeping mismatch")
        err=[]
        def check(got,ref):
            if ref is None:
                if got is not None:raise ValueError("undefined bound was replaced")
                return
            if type(got) not in (float,int,Decimal) or not isclose(float(got),float(ref),rel_tol=2e-13,abs_tol=2e-15):
                raise ValueError("survival or interval mismatch")
            err.append(abs(float(got)-float(ref)))
        for got,reference in ((r["survival"],surv),(r["cdf"],[1-s for s in surv]),(r["query"],sample)):
            for a,b in zip(got,reference,strict=True):check(a,b)
        for name in inter:
            for ab,xy in zip(r["intervals"][name],inter[name],strict=True):
                for a,b in zip(ab,xy,strict=True):check(a,b)
        refs.append(dict(id=c["id"],max_error=max(err),risk=risk,deaths=died,survival=[str(s) for s in surv]))
    return dict(scipy=out["scipy"],cases=refs)
