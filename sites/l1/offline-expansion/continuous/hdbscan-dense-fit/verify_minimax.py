"""Independent host audit of the two saved dense fits. NumPy only; no LX guest.

This is a certificate for three separated, unsplit clusters, not a general
clustering implementation. It uses all-pairs bottleneck paths, not an MST.
Run beside terminal.json with python3 verify_minimax.py.
"""
import hashlib
import json
import math
from pathlib import Path

import numpy as np


def check(ok, what):
    if not ok:
        raise ValueError(what)


def fixture(noisy):
    rng = np.random.default_rng(13 if noisy else 8)
    truth = np.arange(96) // 32
    centers = np.array([[-5., 0.], [5., 0.], [0., 7.]])
    x = centers[truth] + .2 * rng.standard_normal((96, 2))
    if noisy:
        order = rng.permutation(99)
        x = np.vstack((x, [[100, 100], [-100, 50], [25, -80]]))[order]
        truth = np.concatenate((truth, [-1, -1, -1]))[order]
    return x, truth


def audit(output, noisy):
    x, truth = fixture(noisy)
    digest = hashlib.sha256(x.astype("<f8").tobytes()).hexdigest()
    check(output["input_sha256"] == digest, "input digest")
    labels = np.asarray(output["labels"])
    check(labels.shape == truth.shape and labels.dtype.kind == "i", "labels")
    check(np.array_equal(labels < 0, truth < 0), "noise mask")
    check(np.array_equal(labels[:, None] == labels, truth[:, None] == truth),
          "partition, independent of label names")

    dist = np.linalg.norm(x[:, None, :] - x, axis=-1)
    core = np.sort(dist, axis=1)[:, 4]  # Four neighbours, excluding self.
    d = np.maximum(np.maximum(core[:, None], core), dist)
    np.fill_diagonal(d, 0)
    for k in range(len(x)):
        d = np.minimum(d, np.maximum(d[:, k, None], d[k, None, :]))

    # d[i,j] is the smallest radius joining i and j. The 10th member
    # (including i) gives the radius below which i's component is too small.
    radius = np.sort(d, axis=1)[:, 9]
    kept = labels >= 0
    check(np.all(radius > 0), "nonpositive radius")
    check(np.all(radius[~kept] > d[kept][:, kept].max()), "late noise")
    weights = np.zeros(len(x))
    persistence = []
    for g in range(3):
        group = labels == g
        check(group.sum() == 32, "group size")
        cut = d[group][:, kept & ~group].min()
        joined = d[group][:, group]
        check(joined.max() < cut, "incomplete separation")
        # Until either point exits, its path to the other is still open.
        check(np.all(joined <= np.maximum(radius[group, None], radius[group])),
              "internal split; simple-cluster certificate does not apply")
        lam = 1 / radius[group]
        weights[group] = lam / lam.max()
        persistence.append((lam.mean() - 1/cut) * radius.min())

    saved = np.asarray(output["persistence"])
    check(saved.shape == (3,) and np.all(np.isfinite(saved)), "persistence")
    errors = {
        "persistence": float(np.max(np.abs(saved - persistence))),
        "probability_sum": abs(math.fsum(weights) - output["probability_sum"]),
    }
    check(errors["persistence"] < 1e-12 and errors["probability_sum"] < 1e-11,
          "cluster strength or membership sum mismatch")
    if noisy:
        check(output["probability"] is None, "no pointwise record expected")
    else:
        saved = np.asarray(output["probability"])
        check(saved.shape == (96,), "probability length")
        errors["probability"] = float(np.max(np.abs(weights - saved)))
        check(errors["probability"] < 5.01e-11, "10-place membership mismatch")
    return errors


def main():
    raw = Path(__file__).with_name("terminal.json").read_bytes()
    check(hashlib.sha256(raw).hexdigest() ==
          "559795c4c2e8b2f8a4c9dd53ec4434143a8265fbc13d97295272e9b8ee38da63",
          "wrong terminal")
    results = json.loads(json.loads(raw)["result"]["stdout"])
    for name in ("legacy", "shuffled_noise"):
        print(name, audit(results[name], name == "shuffled_noise"))


if __name__ == "__main__":
    main()
