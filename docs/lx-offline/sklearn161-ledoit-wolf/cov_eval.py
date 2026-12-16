"""Score held-out points with explicit Mahalanobis quadratic form."""
import numpy as np
def eval_covariance(LedoitWolf,fixture):
    x=np.array(fixture["rows"],dtype=np.float64)
    h=np.array(fixture["heldout"],dtype=np.float64)
    out=[]
    for n in fixture["blocks"]:
        model=LedoitWolf(block_size=n,store_precision=True,assume_centered=False).fit(x)
        p=model.get_precision()
        z=h-model.location_
        scores=np.sum((z@p)*z,axis=1)
        out.append(dict(block=n,shrinkage=float(model.shrinkage_),mean=model.location_.tolist(),
                        covariance=model.covariance_.tolist(),precision=p.tolist(),
                        heldout_scores=scores.tolist(),ascending_index=np.argsort(scores,kind="stable").tolist()))
    return out
