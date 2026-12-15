"""Reproduce the old one-chain Gaussian-Metropolis operation, using the existing emcee ZIP."""
from hashlib import sha256
import json
import sys

import emcee
import numpy as np

WARMUP, RETAIN, SEED = 20, 20, 12


def log_joint(x):
    theta = float(x[0])
    return -0.5 * (theta*theta + (theta-.2)**2 + (theta-.4)**2)


def run_case():
    if emcee.__version__ != "3.1.6" or (
        sys.platform == "wasi" and not emcee.__file__.startswith("/work/dependency-")
    ):
        raise RuntimeError("wrong emcee package")
    # Old PyMC's default unit-SD symmetric proposal. Its 100-step tune
    # interval is longer than this fixture's 20-step warmup, so scale is fixed.
    sampler = emcee.EnsembleSampler(1, 1, log_joint, moves=emcee.moves.GaussianMove(1.0))
    seed_state = np.random.RandomState(SEED).get_state()
    sampler.random_state = seed_state
    got = sampler.random_state
    if (got[0] != seed_state[0] or not np.array_equal(got[1], seed_state[1])
            or got[2:] != seed_state[2:]):
        raise RuntimeError("sampler seed was not applied")
    # A single independent Gaussian MH chain does not need affine independence
    # across walkers. This option only excludes that numerical ensemble check.
    sampler.run_mcmc([[0.0]], WARMUP + RETAIN, progress=False,
                     skip_initial_state_check=True)
    full = sampler.get_chain()
    lp = sampler.get_log_prob()
    if full.shape != (WARMUP+RETAIN, 1, 1) or lp.shape != (WARMUP+RETAIN, 1):
        raise ValueError("unexpected full-chain dimensions")
    if not np.isfinite(full).all() or not np.isfinite(lp).all():
        raise ValueError("nonfinite draw or log density")
    values = full[:, 0, 0]
    if np.max(np.abs(lp[:, 0] - (-1.5 * (values-.2)**2-.04))) > 1e-12:
        raise ValueError("sample/log-density mismatch")
    changes = int(np.count_nonzero(values != np.r_[0., values[:-1]]))
    if not 0 < changes < WARMUP + RETAIN or not np.isclose(
        sampler.acceptance_fraction[0], changes/(WARMUP+RETAIN), rtol=0, atol=1e-14
    ):
        raise ValueError("proposal acceptance disagrees with recorded transitions")
    retained = full[WARMUP:, :, 0].T
    if retained.shape != (1, RETAIN):
        raise ValueError("unexpected retained-chain dimensions")
    raw = retained.astype("<f8", copy=False).tobytes(order="C")
    return {"version":emcee.__version__, "kernel":"unit_gaussian_random_walk_mh",
            "warmup":WARMUP,"retained_shape":list(retained.shape),"seed":SEED,
            "accepted":changes,"rejected":WARMUP+RETAIN-changes,
            "retained_draws":retained.tolist(), "retained_f64le_bytes":len(raw),
            "retained_f64le_sha256":sha256(raw).hexdigest()}


if __name__ == "__main__":
    print(json.dumps(run_case(), sort_keys=True, separators=(",", ":"), allow_nan=False))
