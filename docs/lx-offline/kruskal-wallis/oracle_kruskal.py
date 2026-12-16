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

def certify(groups,result):
    q=reference(groups)
    if q["state"]=="undefined":
        if any(map(isfinite,(result.statistic,result.pvalue))):raise ValueError("invented all-tied inference")
        return q
    h=float(Fraction(q["h"]));p=q["p"]
    if not (isclose(result.statistic,h,rel_tol=2e-13,abs_tol=3e-14) and
            isclose(result.pvalue,p,rel_tol=2e-13,abs_tol=3e-14)):
        raise ValueError("Kruskal–Wallis statistical mismatch")
    q["max_error"]=max(abs(float(result.statistic)-h),abs(float(result.pvalue)-p))
    return q
