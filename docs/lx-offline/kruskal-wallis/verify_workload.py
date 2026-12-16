"""Independent rational midranks and exact analytic chi-square tails (df 1 or 2)."""
from fractions import Fraction
from collections import Counter
from math import erfc,exp,sqrt,isclose,isfinite

def reference(groups):
    if len(groups) not in (2,3) or any(not g for g in groups):raise ValueError("two or three nonempty groups required")
    data=[v for a in groups for v in a]; n=len(data); freq=Counter(data)
    ranks=[sum((Fraction(2*(1+sum(v<u for v in data))+freq[u]-1,2) for u in a),Fraction(0)) for a in groups]
    # Algebraically independent quadratic about the overall mean midrank.
    c=1-Fraction(sum(q*(q*q-1) for q in freq.values()),n*(n*n-1))
    if c==0:return dict(state="undefined",tie="0",ranks=[str(v) for v in ranks])
    h=12*sum((r-len(g)*Fraction(n+1,2))**2/len(g) for r,g in zip(ranks,groups,strict=True))/((n+1)*n*c)
    p=erfc(sqrt(float(h)/2)) if len(groups)==2 else exp(-float(h)/2)
    return dict(state="verified",tie=str(c),ranks=[str(v) for v in ranks],h=str(h),p=p)

def check_results(cases,out):
    if out.get("outcome")!="passed" or out.get("api_module")!="scipy.stats._stats_py":
        raise ValueError("missing original SciPy Kruskal–Wallis")
    rows=[]
    for c,r in zip(cases,out["cases"],strict=True):
        if c["id"]!=r["id"]:raise ValueError("wrong fixture")
        q=reference(c["groups"])
        if q["state"]=="undefined":
            if (r["state"],r["h"],r["pvalue"])!=("undefined",None,None):
                raise ValueError("invented all-tied inference")
        else:
            h=float(Fraction(q["h"]));p=q["p"]
            if r["state"]!="ok" or not (isclose(float(r["h"]),h,rel_tol=2e-13,abs_tol=3e-14)
                                 and isclose(float(r["pvalue"]),p,rel_tol=2e-13,abs_tol=3e-14)):
                raise ValueError("Kruskal–Wallis statistic/tail mismatch")
            q["max_error"]=max(abs(float(r["h"])-h),abs(float(r["pvalue"])-p))
        rows.append(dict(id=c["id"],**q))
    return dict(scipy=out["scipy"],cases=rows)
