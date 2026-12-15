"""Exact ELBO of the old NumPyro Gaussian example, optimized with bundled fminbound."""

import json
from math import exp, isfinite, log, tau
from scipy.optimize import fminbound

Y = 0.5


def negative_elbo(mean, log_sd):
    """For theta~N(0,1), y|theta~N(theta,1), q=N(mean, exp(2*log_sd))."""
    variance = exp(2 * log_sd)
    log_prior = -0.5 * (log(tau) + mean**2 + variance)
    log_likelihood = -0.5 * (log(tau) + (Y - mean)**2 + variance)
    entropy = 0.5 * (1 + log(tau)) + log_sd
    return -(log_prior + log_likelihood + entropy)


def bounded(f, lo, hi):
    x, value, flag, calls = fminbound(f, lo, hi, xtol=1e-8, maxfun=80,
                                      full_output=True, disp=0)
    if (flag != 0 or not 1 <= calls <= 80 or not lo < x < hi
            or not isfinite(x) or not isfinite(value)):
        raise ValueError("bounded optimization failed or returned an invalid state")
    return x, calls


def run_case():
    # This Gaussian ELBO is separable, so two scalar searches give the joint
    # optimum. Do not use the closed-form oracle to determine the search points.
    start = negative_elbo(0., 0.)
    mean, n_mean = bounded(lambda m: negative_elbo(m, 0.), -3., 3.)
    log_sd, n_log_sd = bounded(lambda rho: negative_elbo(mean, rho), -3., 2.)
    elbo = -negative_elbo(mean, log_sd)
    variance = exp(2 * log_sd)
    evidence = -0.5 * log(2 * tau) - Y**2 / 4
    gap = evidence - elbo
    improvement = elbo + start
    if (abs(mean - 0.25) > 1e-6 or abs(variance - 0.5) > 1e-6
            or not -2e-12 <= gap <= 1e-10 or improvement <= .2):
        raise ValueError("ELBO solution disagrees with the independent Gaussian oracle")
    return {
        "mean": round(mean, 6), "log_sd": round(log_sd, 6),
        "variance": round(variance, 6), "elbo": round(elbo, 12),
        "log_evidence": round(evidence, 12), "elbo_improvement": round(improvement, 12),
        "objective_evaluations": n_mean + n_log_sd,
    }


if __name__ == "__main__":
    print(json.dumps(run_case(), sort_keys=True, separators=(",", ":")))
