"""Host-only density checks. This is not hdbscan 0.8.40 or WASI proof."""
import argparse
import base64
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from zipfile import ZipFile

import numpy as np
import sklearn
from sklearn.cluster import HDBSCAN
from sklearn.metrics import adjusted_rand_score, euclidean_distances

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from hdbscan_sources import native, sources
from pack_hdbscan import encode, package, validate
from verify_hdbscan import LEGACY, NOISY, adjusted_rand, verify


def rejects(f, *a):
    try:
        f(*a)
    except ValueError:
        return 1
    raise AssertionError("bad input passed")


def test(root, sklearn_source, project, deps, name, expected):
    data = (HERE / name).read_bytes()
    assert sha256(data).hexdigest() == expected
    job = validate(data)
    src = sources(root)
    modules = native(src)
    assert len(modules) == 3 and modules["_hdbscan_tree"] == src["hdbscan/_hdbscan_tree.pyx"]
    assert b"mst_linkage_core_vector" not in modules["_hdbscan_linkage"]
    assert b"mutual_reachability(" in modules["_hdbscan_reachability"]
    z = package(project, deps, data, root, sklearn_source)
    assert z == package(project, deps, data, root, sklearn_source)
    with ZipFile(BytesIO(z)) as p:
        assert not p.testzip() and p.read("job.json") == encode(job)
        assert "sklearn/metrics/cluster/_supervised.py" in p.namelist()
        assert all(not k.endswith("_fixture.py") for k in p.namelist())
        source = p.read("hdbscan/hdbscan_.py")
        for block in [(66, 93), (133, 169), (900, 913), (1236, 1251)]:
            lines = src["hdbscan/hdbscan_.py"].splitlines(keepends=True)
            assert b"".join(lines[block[0]-1:block[1]]) in source
        entries = len(p.namelist())
    invalid = [
        b'{"model":"hdbscan","model":"hdbscan"}', b"[" + b"0" * 65536 + b"]",
        encode(dict(job, min_cluster_size=1)), encode(dict(job, min_samples=True)),
        encode(dict(job, min_samples=len(job["points"]))), encode(dict(job, truth=[0])),
        encode(dict(job, points=[job["points"][0]] * len(job["points"]))), encode(dict(job, script="x")),
        encode(dict(job, points=[[0]] + job["points"][1:])),
    ]
    bad_jobs = sum(rejects(validate, row) for row in invalid)
    inputs = np.asarray(job["points"])
    # sklearn's min_samples includes the sample itself unlike contrib hdbscan.
    fitted = HDBSCAN(min_samples=job["min_samples"]+1, min_cluster_size=job["min_cluster_size"],
                    metric="precomputed", algorithm="brute", copy=True, n_jobs=1).fit(
                        euclidean_distances(inputs))
    def b64(x):
        return base64.b64encode(x.astype("<f8").tobytes()).decode("ascii")
    result = dict(model="hdbscan", probabilities=b64(fitted.probabilities_),
                  labels=fitted.labels_.tolist(), ari=float(adjusted_rand_score(job["truth"], fitted.labels_)))
    summary = verify(data, encode(result))
    p = fitted.probabilities_.copy()
    p[0] = .5 if p[0] != .5 else .6
    bad_data = [
        dict(result, probabilities=b64(p)), dict(result, probabilities="AA=="),
        dict(result, labels=fitted.labels_[::-1].tolist()[1:]),
        dict(result, ari=.99), dict(result, labels=[0]*len(job['points'])), dict(result, model="kmeans")
    ]
    bad_results = sum(rejects(verify, data, encode(item)) for item in bad_data)
    altered = fitted.labels_.copy()
    i, j = job["truth"].index(0), job["truth"].index(1)
    altered[[i, j]] = altered[[j, i]]
    assert abs(adjusted_rand(job["truth"], altered) - adjusted_rand_score(job["truth"], altered)) < 1e-12
    assert 0 < adjusted_rand(job["truth"], altered) < 1
    return dict(scope="host_sklearn_brute_reference_only", host_sklearn=sklearn.__version__,
                host_numpy=np.__version__, guest_count=0, hosted=False, upstream_fit_executed=False,
                project_sha256=sha256(z).hexdigest(), project_bytes=len(z), entries=entries,
                rejected_jobs=bad_jobs, rejected_outputs=bad_results, independent_reference=summary)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "sklearn", "project", "deps"):
        p.add_argument(name, type=Path)
    a = p.parse_args()
    checks = {k: test(a.root, a.sklearn, a.project, a.deps, k, v) for k, v in
              [("hdbscan-job.json", LEGACY), ("hdbscan-noise.json", NOISY)]}
    print(json.dumps(checks, allow_nan=False))
