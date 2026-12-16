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

def check_results(cases,out):
    if out.get("outcome")!="passed" or out.get("api_module")!="scipy.stats._survival":
        raise ValueError("missing original SciPy logrank")
    items=[]
    for c,r in zip(cases,out["cases"],strict=True):
        x,y=c["x"],c["y"]; xe,xc=x; ye,yc=y
        risk=[[t,sum(v>=t for v in xe+xc),sum(v>=t for v in ye+yc),xe.count(t)+ye.count(t)]
              for t in sorted(set(xe+ye))]
        if c["id"]!=r["id"] or r["risk"]!=risk:
            raise ValueError("risk counts or cohort mismatch")
        e,v,z,p=reference(x,y,c["alternative"])
        row=dict(id=c["id"],expected=str(e),variance=str(v),risk=risk)
        if not v:
            if (r["state"],r["z"],r["pvalue"])!=("undefined",None,None):
                raise ValueError("invented zero-variance inference")
        elif (r["state"]!="ok" or not isclose(float(r["z"]),z,rel_tol=2e-13,abs_tol=2e-15)
              or not isclose(float(r["pvalue"]),p,rel_tol=2e-13,abs_tol=2e-15)):
            raise ValueError("p-value/statistic mismatch")
        else:row["max_error"]=max(abs(float(r["z"])-z),abs(float(r["pvalue"])-p))
        items.append(row)
    return dict(scipy=out["scipy"],cases=items)
