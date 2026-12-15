"""Composed GLM likelihood using genuine SciPy special functions, not scipy.stats."""
import json
import math
import numpy as np
import scipy
from scipy.special import gammaln, log_ndtr, xlogy


def poisson_glm(design, counts, beta):
    """Return summed log likelihood, score and Hessian for log link."""
    x, y, b = map(lambda v: np.asarray(v, dtype=np.float64), (design, counts, beta))
    if (x.ndim != 2 or y.shape != (x.shape[0],) or b.shape != (x.shape[1],)
        or not (np.isfinite(x).all() and np.isfinite(y).all() and np.isfinite(b).all())
        or np.any((y < 0) | (y != np.floor(y)))):
        raise ValueError("invalid finite design, nonnegative integer counts, or coefficients")
    eta = x @ b
    with np.errstate(over="ignore", under="ignore"):
        mu = np.exp(eta)
        logp = y * eta - mu - gammaln(y + 1)
    if not np.isfinite(logp).all():
        raise ValueError("nonfinite likelihood")
    return float(logp.sum()), x.T @ (y - mu), -x.T @ (mu[:, None] * x)


def binary_probit_loglik(signs, eta):
    """Return summed binary probit log likelihood for labels encoded -1/+1."""
    s, e = np.asarray(signs), np.asarray(eta, dtype=np.float64)
    if s.shape != e.shape or not np.all((s == 1) | (s == -1)) or not np.isfinite(e).all():
        raise ValueError("invalid labels or predictors")
    return float(np.sum(log_ndtr(s * e)))


def main():
    x, y = [[1, -1], [1, 0], [1, 1], [1, 2]], [0, 1, 2, 3]
    logp, score, hessian = poisson_glm(x, y, [0, math.log(2)])
    expected = 8 * math.log(2) - math.log(12) - 7.5
    assert math.isclose(logp, expected, abs_tol=1e-12, rel_tol=0)
    np.testing.assert_allclose(score, [-1.5,-1.5], atol=1e-12, rtol=0)
    np.testing.assert_allclose(hessian, [[-7.5,-9.5],[-9.5,-18.5]], atol=1e-12, rtol=0)
    assert xlogy(0, 0) == 0
    assert poisson_glm([[1]], [3], [-1000])[0] == -3000 - math.log(6)
    signs, eta = [1,-1,1,-1], [-8,12,1,0]
    probit = binary_probit_loglik(signs, eta)
    ref = math.fsum(math.log(math.erfc(-s * e / math.sqrt(2)) / 2) for s,e in zip(signs,eta))
    assert math.isclose(probit, ref, abs_tol=1e-12, rel_tol=0)
    print(json.dumps(dict(scipy=scipy.__version__,poisson=logp,score=score.tolist(),hessian=hessian.tolist(),probit=probit),sort_keys=True))


if __name__ == "__main__":
    main()
