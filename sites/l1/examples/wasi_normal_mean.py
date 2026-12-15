"""Small-sample normal location inference for existing L1 WASI, using only stdlib."""

import json
from itertools import islice
from math import erfc, fsum, isfinite, log, sqrt, tau
from statistics import NormalDist

MAX_OBSERVATIONS = 4096
LOG_SQRT_2PI = 0.5 * log(tau)


def finite(value):
    if isinstance(value, bool) or not isinstance(value, (float, int)):
        raise ValueError("finite real number required")
    try:
        value = float(value)
    except OverflowError:
        raise ValueError("finite real number required") from None
    if not isfinite(value):
        raise ValueError("finite real number required")
    return value


def known_sigma_normal(observations, *, sigma, prior_mean=0, prior_sigma=1,
                       null_mean=0, mass=0.95):
    """Assume iid N(mu,sigma**2) with known sigma and a normal prior on mu.

    Returns an equal-tailed Bayesian credible interval, a separate two-sided
    frequentist z test of null_mean, and the joint log density at null_mean.
    """
    xs = tuple(map(finite, islice(observations, MAX_OBSERVATIONS + 1)))
    n = len(xs)
    if not 1 <= n <= MAX_OBSERVATIONS:
        raise ValueError("expected 1 to 4096 observations")
    sigma, prior_mean, prior_sigma, null_mean, mass = map(
        finite, (sigma, prior_mean, prior_sigma, null_mean, mass))
    if sigma <= 0 or prior_sigma <= 0 or not 0 < mass < 1:
        raise ValueError("scales must be positive and mass between zero and one")

    try:
        xbar = fsum(x / n for x in xs)
        se = sigma / sqrt(n)
        # Divide the smaller SD by the larger one to keep relative precision
        # weights <= 1; do not square or invert the absolute input scales.
        prior_less_precise = se <= prior_sigma
        small, large = sorted((se, prior_sigma))
        weight = (small / large) ** 2
        first, second = (xbar, prior_mean) if prior_less_precise else (prior_mean, xbar)
        center = fsum((first / (1 + weight), second * (weight / (1 + weight))))
        sd = small / sqrt(1 + weight)
        variance = sd * sd
        radius = -NormalDist().inv_cdf((1 - mass) / 2) * sd
        z = (xbar - null_mean) / se
        prior_z = (null_mean - prior_mean) / prior_sigma
        residual_squares = fsum(((x - null_mean) / sigma) ** 2 for x in xs)
        joint = (-0.5 * (residual_squares + prior_z ** 2)
                 - (n + 1) * LOG_SQRT_2PI - n * log(sigma) - log(prior_sigma))
    except (OverflowError, ZeroDivisionError):
        raise ValueError("calculation outside finite floating-point range") from None
    interval = [center - radius, center + radius]
    if not (variance > 0 and interval[0] < center < interval[1]
            and all(map(isfinite, (center, variance, z, joint, *interval)))):
        raise ValueError("calculation outside finite floating-point range")
    return {"n": n, "posterior_mean": center, "posterior_variance": variance,
            "credible_interval": interval, "z": z, "p_two_sided": erfc(abs(z) / sqrt(2)),
            "joint_log_density_at_null": joint}


def main():
    out = known_sigma_normal((0.2, 0.4), sigma=1)
    # Canonical display for the fixed fixture; the API returns full precision.
    for key, value in out.items():
        if isinstance(value, float):
            out[key] = round(value, 12)
        elif isinstance(value, list):
            out[key] = [round(x, 12) for x in value]
    print(json.dumps(out, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
