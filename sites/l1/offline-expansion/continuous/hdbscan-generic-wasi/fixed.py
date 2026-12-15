import hashlib, json, sys
import numpy as np
sys.path.insert(0, "/work/project.zip" if sys.platform == "wasi" else sys.argv[1])
from lx_hdbscan import hdbscan

def digest(x):
    return hashlib.sha256(json.dumps(x, separators=(",", ":"), allow_nan=False).encode()).hexdigest()

def run(x):
    a,p,s,c,t,m=hdbscan(x,10,4,algorithm="generic",metric="euclidean",gen_min_span_tree=True)
    n=len(x)
    children={}
    for parent,child,lam,size in c:
        children.setdefault(parent,[]).append(child)
    def leaves(node):
        return [int(node)] if node<n else sorted(i for child in children[node] for i in leaves(child))
    membership=sorted(sorted(np.flatnonzero(a==v).tolist()) for v in np.unique(a) if v>=0)
    return dict(n=n,noise=np.flatnonzero(a<0).tolist(),
      membership=digest(membership),probability=digest([round(float(v),8) for v in p]),
      persistence=sorted(round(float(v),8) for v in s),
      condensed=digest(sorted((leaves(u),leaves(v),round(float(w),8),int(k)) for u,v,w,k in c)),
      linkage=digest([round(float(v),8) for v in t[:,2]]),
      mst=digest(sorted(round(float(v),8) for v in m[:,2])),
      tree_rows=[len(c),len(t),len(m)])
rng=np.random.default_rng(8)
x=np.concatenate([rng.normal(center,.22,(32,2)) for center in [(0,0),(5,0),(0,5)]])
y=np.random.default_rng(13).permutation(np.vstack([x,[[-22,31],[25,25],[30,-30]]]))
print(json.dumps([run(x),run(y)],separators=(",", ":")))
