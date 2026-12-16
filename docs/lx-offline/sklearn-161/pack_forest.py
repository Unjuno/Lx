"""Package scikit-learn 1.6.1's original regression forest for a bounded LX JSON job."""
import argparse
from hashlib import sha1, sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from pack_job import BUNDLE, DEPS, distinct, encode, matrix, number
import pack_lx_project as lx

PINS = "8100b743fb956e68eb62f3566eea553ccc744e1d88adae5cf2be61b09dd53446"
GUEST = "1941ab2ca155def7ed2d1e489e9666566b3fdfd6c2994498f32390416499b5c0"


def validate(data):
    if len(data) > 65536:
        raise ValueError("input exceeds 64 KiB")
    d = json.loads(data.decode("utf-8"), object_pairs_hook=distinct)
    fields = {"model", "train", "targets", "queries", "trees", "depth", "seed"}
    if type(d) is not dict or set(d) != fields or d["model"] != "forest":
        raise ValueError("expected forest job")
    for name, low, high in [("trees", 1, 24), ("depth", 1, 5), ("seed", 0, 2**32-1)]:
        v = d[name]
        if type(v) is not int or not low <= v <= high:
            raise ValueError(name)
    x, y = d["train"], d["targets"]
    width = matrix(x, 2, 128)
    matrix(d["queries"], 1, 24, width)
    if type(y) is not list or len(y) != len(x) or not all(map(number, y)):
        raise ValueError("one finite scalar response per row is required")
    return d


def forest_module(source):
    # Unrelated classifiers/embedding and their optional imports are omitted.
    # OOB scoring is not exposed by this entry; import r2_score lazily for OOB.
    lines = source.splitlines(keepends=True)
    part = b"".join(lines[:56] + lines[58:80] + [b'__all__ = ["RandomForestRegressor"]\n'] +
                    lines[87:739] + lines[1008:1174] + lines[1561:1922])
    return lx.replace_one(part, b"            scoring_function = r2_score\n",
                          b"            from ..metrics import r2_score\n"
                          b"            scoring_function = r2_score\n")


def package(classical, dependencies, data, root):
    job = validate(data)
    members = lx.members(classical, BUNDLE)
    lx.load(dependencies, DEPS)
    for name in list(members):
        if (name.endswith("_fixture.py") or name == "sklearn/naive_bayes.py" or
                name.startswith(("sklearn/cluster/", "sklearn/metrics/"))):
            del members[name]
    for path, pins in json.loads(lx.load(HERE / "forest-pins.json", PINS)).items():
        raw = lx.load(root / path, pins["sha256"])
        if sha1(b"blob %d\0" % len(raw) + raw).hexdigest() != pins["git_blob"]:
            raise ValueError(path)
        if path.endswith(".py"):
            members[path] = forest_module(raw) if path.endswith("/_forest.py") else raw
    members["sklearn/neighbors/__init__.py"] = b"# Native quad-tree declaration support only.\n"
    members["sklearn/tree/__init__.py"] = (
        b"from ._classes import (BaseDecisionTree, DecisionTreeClassifier, "
        b"DecisionTreeRegressor, ExtraTreeClassifier, ExtraTreeRegressor)\n")
    members["sklearn/ensemble/__init__.py"] = b"from ._forest import RandomForestRegressor\n"
    members["job.json"] = encode(job)
    members["lx_model.py"] = lx.load(HERE / "forest_job.py", GUEST)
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
