"""Bounded one-dimensional RBF Gaussian-process regression using NumPy.

Fixed zero mean and supplied hyperparameters. The returned variance is latent
variance, excluding future measurement noise. This is not sklearn GP API.
"""
import json
import math
import sys

import numpy as np


def _vector(values, name, limit):
    a=np.asarray(values)
    if a.dtype.kind not in "fiu" or a.ndim!=1 or not 1<=a.size<=limit:
        raise ValueError(f"{name} must be a real vector of length 1..{limit}")
    a=a.astype(np.float64, copy=False)
    if not np.isfinite(a).all():
        raise ValueError(f"{name} must be finite float64")
    return a


def _positive(value, name):
    a=np.asarray(value)
    if a.ndim!=0 or a.dtype.kind not in "fiu":
        raise ValueError(f"{name} must be a positive finite scalar")
    val=float(a)
    if not math.isfinite(val) or val<=0.0:
        raise ValueError(f"{name} must be a positive finite scalar")
    return val


def gp_rbf_1d(train_x, train_y, query_x, *, length_scale, signal_variance, noise_variance):
    """Return (posterior_mean, latent_variance, log_marginal_likelihood).

    At most 128 training observations and 256 queries. Supplied noise variance
    must be positive and large enough for the training covariance to factor
    without implicit jitter. Coordinates can be unsorted or repeated.
    """
    x=_vector(train_x,"train_x",128)
    y=_vector(train_y,"train_y",128)
    q=_vector(query_x,"query_x",256)
    if x.shape!=y.shape:
        raise ValueError("train_x and train_y lengths differ")
    scale=_positive(length_scale,"length_scale")
    signal=_positive(signal_variance,"signal_variance")
    noise=_positive(noise_variance,"noise_variance")

    def kernel(u,v):
        delta=(u[:,None]-v[None,:])/scale
        return signal*np.exp(-0.5*np.square(delta))

    try:
        with np.errstate(over="raise", invalid="raise", divide="raise"):
            train=kernel(x,x)
            cross=kernel(x,q)
            train[np.diag_indices(x.size)]+=noise
            lower=np.linalg.cholesky(train)
            # L whitened targets and cross-covariance; no explicit K inverse.
            solved=np.linalg.solve(lower,np.column_stack((y,cross)))
            white_y,white_cross=solved[:,0],solved[:,1:]
            mean=white_cross.T@white_y
            latent_variance=signal-np.einsum("ij,ij->j",white_cross,white_cross)
            log_normalizer=sum(math.log(float(z)) for z in np.diag(lower))
            logp=-0.5*(float(white_y@white_y)+2*log_normalizer+x.size*math.log(2*math.pi))
    except np.linalg.LinAlgError as error:
        raise ValueError("training covariance does not factor without jitter") from error
    except FloatingPointError as error:
        raise ValueError("unrepresentable float64; rescale coordinates or inputs") from error

    tolerance=64*x.size*np.finfo(np.float64).eps*signal
    if (not np.isfinite(mean).all() or not np.isfinite(latent_variance).all()
            or not math.isfinite(logp) or np.any(latent_variance < -tolerance)):
        raise ValueError("non-finite or inconsistent posterior")
    return mean,np.maximum(latent_variance,0.0),logp


if __name__=="__main__":
    mean,variance,logp=gp_rbf_1d([-1,1],[0.6,1.4],[-1,0,0.5,1,3],
                               length_scale=0.8,signal_variance=1.7,noise_variance=0.15)
    assert np.allclose(mean,[.5558624518254537,.8087698153223521,1.127871557940336,
                             1.2882685170224628,.055638770014378766],rtol=0,atol=2e-14)
    assert np.allclose(variance,[.13781797994401646,1.0705209341376518,.6126647645891885,
                                 .13781797994401646,1.6969794143728638],rtol=0,atol=2e-14)
    assert abs(logp-(-3.061935674749713))<2e-14
    out={"mean":[round(float(v),12) for v in mean],
         "variance":[round(float(v),12) for v in variance],
         "log_marginal_likelihood":round(logp,12)}
    sys.stdout.write(json.dumps(out,sort_keys=True,separators=(',',':')))
