"""Private bounded distance adapter, not a scipy.spatial implementation."""
import numpy as np


def cdist(x,y,metric):
    if (metric!="sqeuclidean" or x.ndim!=2 or y.ndim!=2 or x.shape[1]!=y.shape[1]
            or not 1<=len(x)<=32 or not 1<=len(y)<=32 or not 1<=x.shape[1]<=4):
        raise ValueError("unsupported fixed RBF distance")
    diff=np.asarray(x,dtype=np.float64)[:,None,:]-np.asarray(y,dtype=np.float64)[None,:,:]
    return np.sum(diff*diff,axis=-1)


def pdist(x,metric):
    matrix=cdist(x,x,metric)
    return matrix[np.triu_indices(len(x),1)]


def squareform(x):
    if x.ndim!=1 or x.size>496:
        raise ValueError("expected condensed squared distances")
    n=1
    while n*(n-1)//2 < x.size:
        n+=1
    if n*(n-1)//2!=x.size:
        raise ValueError("nontriangular condensed array")
    out=np.zeros((n,n),dtype=x.dtype)
    i,j=np.triu_indices(n,1)
    out[i,j]=x
    out[j,i]=x
    return out
