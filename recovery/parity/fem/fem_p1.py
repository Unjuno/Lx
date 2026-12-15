import json,math
import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.linalg import spsolve

def solve(n):
    h=1.0/n
    k=np.zeros((n+1,n+1))
    f=np.zeros(n+1)
    for i in range(n):
        k[i:i+2,i:i+2]+=np.array([[1.,-1.],[-1.,1.]])/h
        f[i:i+2]+=h
    A=csr_matrix(k[1:n,1:n])
    u=np.zeros(n+1)
    u[1:n]=spsolve(A,f[1:n])
    residual=float(max(abs(A@u[1:n]-f[1:n])))
    x=np.arange(n+1)*h
    nodal=float(max(abs(u-x*(1-x))))
    l2=grad=0.
    q=math.sqrt(.6)
    for i in range(n):
        for t,w in ((-q,5/9),(0.,8/9),(q,5/9)):
            a=(t+1)/2
            p=(i+a)*h
            l2+=h*w/2*((1-a)*u[i]+a*u[i+1]-p*(1-p))**2
            grad+=h*w/2*((u[i+1]-u[i])/h-(1-2*p))**2
    return dict(n=n,nnz=int(A.nnz),peak=float(max(u)),nodal=nodal,residual=residual,l2=math.sqrt(l2),energy=math.sqrt(grad))
print(json.dumps([solve(8),solve(16)],sort_keys=True,allow_nan=False,separators=(',',':')))
