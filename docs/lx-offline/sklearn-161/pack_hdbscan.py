"""Pack bounded numeric data for the actual hdbscan 0.8.40 generic path."""
import argparse
import ast
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from pack_job import BUNDLE, DEPS, distinct, encode, matrix
import pack_lx_project as lx
from hdbscan_sources import sources, python
from pack_scores import build


def validate(data):
    if len(data) > 65536:
        raise ValueError("input exceeds 64 KiB")
    job = json.loads(data.decode("utf8"), object_pairs_hook=distinct)
    fields = {"model", "points", "min_samples", "min_cluster_size"}
    if (type(job) is not dict or set(job) - {"truth"} != fields or
            job["model"] != "hdbscan"):
        raise ValueError("expected a density clustering job")
    x = job["points"]
    matrix(x, 4, 128)
    if len(set(map(tuple, x))) != len(x):
        raise ValueError("distinct feature rows required")
    for name, low, high in [("min_samples", 1, len(x)-1), ("min_cluster_size", 2, len(x))]:
        k = job[name]
        if type(k) is not int or not low <= k <= high:
            raise ValueError(name)
    if "truth" in job:
        t = job["truth"]
        if (type(t) is not list or len(t) != len(x) or
                not all(type(v) is int and -1 <= v <= 127 for v in t)):
            raise ValueError("one integer label per point required")
    return job


def package(classical, dependencies, data, root, sklearn):
    job = validate(data)
    lx.load(dependencies, DEPS)
    lx.load(classical, BUNDLE)
    with ZipFile(BytesIO(build(sklearn, classical))) as z:
        project = {k: z.read(k) for k in z.namelist()
                   if not (k.endswith("_fixture.py") or k.startswith("sklearn/cluster/") or
                           k == "sklearn/naive_bayes.py")}
    project.update(python(sources(root)))
    project["lx_model.py"] = lx.load(HERE / "hdbscan_job.py", "23bb82f561437cff3aca0f207aeb7e603df14f707b614f806b4313143183f492")
    project["job.json"] = encode(job)
    for name in ("lx_model.py", "hdbscan/hdbscan_.py", "hdbscan/__init__.py"):
        ast.parse(project[name], name)
    return lx.encode(project)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("root", "sklearn", "classical", "dependencies", "data"):
        p.add_argument(arg, type=Path)
    p.add_argument("--output", type=Path)
    a = p.parse_args()
    z = package(a.classical, a.dependencies, a.data.read_bytes(), a.root, a.sklearn)
    if a.output:
        with a.output.open("xb") as f:
            f.write(z)
    with ZipFile(BytesIO(z)) as stream:
        print(json.dumps(dict(bytes=len(z), sha256=sha256(z).hexdigest(),
                              entries=len(stream.namelist()), guest_count=0, hosted=False)))
