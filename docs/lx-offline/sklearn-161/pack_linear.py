"""Attach the pinned upstream weighted least-squares API to an offline LX project."""
import argparse
from hashlib import sha1, sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from pack_job import BUNDLE, DEPS, distinct, encode, matrix, number
import pack_lx_project as lx

PINS = "08d4b1baddbbbbad9738f9f734b1b498d2958b98407a149519bea3888817af9b"
GUEST = "e9c46bcd73fcfdc00c06c4008572f190627198ea65b499eb8a736fca8c557907"


def validate(data):
    if len(data) > 65536:
        raise ValueError("input exceeds 64 KiB")
    d = json.loads(data.decode("utf-8"), object_pairs_hook=distinct)
    fields = {"model", "format", "train", "targets", "queries"}
    if type(d) is not dict or set(d) - {"weights"} != fields:
        raise ValueError("unexpected fields")
    if d["model"] != "linear" or d["format"] not in ("csr", "dense"):
        raise ValueError("expected linear model in csr or dense format")
    X = d["train"]
    width = matrix(X, 2, 128)
    matrix(d["queries"], 1, 32, width)
    outputs = matrix(d["targets"], len(X), len(X))
    if outputs > (1 if d["format"] == "csr" else 4):
        raise ValueError("one target for CSR or at most four targets for dense")
    if "weights" in d:
        w = d["weights"]
        if (type(w) is not list or len(w) != len(X) or
                not all(number(v) and v >= 1e-8 for v in w)):
            raise ValueError("expected one positive weight per training example")
    return d


def package(classical, dependencies, data, root):
    job = validate(data)
    members = lx.members(classical, BUNDLE)
    lx.load(dependencies, DEPS)
    for path, pins in json.loads(lx.load(HERE / "regression-pins.json", PINS)).items():
        raw = lx.load(root / path, pins["sha256"])
        if sha1(b"blob %d\0" % len(raw) + raw).hexdigest() != pins["git_blob"]:
            raise ValueError(path)
        if path.endswith("__init__.py"):
            members[path] = raw.split(b"from ._bayes import", 1)[0]
        else:
            # Exact 1.6.1 preprocessing, rescaling, LinearModel and LinearRegression.
            # Avoid SGD-only dataset helpers and unrelated classifier mixins.
            lines = raw.splitlines(keepends=True)
            members[path] = b"".join(lines[:34] + lines[40:45] +
                                     lines[106:320] + lines[456:695])
    for fixture in ("gaussian_fixture.py", "kmeans_fixture.py"):
        del members[fixture]
    members["job.json"] = encode(job)
    members["lx_model.py"] = lx.load(HERE / "linear_job.py", GUEST)
    return lx.encode(members)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "classical", "dependencies", "data", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    with args.data.open("rb") as f:
        out = package(args.classical, args.dependencies, f.read(65537), args.root)
    with args.output.open("xb") as f:
        f.write(out)
    print(json.dumps(dict(project_sha256=sha256(out).hexdigest(),
                          dependency_sha256=DEPS, entry_module="lx_model", argv=[],
                          project_bytes=len(out), guest_count=0, hosted=False)))
