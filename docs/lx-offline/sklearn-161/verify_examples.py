"""Check the two fixed JSON examples against independent, closed-form answers."""
import argparse
from hashlib import sha256
import json
from math import exp, isfinite
from pathlib import Path

HERE = Path(__file__).resolve().parent
NATIVE = "6f271516cf21d1d66272a33d55459a90ca5d7e9171998e721731bde907c915eb"
RUNNER = "78c87b81089e8317c3678de38824083eaf1c70800b7d17f7b275ba24f541bee0"
BUNDLES = {
    "gaussian": "e4098cd4a1857a86a54e6911a031b510317dadc815dd155d5ffc688dfd1431bf",
    "kmeans": "eb305ed319025542657daa78038a3238ab4ed641f97a51c81217b531a45817a2",
}


def evaluate(model, output):
    if model == "gaussian":
        # Weighted means 1 and 4, common variance 1/2 in feature 0.
        # The second feature distributions are identical, as are the priors.
        # Default smoothing = 1e-9 * largest unweighted feature variance.
        assert output["classes"] == [-1, 2] and output["predictions"] == [-1, 2, -1]
        v = .5 + 1e-9 * 35/12
        for x, (p, q) in zip((.5, 4.5, 2.5), output["probabilities"], strict=True):
            expected = 1 / (1 + exp(-3*(x - 2.5)/v))
            assert isfinite(p) and isfinite(q)
            assert abs(q - expected) < 1e-12 and abs(p + q - 1) < 1e-12
    else:
        # Centers from weighted sums (2,2)/4 and (22,24)/4.
        # Per-cluster squared errors 6 and 7.
        assert output["centers"] == [[.5, .5], [5.5, 6]]
        assert abs(output["inertia"] - 13) < 1e-12
        assert output["iterations"] == 2 and output["predictions"] == [0, 1, 0, 1]


def verify(model, directory):
    start = json.loads((directory / "started.json").read_bytes())
    end = json.loads((directory / "terminal.json").read_bytes())
    assert all(end[key] == value for key, value in start.items())
    assert end["hosted"] is False and end["guest_count"] == 1
    assert end["status"] == "COMPLETED" and end["entry_module"] == "lx_model"
    raw = (HERE / (model + "-job.json")).read_bytes()
    assert end["input_sha256"] == sha256(raw).hexdigest()
    assert end["project_sha256"] == BUNDLES[model]
    assert end["runner_sha256"] == RUNNER and end["wasm_sha256"] == NATIVE
    assert end["dependencies_sha256"] == "99803bfd5f642efb2cf9c1ae5aca4925bb4343d18726683842c14adc8ff34cb0"
    result = end["result"]
    assert result["exit_code"] == 0 and result["termination"] is None and not result["stderr"]
    assert 0 < result["fuel_used"] <= end["fuel_cap"] == 650_000_000
    assert sha256(result["stdout"].encode()).hexdigest() == end["stdout_sha256"]
    data = json.loads(result["stdout"])
    assert data["model"] == model
    evaluate(model, data)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("run without -O")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("gaussian", type=Path)
    p.add_argument("kmeans", type=Path)
    args = p.parse_args()
    verify("gaussian", args.gaussian)
    verify("kmeans", args.kmeans)
    print("GaussianNB and KMeans example outputs match both independent references.")
