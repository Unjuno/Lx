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

def check(events,censored,query,result):
    sf=result.sf
    t=sorted(set(events+censored))
    ss=[]; intervals={"linear":[],"log-log":[]}; g=Fraction(0); s=Fraction(1)
    risk=[]; deaths=[]
    for ti in t:
        n=sum(u>=ti for u in events+censored); d=events.count(ti)
        s*=Fraction(n-d,n)
        g=None if n==d else (g+Fraction(d,n*(n-d)) if g is not None else None)
        ss.append(s); risk.append(n); deaths.append(d)
        for method in intervals: intervals[method].append(bounds(s,g,method))
    def compare(got,expected):
        for a,b in zip(got,expected,strict=True):
            if b is None:
                if not isnan(a):raise AssertionError("expected upstream undefined endpoint")
            elif not isclose(float(a),float(b),rel_tol=2e-13,abs_tol=2e-15):
                raise AssertionError((a,b))
    compare(sf.quantiles,t); compare(sf._n,risk); compare(sf._d,deaths)
    compare(sf.probabilities,ss); compare(result.cdf.probabilities,[1-s for s in ss])
    compare(sf.evaluate(query),[next((s for ti,s in zip(t[::-1],ss[::-1]) if ti<=u),1) for u in query])
    for method,expected in intervals.items():
        limits=sf.confidence_interval(.95,method=method)
        compare(limits.low.probabilities,[x[0] for x in expected])
        compare(limits.high.probabilities,[x[1] for x in expected])
    return {"risk":risk,"deaths":deaths,"survival":[str(s) for s in ss]}
