"""Fixed in-memory emcee MCMC; no resources beyond bundled NumPy and the approved ZIP."""
from hashlib import sha256
import json
import sys
import emcee
import numpy as np

WALKERS, STEPS, DISCARD, SEED = 12, 128, 32, 113


def log_density(x):
    # N(0, 1) prior; independent N(theta, 1) observations 0.2 and 0.4.
    theta = float(x[0])
    return -0.5 * (theta*theta + (theta-.2)**2 + (theta-.4)**2)


def draw():
    if emcee.__version__ != "3.1.6" or (
        sys.platform == "wasi" and not emcee.__file__.startswith("/work/dependency-")
    ):
        raise RuntimeError("wrong emcee bundle")
    # Start dispersed and away from the exact posterior mean.
    start = np.linspace(-1.3, 2.6, WALKERS, dtype=np.float64).reshape(WALKERS, 1)
    sampler = emcee.EnsembleSampler(WALKERS, 1, log_density)
    state = np.random.RandomState(SEED).get_state()
    sampler.random_state = state
    actual = sampler.random_state
    if (actual[0] != state[0] or not np.array_equal(actual[1], state[1])
            or actual[2:] != state[2:]):
        raise RuntimeError("sampler seed was not applied")
    sampler.run_mcmc(start, STEPS, progress=False)
    return sampler.get_chain(), sampler.get_log_prob(), sampler.acceptance_fraction


def summarize(chain, logp, accepted):
    if (chain.shape != (STEPS, WALKERS, 1) or logp.shape != (STEPS, WALKERS)
            or accepted.shape != (WALKERS,)):
        raise ValueError("unexpected MCMC shapes")
    if not all(np.isfinite(x).all() for x in (chain, logp, accepted)):
        raise ValueError("nonfinite Monte Carlo result")
    theta = chain[:, :, 0]
    # Independent completed-square expression for all stored log densities.
    if float(np.max(np.abs(logp - (-1.5 * (theta-.2)**2 - .04)))) > 1e-11:
        raise ValueError("chain/log density mismatch")
    if not bool(((accepted >= .2) & (accepted <= .99)).all()):
        raise ValueError("sampling acceptance out of bounds")
    draws = theta[DISCARD:]
    mean, variance = float(draws.mean()), float(draws.var())
    mass = float(((draws >= -.931585734076) & (draws <= 1.331585734076)).mean())
    # Gross-regression bounds against N(.2, 1/3); not a convergence diagnostic.
    if abs(mean-.2) > .18 or abs(variance-1/3) > .16 or not .80 <= mass <= .995:
        raise ValueError("short chain differs too much from the analytic posterior")
    return {
        "version": emcee.__version__, "chain": list(chain.shape), "retained": draws.size,
        "seed": SEED, "mean": round(mean, 8), "variance": round(variance, 8),
        "analytic_95pct_interval_mass": round(mass, 8),
        "acceptance_mean": round(float(accepted.mean()), 8),
        "chain_sha256": sha256(chain.astype("<f8", copy=False).tobytes()).hexdigest(),
    }


if __name__ == "__main__":
    print(json.dumps(summarize(*draw()), sort_keys=True, separators=(",", ":")))
