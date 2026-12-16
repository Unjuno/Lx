"""Prepare a data-only LX project for the pinned GaussianNB or Lloyd KMeans APIs.

No estimator runs here. Only the reviewed guest module and JSON are added.
"""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

BUNDLE = "09cd8e03b66d7dfb5995051e4ff8024f79383311efb7e5ff108912a3a2017f8d"
DEPS = "99803bfd5f642efb2cf9c1ae5aca4925bb4343d18726683842c14adc8ff34cb0"
ENTRY = "lx_model"
GUEST = "8609e6f97e39068a9b28f6e7a44b21bbf8af0f9787c7db08901b0c5d4a8a4361"


def distinct(pairs):
    record = {}
    for key, value in pairs:
        if key in record:
            raise ValueError("duplicate field: " + key)
        record[key] = value
    return record


def number(v):
    return type(v) in (float, int) and abs(v) <= 10**8 and math.isfinite(v)


def matrix(rows, low, high, columns=None):
    if type(rows) is not list or not low <= len(rows) <= high:
        raise ValueError(f"expected {low} to {high} rows")
    for row in rows:
        if type(row) is not list or not 1 <= len(row) <= 8:
            raise ValueError("expected 1 to 8 features")
        if columns is None:
            columns = len(row)
        if len(row) != columns or not all(map(number, row)):
            raise ValueError("misaligned or non-finite feature")
    return columns


def validate(raw):
    if len(raw) > 64*1024:
        raise ValueError("JSON size limit")
    d = json.loads(raw.decode("utf-8"), object_pairs_hook=distinct)
    if type(d) is not dict or d.get("model") not in ("gaussian", "kmeans"):
        raise ValueError("model must be gaussian or kmeans")
    required = "labels" if d["model"] == "gaussian" else "centers"
    if set(d) - {"weights"} != {"model", "train", "queries", required}:
        raise ValueError("incorrect input fields for this model")
    X = d["train"]
    width = matrix(X, 2, 128)
    matrix(d["queries"], 1, 32, width)
    if "weights" in d:
        w = d["weights"]
        if (type(w) is not list or len(w) != len(X) or
                not all(number(v) and v >= 1e-8 for v in w)):
            raise ValueError("one positive weight per row is required")
    if d["model"] == "gaussian":
        y = d["labels"]
        if (type(y) is not list or len(y) != len(X) or
                not all(type(v) is int and abs(v) <= 10**8 for v in y) or
                not 2 <= len(set(y)) <= 8):
            raise ValueError("expected 2 to 8 integer classes")
        if len({tuple(x) for x in X}) < 2:
            raise ValueError("no variation in the training input")
    else:
        seeds = d["centers"]
        matrix(seeds, 2, min(len(X), 8), width)
        if (len({tuple(x) for x in seeds}) != len(seeds) or
                len({tuple(x) for x in X}) < len(seeds)):
            raise ValueError("too few distinct centers or samples")
    return d


def encode(d):
    return json.dumps(d, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def package(classical, dependencies, data):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import pack_lx_project as lx
    project = lx.members(classical, BUNDLE)
    lx.load(dependencies, DEPS)
    for name in ("kmeans_fixture.py", "gaussian_fixture.py"):
        del project[name]
    project[ENTRY + ".py"] = lx.load(Path(__file__).with_name(ENTRY + ".py"), GUEST)
    project["job.json"] = encode(validate(data))
    return lx.encode(project)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("classical", "dependencies", "data", "output"):
        p.add_argument(arg, type=Path)
    a = p.parse_args()
    with a.data.open("rb") as f:
        out = package(a.classical, a.dependencies, f.read(64*1024 + 1))
    with a.output.open("xb") as f:
        f.write(out)
    print(json.dumps(dict(project_sha256=sha256(out).hexdigest(),
                          dependency_sha256=DEPS, entry_module=ENTRY, argv=[],
                          project_bytes=len(out), guest_count=0, hosted=False)))
