"""Dense data-only HDBSCAN 0.8.40 fit, for an offline LX project mount."""
import base64
import json
import os
import sys
import zipfile

if sys.platform != "wasi" or sys.path[:2] != ["/work/project.zip", "/work/dependencies.zip"]:
    raise RuntimeError("LX WASI project mount required")
os.environ["JOBLIB_MULTIPROCESSING"] = "0"

import numpy as np
import sklearn
from sklearn.metrics import adjusted_rand_score, euclidean_distances
import hdbscan

if sklearn.__version__ != "1.6.1":
    raise RuntimeError("wrong scikit-learn")
for name in ("hdbscan", "hdbscan.hdbscan_", "sklearn", "sklearn.metrics.pairwise",
             "sklearn.metrics.cluster._supervised"):
    if not sys.modules[name].__file__.startswith("/work/project.zip/"):
        raise RuntimeError("wrong project source: " + name)
for name in ("_hdbscan_linkage", "_hdbscan_reachability", "_hdbscan_tree"):
    if sys.modules["hdbscan." + name].__spec__.origin != "built-in":
        raise RuntimeError("wrong native kernel: " + name)

with zipfile.ZipFile("/work/project.zip") as z:
    job = json.loads(z.read("job.json"))
x = np.asarray(job["points"], dtype=np.float64)
distances = euclidean_distances(x)
if not np.isfinite(distances).all() or np.min(distances + np.eye(len(x))) <= 0:
    raise ValueError("points are not numerically distinct")
model = hdbscan.HDBSCAN(metric="precomputed", algorithm="generic", core_dist_n_jobs=1,
                       min_cluster_size=job["min_cluster_size"],
                       min_samples=job["min_samples"]).fit(distances)
labels = model.labels_
probabilities = model.probabilities_
if (labels.shape != (len(x),) or probabilities.shape != labels.shape or
        not np.isfinite(probabilities).all()):
    raise ValueError("invalid clustering result")
score = None if "truth" not in job else float(adjusted_rand_score(job["truth"], labels))
print(json.dumps(dict(model="hdbscan", labels=labels.tolist(), ari=score,
                      probabilities=base64.b64encode(probabilities.astype("<f8").tobytes()).decode()),
                 separators=(",", ":"), allow_nan=False))
