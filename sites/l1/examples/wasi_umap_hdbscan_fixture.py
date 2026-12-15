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

"""Offline feasibility probe: bounded serial UMAP two-dimensional layout.

Only the old 96-row unlabelled recipe. Not a UMAP API or a production build.
"""
import hashlib,json,math,struct

A=1.7502249632754288
B=0.8420553925106006
EPOCHS=80

def clip(x):
    return 4.0 if x>4.0 else (-4.0 if x<-4.0 else x)

def next_negative(state,n):
    a,b,c=state
    a=((a&0xfffffffe)<<12 & 0xffffffff) ^ (((a<<13 & 0xffffffff)^a)>>19)
    b=((b&0xfffffff8)<<4  & 0xffffffff) ^ (((b<< 2 & 0xffffffff)^b)>>25)
    c=((c&0xfffffff0)<<17 & 0xffffffff) ^ (((c<< 3 & 0xffffffff)^c)>>11)
    state[:]=a,b,c
    value=(a^b^c)&0xffffffff
    return (value-0x100000000 if value>=0x80000000 else value)%n

def layout(graph,z,seeds,stop=EPOCHS):
    n=len(z)
    if n!=96 or not 1<=stop<=EPOCHS:
        raise ValueError('fixed old fixture only')
    d64=struct.Struct('<d');i64=struct.Struct('<q')
    states=[]
    for x,_ in z:
        code=i64.unpack(d64.pack(x))[0]
        states.append([s+code for s in seeds])
    e=[];wmax=max(graph.values())
    for (i,j), w in sorted(graph.items()):
        if w>=wmax/EPOCHS:
            gap=EPOCHS / f32(EPOCHS*f32(w/wmax))
            e.append((i,j,gap,gap/5))
    next_p=[edge[2] for edge in e];next_n=[edge[3] for edge in e]
    xx=[row[0] for row in z]; yy=[row[1] for row in z]
    alpha=1.;pcount=0;ncount=0
    for epoch in range(stop):
        for k,(i,j,pos_gap,neg_gap) in enumerate(e):
            if next_p[k]>epoch: continue
            x,y=xx[i],yy[i]
            u,v=xx[j],yy[j]
            dx,dy=f32(x-u),f32(y-v);r2=f32(f32(dx*dx)+f32(dy*dy))
            if r2>0:
                coeff=-2*A*B*r2**(B-1)/(A*r2**B+1)
                gx=alpha*clip(coeff*dx);gy=alpha*clip(coeff*dy)
                x,y=f32(x+gx),f32(y+gy)
                xx[j],yy[j]=f32(u-gx),f32(v-gy)
            next_p[k]+=pos_gap;pcount+=1
            negatives=int((epoch-next_n[k])/neg_gap)
            state=states[i]
            for _ in range(negatives):
                j=next_negative(state,n)
                dx,dy=f32(x-xx[j]),f32(y-yy[j])
                r2=f32(f32(dx*dx)+f32(dy*dy))
                if r2>0:
                    coeff=2*B/((.001+r2)*(1+A*r2**B))
                    x,y=f32(x+alpha*clip(coeff*dx)),f32(y+alpha*clip(coeff*dy))
            xx[i],yy[i]=x,y
            next_n[k]+=negatives*neg_gap;ncount+=negatives
        alpha=1.-epoch/EPOCHS
    return list(zip(xx,yy)),(len(e),pcount,ncount)

def trustworthiness(X,Y,k=5):
    n=len(X);penalty=0
    for i in range(n):
        others=[j for j in range(n) if i!=j]
        original=sorted(others,key=lambda j:math.dist(X[i],X[j]))
        embedded=sorted(others,key=lambda j:math.dist(Y[i],Y[j]))[:k]
        rank={v:j+1 for j,v in enumerate(original)}
        penalty+=sum(max(0,rank[j]-k) for j in embedded)
    return 1-2*penalty/(n*k*(2*n-3*k-1))

def accept():
    import numpy as np
    rng=np.random.default_rng(11)
    centers=np.array([[-7,0,0,0,0,0],[7,0,0,0,0,0],[0,9,0,0,0,0]],dtype=float)
    X=np.repeat(centers,32,axis=0)+rng.normal(0,.18,(96,6))
    W,rho,sigma=fuzzy_graph(X.tolist())
    R=np.random.RandomState(11)
    init=R.uniform(-10,10,(96,2)).astype(np.float32)
    seeds=R.randint(-2147483647,2147483646,3).tolist()
    init=(10*(init-init.min(axis=0))/(init.max(axis=0)-init.min(axis=0))).astype(np.float32)
    Y,counts=layout(W,init.tolist(),seeds)
    labels,probs=fit(Y,min_cluster_size=10,min_samples=4)
    shape=[len(Y),len(Y[0])]
    tw=trustworthiness(X.tolist(),Y)
    perfect=all((labels[i]==labels[j])==(i//32==j//32) for i in range(96) for j in range(i))
    packed=np.asarray(Y,dtype='<f4').tobytes()
    report=dict(shape=shape,numpy=np.__version__,clusters=len(set(labels)-{-1}),noise=labels.count(-1),
       ari=1.0 if perfect else None,trustworthiness=tw,positive=counts[1],negative=counts[2],
       edges_after_threshold=counts[0],fixture_sha256=hashlib.sha256(X.astype('<f8').tobytes()).hexdigest(),
       embedding_sha256=hashlib.sha256(packed).hexdigest(),scope='bounded_candidate_no_api_compatibility')
    print(json.dumps(report,separators=(',',':'),allow_nan=False))

accept()
