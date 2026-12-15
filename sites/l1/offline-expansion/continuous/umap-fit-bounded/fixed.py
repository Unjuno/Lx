import sys, numpy as np
sys.path.insert(0, '/work/project.zip' if sys.platform == 'wasi' else sys.argv[1])
from layout_port import optimize_layout_euclidean
from lx_kernels.umap import fuzzy_simplicial_set

def fit(x, *, seed=2, neighbors=5, epochs=32, a=1.57694346, b=.89506088):
    x=np.asarray(x)
    if (x.ndim != 2 or x.dtype.kind not in "fiu" or not 8 <= len(x) <= 48
        or not 1 <= x.shape[1] <= 8 or not np.isfinite(x).all()
        or np.max(np.abs(x)) > 1e6 or type(neighbors) is not int
        or not 3 <= neighbors <= min(12,len(x)-1)
        or type(epochs) is not int or not 10 <= epochs <= 48
        or not np.isfinite([a,b]).all() or min(a,b) <= 0):
        raise ValueError("unsupported dense UMAP fit profile")
    x=x.astype(np.float64)
    rng=np.random.RandomState(seed)
    d=np.sqrt(((x[:,None]-x[None,:])**2).sum(2))
    if np.any(d[~np.eye(len(x),dtype=bool)] < 1e-10):
        raise ValueError("input rows must be separated")
    i=d.argsort(axis=1)[:,:neighbors].astype(np.int32)
    g,_,_=fuzzy_simplicial_set(x,neighbors,rng,"euclidean",knn_indices=i,
                         knn_dists=np.take_along_axis(d,i,axis=1).astype(np.float32))
    g=g.tocoo()
    g.sum_duplicates()
    g.data[g.data < g.data.max()/epochs]=0
    g.eliminate_zeros()
    y=rng.uniform(-10,10,(len(x),2)).astype(np.float32)
    before=y.copy()
    y=(10*(y-y.min(0))/(y.max(0)-y.min(0))).astype(np.float32)
    tape=rng.randint(-2147483647,2147483646,3).astype(np.int64)
    steps=g.data.max()/g.data.astype(np.float64)
    out=optimize_layout_euclidean(y,y,g.row,g.col,epochs,len(x),steps,a,b,tape,move_other=True)
    return before,out,g.nnz

if __name__=="__main__":
    import hashlib, json
    def trustworthiness(x, y, *, n_neighbors):
        k=n_neighbors
        def ranks(a):
            d=((a[:,None]-a[None,:])**2).sum(2)
            np.fill_diagonal(d,np.inf)
            return np.argsort(d,axis=1)
        high=ranks(x)
        low=ranks(y)[:,:k]
        rank=np.argsort(high,axis=1)[np.arange(len(x))[:,None],low]+1
        penalty=np.maximum(rank-k,0).sum()
        return 1-2*penalty/(len(x)*k*(2*len(x)-3*k-1))
    rng=np.random.default_rng(15)
    x=np.repeat(np.array([[-6.,0,0,0],[6.,0,0,0],[0,8.,0,0]]),8,axis=0)
    x+=rng.normal(0,.12,x.shape)
    input_sha256=hashlib.sha256(x.astype('<f8').tobytes()).hexdigest()
    assert input_sha256 == 'ff4b0c614af6641d1707ad50103885d1254743700eb05208f8405c3e8c0363cf'
    before,out,edges=fit(x)
    a=trustworthiness(x,before,n_neighbors=4)
    b=trustworthiness(x,out,n_neighbors=4)
    print(json.dumps({'input_sha256':input_sha256,'edges':edges,'initial_trustworthiness':a,'final_trustworthiness':b,'embedding':out.tolist()},separators=(',',':')))
    assert np.isfinite(out).all() and b>.9 and b>a
    np.testing.assert_array_equal(out,fit(x)[1])
