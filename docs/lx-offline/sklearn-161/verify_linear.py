"""Independent weighted least squares via exact normal equations for tiny full-rank inputs."""
from fractions import Fraction as Q
from hashlib import sha256
from math import isfinite
from pathlib import Path
import argparse
import json


def oracle(job):
    design = [[Q(1), *map(Q, row)] for row in job["train"]]
    targets = [list(map(Q, row)) if type(row) is list else [Q(row)] for row in job["targets"]]
    weights = list(map(Q, job.get("weights", [1]*len(design))))
    p = len(design[0])
    samples = [row + y for row, y in zip(design, targets, strict=True)]
    aug = [[sum(w*row[i]*row[j] for w, row in zip(weights, samples, strict=True))
            for j in range(len(samples[0]))] for i in range(p)]
    for i in range(p):
        pivot = next((j for j in range(i, p) if aug[j][i]), None)
        if pivot is None:
            raise ValueError("rank deficient")
        aug[i], aug[pivot] = aug[pivot], aug[i]
        aug[i] = [x / aug[i][i] for x in aug[i]]
        for j in range(p):
            if j != i:
                aug[j] = [v - aug[j][i]*u for v, u in zip(aug[j], aug[i], strict=True)]
    rows = [row[p:] for row in aug]
    beta = list(map(list, zip(*rows[1:])))
    def predict(x):
        return [a + sum(Q(v)*w for v, w in zip(x, coeff, strict=True))
                for a, coeff in zip(rows[0], beta, strict=True)]
    residuals = [[p-y for p,y in zip(predict(x),t,strict=True)]
                 for x,t in zip(job["train"],targets,strict=True)]
    loss = [sum(w*r*r for w,r in zip(weights,col,strict=True)) for col in zip(*residuals)]
    return rows[0], beta, list(map(predict,job["queries"])), loss


HERE = Path(__file__).resolve().parent
BUNDLES = {
    "dense": "dee87a39164f903336b003180e9d358c6bedea5639b4da58b83efe462dfc41b1",
    "csr": "261f9bfbfb1d8e227e5e20ffa8eaf30b249604c0670a96f935b4c67f546089ff",
}
RUNNER = "2c9284847e87b815facae683875f8e3056cbaf590300678ecfd9b0ec149882cb"


def check(ref, actual):
    if type(ref) is list:
        assert type(actual) is list and len(actual) == len(ref)
        return max(check(a, b) for a, b in zip(ref, actual, strict=True))
    assert type(actual) in (int, float) and isfinite(actual)
    return abs(float(ref) - actual)


def verify(fmt, directory):
    start = json.loads((directory / "started.json").read_bytes())
    end = json.loads((directory / "terminal.json").read_bytes())
    assert all(end[k] == v for k, v in start.items())
    assert end["scope"] == "lx_project_sklearn_161_linear" and end["status"] == "COMPLETED"
    assert end["guest_count"] == 1 and end["hosted"] is False
    assert end["runner_sha256"] == RUNNER and end["project_sha256"] == BUNDLES[fmt]
    assert end["wasm_sha256"] == "6f271516cf21d1d66272a33d55459a90ca5d7e9171998e721731bde907c915eb"
    assert end["dependencies_sha256"] == "99803bfd5f642efb2cf9c1ae5aca4925bb4343d18726683842c14adc8ff34cb0"
    raw = (HERE / ("linear-" + fmt + ".json")).read_bytes()
    assert end["input_sha256"] == sha256(raw).hexdigest()
    result = end["result"]
    assert result["exit_code"] == 0 and result["termination"] is None and result["stderr"] == ""
    assert 0 < result["fuel_used"] <= end["fuel_cap"] == 650_000_000
    assert end["stdout_sha256"] == sha256(result["stdout"].encode()).hexdigest()
    observed = json.loads(result["stdout"])
    assert observed["model"] == "linear" and observed["format"] == fmt
    if fmt == "dense":
        assert observed["rank"] == 2
        assert len(observed["singular_values"]) == 2
        assert all(s > 0 and isfinite(s) for s in observed["singular_values"])
    else:
        assert "rank" not in observed and "singular_values" not in observed
    reference = oracle(json.loads(raw))
    keys = ["intercepts", "coefficients", "predictions", "weighted_sse"]
    errors = {k: check(a, observed[k]) for k, a in zip(keys, reference, strict=True)}
    assert max(errors.values()) < 1e-10
    print(fmt, errors)
    return observed


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("run without -O")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("dense", type=Path)
    p.add_argument("csr", type=Path)
    args = p.parse_args()
    a, b = verify("dense", args.dense), verify("csr", args.csr)
    for u, v in zip(a["predictions"], b["predictions"], strict=True):
        assert abs(u[0] - v[0]) < 1e-10
