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
