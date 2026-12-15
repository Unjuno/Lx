import numpy as np
from scipy.spatial.distance import cdist
from scipy.sparse.csgraph import minimum_spanning_tree
from sklearn.cluster import HDBSCAN
from sklearn.cluster._hdbscan._tree import _condense_tree
from sklearn.metrics import adjusted_rand_score
from lx_hdbscan import hdbscan

def verify(x, nnoise):
    a, p, persistence, c, t, m = hdbscan(x, 10, 4, algorithm="generic",
                                            metric="euclidean", gen_min_span_tree=True)
    n = len(x)
    reference = HDBSCAN(min_cluster_size=10,min_samples=5,algorithm="brute",copy=True).fit(x)
    assert adjusted_rand_score(a, reference.labels_) == 1.0
    assert (a == -1).sum() == nnoise
    assert np.array_equal(a == -1, reference.labels_ == -1)
    np.testing.assert_allclose(p, reference.probabilities_, atol=1e-10, rtol=0)
    assert len(persistence) == len(np.unique(a[a>=0]))
    st = reference._single_linkage_tree_
    np.testing.assert_allclose(t[:,2], st["value"], atol=1e-10, rtol=0)
    sc = _condense_tree(st, 10)
    def canonical(tree):
        children = {}
        for parent, child, lam, size in tree:
            children.setdefault(parent, []).append((child, lam, size))
        def leaves(node):
            if node < n:
                return (node,)
            return tuple(sorted(leaf for child, _, _ in children[node] for leaf in leaves(child)))
        return sorted((leaves(parent), leaves(child), round(float(lam),8), size)
                      for parent, child, lam, size in tree)
    assert canonical(c) == canonical(sc)
    d=cdist(x,x)
    k=np.partition(d,4,axis=1)[:,4]
    w=np.maximum(np.maximum(d,k[:,None]),k[None,:]); np.fill_diagonal(w,0)
    np.testing.assert_allclose(np.sort(m[:,2]),np.sort(minimum_spanning_tree(w).data),
                               atol=1e-10, rtol=0)
    u,v=m[:,:2].astype(int).T
    np.testing.assert_allclose(m[:,2],w[u,v],atol=1e-10,rtol=0)
    assert hdbscan(x,10,4,algorithm="generic",metric="euclidean")[-1] is None
    print(n, nnoise, len(c), len(t), len(m))

rng=np.random.default_rng(8)
x=np.concatenate([rng.normal(center,.22,(32,2)) for center in [(0,0),(5,0),(0,5)]])
verify(x,0)
verify(np.random.default_rng(13).permutation(np.vstack([x,[[-22,31],[25,25],[30,-30]]])),3)
for bad in [{"metric":"cosine"},{"algorithm":"best"},{"alpha":2.0},{"gen_min_span_tree":1}]:
    opts={"metric":"euclidean","algorithm":"generic"} | bad
    try:
        hdbscan(x,**opts)
    except (NotImplementedError,TypeError):
        continue
    raise AssertionError(bad)
print("4 unsupported options rejected")
