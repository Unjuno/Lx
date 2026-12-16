"""Independent exact oracle for a fixed RBF GP (no SciPy or sklearn)."""
from fractions import Fraction as F
from math import log, pi, sqrt

X = (-1, 0, 1)
Q = (-2, 0, 2, 3, 2)
Y = (F(1), -F(3,4), F(5,2))
NOISE = (F(1,8), F(1,4), F(1,2))


def kernel(a,b):
    return F(1, 2**((a-b)**2))


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def inverse_det(A):
    n=len(A)
    M=[list(row)+[F(i==j) for j in range(n)] for i,row in enumerate(A)]
    det=F(1)
    for i in range(n):
        pivot=M[i][i]
        if not pivot:
            raise ValueError("unexpected zero pivot")
        det*=pivot
        M[i]=[q/pivot for q in M[i]]
        for j in range(n):
            if i!=j:
                w=M[j][i]
                M[j]=[p-w*q for p,q in zip(M[j],M[i])]
    return [row[n:] for row in M],det


def expected():
    A=[[kernel(i,j)+(NOISE[a] if a==b else 0) for b,j in enumerate(X)]
       for a,i in enumerate(X)]
    inv,det=inverse_det(A)
    weights=[dot(row,Y) for row in inv]
    C=[[kernel(q,x) for x in X] for q in Q]
    mean=[dot(c,weights) for c in C]
    cov=[[kernel(q,r)-dot(a,[dot(row,b) for row in inv])
          for r,b in zip(Q,C)] for q,a in zip(Q,C)]
    lml=-.5*(float(dot(Y,weights))+log(float(det))+len(X)*log(2*pi))
    return dict(mean=list(map(float,mean)),cov=[list(map(float,row)) for row in cov],
                std=[sqrt(float(cov[i][i])) for i in range(len(Q))],lml=lml,
                det=str(det))
