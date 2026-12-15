"""Bounded dense Euclidean HDBSCAN*, EOM with no root selection.

Different from package API: no HDBSCAN objects, no duplicates/missing data,
approximate MST, leaf mode, precomputed metric, outlier scoring or prediction.
The cluster stability integral is sum(size*(exit_lambda-birth_lambda)).
"""
import math

MAX_ROWS=128
MAX_DIM=8

def fit(X, *, min_samples=4, min_cluster_size=10):
    """Return labels (-1 for noise) and membership strengths. min_samples excludes self."""
    if not isinstance(X,(list,tuple)) or not 2<=len(X)<=MAX_ROWS:
        raise ValueError('expected 2..128 finite rows')
    n=len(X)
    if type(min_samples) is not int or not 1<=min_samples<n:
        raise ValueError('min_samples outside dataset')
    if type(min_cluster_size) is not int or not 2<=min_cluster_size<=n:
        raise ValueError('min_cluster_size outside dataset')
    if not isinstance(X[0],(list,tuple)) or not 1<=len(X[0])<=MAX_DIM:
        raise ValueError('expected 1..8 coordinates')
    d=len(X[0])
    rows=[]
    for row in X:
        if not isinstance(row,(list,tuple)) or len(row)!=d or any(
            type(x) not in (int,float) or not -1e100<=x<=1e100 for x in row
        ):
            raise ValueError('unexpected row or coordinate')
        rows.append(tuple(map(float,row)))
    D=[[0.0]*n for _ in rows]
    for i in range(n):
        for j in range(i+1,n):
            distance=math.dist(rows[i],rows[j])
            if distance<1e-100:
                raise ValueError('duplicate or nearly identical coordinates')
            D[i][j]=D[j][i]=distance
    core=[sorted(row)[min_samples] for row in D]
    edges=sorted((max(core[i],core[j],D[i][j]),i,j) for i in range(n) for j in range(i+1,n))
    # Kruskal edge insertions give the exact single-linkage hierarchy.
    representative=list(range(2*n-1));members=[None]*(2*n-1);size=[1]*n
    for i in range(n): members[i]=(i,)
    link=[]
    def find(i):
        while i!=representative[i]:
            representative[i]=representative[representative[i]]
            i=representative[i]
        return i
    for w,i,j in edges:
        a,b=find(i),find(j)
        if a==b:
            continue
        parent=n+len(link)
        representative[a]=representative[b]=parent
        link.append((a,b,1.0/w))
        size.append(size[a]+size[b])
        members[parent]=members[a]+members[b]
        if len(link)==n-1:
            break
    # Condense: retain a cluster's identity when just one valid child survives.
    birth=[0.]; death=[0.]; stability=[0.]; cmembers=[members[-1]]
    cchildren=[[]]; departures=[0.]*n
    def record(c,end,count):
        stability[c]+=count*(end-birth[c])
        death[c]=max(death[c],end)
    def visits(node,c):
        left,right,level=link[node-n]
        children=(left,right)
        substantial=[child for child in children if size[child]>=min_cluster_size]
        if len(substantial)==2:
            for child in substantial:
                record(c,level,size[child])
                next_c=len(cchildren)
                cchildren[c].append(next_c)
                cchildren.append([]);birth.append(level);death.append(level)
                stability.append(0.);cmembers.append(members[child])
                visits(child,next_c)
        else:
            for child in children:
                if child in substantial:
                    continue
                record(c,level,size[child])
                for i in members[child]:
                    departures[i]=level
            if substantial:
                visits(substantial[0],c)
    visits(2*n-2,0)
    # EOM: for each non-root branch choose either its own excess mass
    # or the sum of the optimally selected children; never both.
    def eom(c):
        children=[eom(ch) for ch in cchildren[c]]
        combined=sum(score for score,_ in children)
        if c and stability[c]>=combined:
            return stability[c],[c]
        return combined,[j for _,results in children for j in results]
    _,selected=eom(0)
    labels=[-1]*n;strength=[0.]*n
    for label,c in enumerate(sorted(selected,key=lambda j:min(cmembers[j]))):
        for i in cmembers[c]:
            labels[i]=label
            strength[i]=min(departures[i],death[c])/death[c]
    return labels,strength

def historical_fixture():
    import hashlib,json
    import numpy as np
    rng=np.random.default_rng(8)
    X=np.repeat(np.array([[-5.,0.],[5.,0.],[0.,7.]]),32,axis=0)+rng.normal(0,.2,(96,2))
    labels,probabilities=fit(X.tolist())
    packed=X.astype('<f8').tobytes()
    report=dict(shape=list(X.shape),numpy=np.__version__,fixture_sha256=hashlib.sha256(packed).hexdigest(),
       clusters=len(set(labels)-{-1}),noise=labels.count(-1),labels=labels,probabilities=probabilities)
    print(json.dumps(report,separators=(',',':'),allow_nan=False))

if __name__=='__main__':
    historical_fixture()
