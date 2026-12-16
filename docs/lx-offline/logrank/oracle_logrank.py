"""Compute independent exact risk-set expected deaths and conditional variance."""
from fractions import Fraction
from math import erfc,sqrt,isfinite,isclose

def reference(x,y,alt):
    xevent,xcens=x; yevent,ycens=y
    expectation=Fraction(0); variance=Fraction(0)
    for t in set(xevent+yevent):
        at_x=sum(q>=t for q in xevent+xcens)
        at_y=sum(q>=t for q in yevent+ycens)
        n=at_x+at_y; deaths=xevent.count(t)+yevent.count(t)
        expectation+=Fraction(at_x*deaths,n)
        if n>1:variance+=Fraction(at_x*at_y*deaths*(n-deaths),n*n*(n-1))
    if not variance:return expectation,variance,None,None
    z=float(len(xevent)-expectation)/sqrt(float(variance))
    p=erfc(abs(z)/sqrt(2)) if alt=="two-sided" else .5*erfc((z if alt=="greater" else -z)/sqrt(2))
    return expectation,variance,z,p

def certify(x,y,alt,result):
    e,v,z,p=reference(x,y,alt)
    if not v:
        if isfinite(result.statistic) or isfinite(result.pvalue):raise ValueError("invented finite inference")
        return dict(expected=str(e),variance="0",state="undefined")
    err=max(abs(result.statistic-z),abs(result.pvalue-p))
    if not (isclose(result.statistic,z,rel_tol=2e-13,abs_tol=2e-15) and
            isclose(result.pvalue,p,rel_tol=2e-13,abs_tol=2e-15)):
        raise ValueError("independent log-rank mismatch")
    return dict(expected=str(e),variance=str(v),state="verified",max_error=err,z=z,p=p)
