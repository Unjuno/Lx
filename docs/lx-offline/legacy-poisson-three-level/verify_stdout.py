"""Independent tensor-sine oracle for the old three-level P1 experiment.
The reference uses the exact load integral, not the guest's degree-five quadrature.
"""
from functools import lru_cache
from math import sin,cos,sqrt,pi,fsum,isfinite
import json
import sys

@lru_cache
def spectral(depth):
    N=2**depth
    h=1/N
    sinc=lambda t: sin(t)/t
    scale=pi*pi*h*h*sinc(pi*h/2)**2
    fast=sinc(pi*h)
    n=N-1
    f=[[scale*(fast*cos(pi*h*(i-j))-cos(pi*h*(i+j)))
        for j in range(1,N)] for i in range(1,N)]
    s=[[sin(pi*i*k/N) for i in range(1,N)] for k in range(1,N)]
    eig=[2-2*cos(pi*k/N) for k in range(1,N)]
    fx=[[fsum(s[k][i]*f[i][j] for i in range(n)) for j in range(n)] for k in range(n)]
    coeff=[[4*h*h*fsum(fx[k][j]*s[l][j] for j in range(n))/(eig[k]+eig[l])
            for l in range(n)] for k in range(n)]
    ux=[[fsum(s[k][i]*coeff[k][l] for k in range(n)) for l in range(n)] for i in range(n)]
    u=[[fsum(ux[i][l]*s[l][j] for l in range(n)) for j in range(n)] for i in range(n)]
    values=[(i,j,u[i][j]) for i in range(n) for j in range(n)]
    squared=fsum(v*v*h*h/2 for i,j,v in values)
    squared+=fsum(v*u[I][J]*h*h/6 for i,j,v in values
                  for I,J in ((i+1,j),(i,j+1),(i+1,j-1)) if 0<=I<n and 0<=J<n)
    mixed=fsum(v*f[i][j] for i,j,v in values)/(2*pi*pi)
    return sqrt(fsum((squared,-2*mixed,0.25))),[u[N//2-1][N//2-1],u[N//4-1][N//2-1],u[0][n-1]]

def demand(ok,why):
    if not ok:raise ValueError(why)

def numeric(v):
    demand(type(v) in (int,float) and isfinite(v),"not a finite JSON number")
    return v

def duplicate_safe(items):
    d={}
    for k,v in items:
        demand(k not in d,"duplicated field")
        d[k]=v
    return d

def verify(raw):
    demand(type(raw) is bytes and 0<len(raw)<=1800,"wrong output length")
    q=json.loads(raw,object_pairs_hook=duplicate_safe)
    demand(type(q) is dict and set(q)=={"schema","case","scikit-fem","scipy","numpy","rows","ratios"}
           and type(q["schema"]) is int and q["schema"]==1 and q["case"]=="poisson-fem" and q["scikit-fem"]=="11.0.0",
           "wrong legacy case/version")
    data=q["rows"]; ratios=q["ratios"]
    demand(type(data) is list and len(data)==3 and type(ratios) is list and len(ratios)==2,"wrong refinement count")
    refs=[]; discrepancy=[]; quantities=[]; checked_ratio=0
    for original,n in zip(data,(3,4,5),strict=True):
        demand(type(original) is dict and set(original)=={"refinement","dofs","probes","l2_error","relative_residual"}
           and type(original["refinement"]) is int and original["refinement"]==n
           and type(original["dofs"]) is int and original["dofs"]==(2**n+1)**2,"incorrect grid")
        exact,p=spectral(n)
        quantities.append(numeric(original["l2_error"]))
        demand(0<quantities[-1]<1 and 0<=numeric(original["relative_residual"])<1e-9,"old error/residual bounds")
        row=original["probes"]
        demand(type(row) is list and len(row)==3,"missing fixed node probes")
        dd=abs(quantities[-1]-exact)
        dp=max(abs(numeric(a)-b) for a,b in zip(row,p,strict=True))
        demand(dd<2e-6 and dp<1e-6,"independent exact-load spectrum mismatch")
        discrepancy.append((dd,dp))
        refs.append(exact)
    for a,x,y in zip(ratios,quantities[:-1],quantities[1:],strict=True):
        p=x/y
        demand(numeric(a)>3.3 and abs(a-p)<1e-12,"ratio mismatch")
        checked_ratio+=1
    demand(quantities[-1]<0.002,"fine mesh error")
    return {"levels":3,"dofs":[81,289,1089],"probes":9,"checked_ratios":checked_ratio,
            "exact_load_reference_l2":refs,
            "largest_l2_disagreement":max(d[0] for d in discrepancy),
            "largest_node_disagreement":max(d[1] for d in discrepancy)}

if __name__=="__main__":
    print(json.dumps(verify(sys.stdin.buffer.read(1801)),sort_keys=True))
