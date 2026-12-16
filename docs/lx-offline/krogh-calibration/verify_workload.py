"""Independent exact monomial coefficient system for mixed Hermite constraints."""
from fractions import Fraction as Q
from math import factorial

def row(x,k,n):
    return [Q(0) if j<k else Q(factorial(j),factorial(j-k))*x**(j-k) for j in range(n)]

def coefficients(xi,yi):
    n=len(xi); a=[]
    prev=None;k=0
    for x,y in zip(xi,yi,strict=True):
        t=Q(float(x));k=k+1 if t==prev else 0
        a.append(row(t,k,n)+[Q(float(y))]);prev=t
    for j in range(n):
        k=next(k for k in range(j,n) if a[k][j])
        a[k],a[j]=a[j],a[k]
        pivot=a[j][j]; a[j]=[v/pivot for v in a[j]]
        for k in range(n):
            if k!=j:
                g=a[k][j];a[k]=[v-g*w for v,w in zip(a[k],a[j],strict=True)]
    return [t[-1] for t in a]

def check(xi,yi,q,result):
    a=coefficients(xi,yi); n=len(a)
    errors=[]
    for k,computed in enumerate(result):
        err=[]
        for x,g in zip(q,computed,strict=True):
            ref=sum(c*v for c,v in zip(a,row(Q(float(x)),k,n),strict=True))
            d=abs(float(ref)-float(g))
            if d>2e-10*max(1.,abs(float(ref))):raise ValueError("Hermite oracle disagreement")
            err.append(d)
        errors.append(max(err,default=0.))
    if len(errors)!=3:raise ValueError("missing derivative order")
    return dict(coefficients=[str(t) for t in a],max_abs_by_derivative_order=errors)

def expected_refusal(c):
    xi=[Q(float(v)) for v in c["xi"]]
    yi=[Q(float(v)) for v in c["yi"]]
    q=[Q(float(v)) for v in c["query"]]
    if any(abs(x)>1 for x in xi) or any(abs(v)>10**6 for v in yi):return "normalize"
    sites=sorted(set(xi))
    if xi!=sorted(xi) or any(xi.count(x)>3 for x in sites):return "node-order-or-repeat"
    if len(sites)<2 or any(b-a<Q(1,128) for a,b in zip(sites,sites[1:])):return "site-separation"
    if any(x<sites[0] or x>sites[-1] for x in q):return "extrapolation"
    return None

def check_results(cases,out):
    if out.get("outcome")!="passed" or out.get("api_module")!="scipy.interpolate._polyint":
        raise ValueError("missing original SciPy Krogh")
    rows=[]
    for c,r in zip(cases,out["cases"],strict=True):
        if c["id"]!=r["id"]:raise ValueError("wrong fixture")
        reason=expected_refusal(c)
        if reason:
            if r!={"id":c["id"],"state":"refused","reason":reason}:raise ValueError("invalid input accepted or wrong refusal")
            rows.append(r)
        else:
            if r["state"]!="ok":raise ValueError("valid data refused")
            q=check(c["xi"],c["yi"],c["query"],r["derivatives"])
            rows.append(dict(id=c["id"],state="verified",**q))
    return dict(scipy=out["scipy"],cases=rows)
