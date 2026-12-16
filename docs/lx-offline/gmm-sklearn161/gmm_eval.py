import numpy as np
def evaluate(cls,d):
    x,h=(np.asarray(d[k],dtype=float) for k in ("train","hold"))
    params=dict(n_components=2,covariance_type="diag",init_params="random", n_init=1, random_state=0,
                means_init=np.array([[-4.,0.],[4.,0.]]),weights_init=np.array([.5,.5]),
                precisions_init=np.array([[.5,5.],[.5,5.]]),tol=1e-12,max_iter=100)
    m=cls(reg_covar=.2,**params).fit(x)
    order=np.argsort(m.means_[:,0])
    assert np.array_equal(order,[0,1])
    try:
        cls(reg_covar=0.,**params).fit(x)
    except ValueError as err:
        refused="ill-defined empirical covariance" in str(err)
    else:
        refused=False
    return dict(means=m.means_.tolist(),weights=m.weights_.tolist(),var=m.covariances_.tolist(),
                probs=m.predict_proba(h).tolist(),density=m.score_samples(h).tolist(),
                labels=m.predict(h[[0,1,3,4,5]]).tolist(),converged=bool(m.converged_),
                iterations=int(m.n_iter_),refused=refused)
