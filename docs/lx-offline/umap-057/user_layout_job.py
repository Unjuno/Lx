"""Strict LX guest: serial UMAP 0.5.7 then genuine contrib HDBSCAN 0.8.40."""
import base64
import json
import os
import sys
from zipfile import ZipFile

if sys.platform != "wasi" or sys.path[:2] != ["/work/project.zip", "/work/dependencies.zip"]:
    raise RuntimeError("strict LX guest required")
os.environ["JOBLIB_MULTIPROCESSING"] = "0"

import numpy as np
import sklearn
from sklearn.metrics import adjusted_rand_score, euclidean_distances
import hdbscan
import _umap_epoch
import lx_umap_kernels
from lx_umap_dense import embed
from lx_umap_input import decode

if sklearn.__version__ != "1.6.1":
    raise RuntimeError("wrong scikit-learn")
for name in ("hdbscan", "hdbscan.hdbscan_", "sklearn", "sklearn.metrics.pairwise",
             "sklearn.metrics.cluster._supervised", "lx_umap_kernels", "lx_umap_dense", "lx_umap_input"):
    if not sys.modules[name].__file__.startswith("/work/project.zip/"):
        raise RuntimeError("wrong project source: " + name)
for name in ("_umap_epoch", "hdbscan._hdbscan_linkage", "hdbscan._hdbscan_reachability",
             "hdbscan._hdbscan_tree"):
    if sys.modules[name].__spec__.origin != "built-in":
        raise RuntimeError("wrong native kernel: " + name)


def serial_epoch(z, tail_z, head, tail, rows, eps, a, b, state, gamma, dim,
                 move, alpha, pn, nn, np_, n, dens, *_unused):
    if tail_z is not z or gamma != 1 or dim != 2 or not move or dens:
        raise ValueError("wrong layout mode")
    _umap_epoch.epoch(z, np.ascontiguousarray(head, dtype="int64"),
                      np.ascontiguousarray(tail, dtype="int64"), eps, state,
                      pn, nn, np_, n, a, b, alpha)


with ZipFile("/work/project.zip") as z:
    job = decode(z.read("job.json"))
kernels = dict(vars(lx_umap_kernels), _optimize_layout_euclidean_single_epoch=serial_epoch)
coords, graph = embed(job["points"], kernels, 1.7502249632754288, 0.8420553925106006)
distance = euclidean_distances(coords.astype(np.float64))
model = hdbscan.HDBSCAN(metric="precomputed", algorithm="generic",
                       core_dist_n_jobs=1, min_cluster_size=job["min_cluster_size"], min_samples=job["min_samples"]).fit(distance)
labels = model.labels_.tolist()
p = model.probabilities_.astype("<f8")
if not np.isfinite(p).all():
    raise ValueError("invalid membership probabilities")
out = dict(shape=list(coords.shape), edges=len(graph[0]), labels=labels,
           ari=(float(adjusted_rand_score(job["truth"], labels)) if "truth" in job else None),
           embedding=base64.b64encode(coords.astype("<f4").tobytes()).decode(),
           probabilities=base64.b64encode(p.tobytes()).decode())
print(json.dumps(out, separators=(",", ":"), allow_nan=False))
