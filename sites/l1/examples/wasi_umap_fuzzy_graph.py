"""Bounded UMAP 0.5.7-style dense Euclidean neighborhood graph only.

No embedding, optimization, transform, approximate NN, missing data or labels.
"""
import math
import struct

F32=struct.Struct('<f')
def f32(x):
    return F32.unpack(F32.pack(x))[0]

def fuzzy_graph(X,n_neighbors=10):
    """Return symmetric fuzzy-union edges, local connectivity rho, bandwidth sigma."""
    if not isinstance(X,(list,tuple)) or not 2<=len(X)<=128:
        raise ValueError('expected 2..128 rows')
    n=len(X)
    if type(n_neighbors) is not int or not 2<=n_neighbors<=min(n,16):
        raise ValueError('invalid number of neighbors')
    if not isinstance(X[0],(list,tuple)) or not 1<=len(X[0])<=8:
        raise ValueError('expected 1..8 coordinates')
    d=len(X[0]);rows=[]
    for x in X:
        if not isinstance(x,(list,tuple)) or len(x)!=d or any(
            type(v) not in (int,float) or not -1e6<=v<=1e6 for v in x
        ):
            raise ValueError('invalid coordinate')
        rows.append(tuple(map(f32,x)))
    if len(set(rows))!=n:
        raise ValueError('duplicate float32 input rows')
    distances=[[0.]*n for _ in rows]
    for i in range(n):
        for j in range(i+1,n):
            distances[i][j]=distances[j][i]=f32(math.dist(rows[i],rows[j]))

    target=math.log2(n_neighbors)
    directed={};rhos=[];sigmas=[]
    for i,row in enumerate(distances):
        nearest=sorted(range(n),key=row.__getitem__)[:n_neighbors]
        # Self-distance is zero, so nearest[0] is the unique self entry.
        rho=row[nearest[1]]
        deltas=[f32(row[j]-rho) for j in nearest[1:]]
        lower=0.;upper=math.inf;scale=1.
        for _ in range(64):
            mass=sum(math.exp(-v/scale) if v>0 else 1.0 for v in deltas)
            if abs(mass-target)<1e-5: break
            if mass>target: upper=scale
            else: lower=scale
            scale=scale*2 if math.isinf(upper) else (upper+lower)*.5
        sigma=f32(max(scale,.001*sum(row[j] for j in nearest)/n_neighbors))
        rhos.append(rho);sigmas.append(sigma)
        for j,v in zip(nearest[1:],deltas,strict=True):
            w=f32(math.exp(f32(-v/sigma))) if v>0 else 1.
            if w:
                directed[i,j]=w
    edges={}
    for i,j in directed:
        a,b=directed[i,j],directed.get((j,i),0.)
        w=min(1.,f32(f32(a+b)-f32(a*b)))
        if w:
            edges[i,j]=edges[j,i]=w
    return edges,rhos,sigmas

def historical_graph_fixture():
    import hashlib,json
    import numpy as np
    rng=np.random.default_rng(11)
    centers=np.array([[-7,0,0,0,0,0],[7,0,0,0,0,0],[0,9,0,0,0,0]],dtype=float)
    X=np.repeat(centers,32,axis=0)+rng.normal(0,.18,(96,6))
    W,rho,sigma=fuzzy_graph(X.tolist(),10)
    wire=b''.join(struct.pack('<HHf',i,j,w) for (i,j),w in sorted(W.items()))
    report=dict(scope='fuzzy_graph_only_no_embedding',shape=list(X.shape),n_neighbors=10,
       numpy=np.__version__,fixture_sha256=hashlib.sha256(X.astype('<f8').tobytes()).hexdigest(),
       edges=len(W),cross_synthetic_group_edges=sum(i//32!=j//32 for i,j in W),
       graph_sha256=hashlib.sha256(wire).hexdigest(),sigma_range=[min(sigma),max(sigma)])
    print(json.dumps(report,separators=(',',':'),allow_nan=False))

if __name__=='__main__':
    historical_graph_fixture()
