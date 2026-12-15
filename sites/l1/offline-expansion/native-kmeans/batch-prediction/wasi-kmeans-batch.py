"""Genuine KMeans: bounded batch versus individual prediction in one offline guest."""
print("LX_KMEANS_FUEL:00", flush=True)
print("LX_KMEANS_FUEL:01", flush=True)
from importlib import metadata
import json
from pathlib import Path
import sys

if sys.platform != "wasi":
    raise SystemExit("WASI runtime required")
print("LX_KMEANS_FUEL:02", flush=True)
import numpy as np
print("LX_KMEANS_FUEL:03", flush=True)
import sklearn
print("LX_KMEANS_FUEL:04", flush=True)
from sklearn.cluster import KMeans, _k_means_lloyd

print("LX_KMEANS_FUEL:05", flush=True)
assert sklearn.__version__ == "1.9.1"
try:
    distribution = metadata.version("scikit-learn")
except metadata.PackageNotFoundError:
    distribution = None
assert distribution is None, distribution
assert sklearn.__file__.replace("\\", "/").endswith("/sklearn/__init__.pyc")
assert KMeans.__module__ == "sklearn.cluster._kmeans"
assert _k_means_lloyd.__spec__.origin == "built-in"
assert _k_means_lloyd.lloyd_iter_chunked_dense.__module__ == "sklearn.cluster._k_means_lloyd"

data = json.loads(Path("/work/dataset.bin").read_bytes())
train = np.asarray(data["train"], dtype=np.float64)
heldout = np.asarray(data["heldout"], dtype=np.float64)
init = np.asarray(data["initialization"], dtype=np.float64)
assert (train.shape, heldout.shape, init.shape) == ((12, 3), (17, 3), (3, 3))
assert np.isfinite(train).all() and np.isfinite(heldout).all() and np.isfinite(init).all()
print("LX_KMEANS_FUEL:06", flush=True)
fit = KMeans(n_clusters=3, init=init, n_init=1, random_state=3, algorithm="lloyd").fit(train)
print("LX_KMEANS_FUEL:07", flush=True)
batch = fit.predict(heldout)
print("LX_KMEANS_FUEL:08", flush=True)
individual = np.asarray([fit.predict(row.reshape(1, 3))[0] for row in heldout], dtype=batch.dtype)
print("LX_KMEANS_FUEL:09", flush=True)
assert isinstance(fit, KMeans) and fit.algorithm == "lloyd"
assert batch.shape == individual.shape == (17,) and fit.cluster_centers_.shape == (3, 3)
assert np.array_equal(batch, individual)
assert batch.dtype.kind == "i" and fit.cluster_centers_.dtype == np.float64
print(json.dumps({
    "centers": fit.cluster_centers_.tolist(),
    "estimator": "sklearn.cluster.KMeans",
    "estimator_module": KMeans.__module__,
    "inertia": fit.inertia_,
    "iterations": fit.n_iter_,
    "lloyd_kernel": _k_means_lloyd.__spec__.origin,
    "numpy": np.__version__,
    "platform": sys.platform,
    "predictions": batch.tolist(),
    "individual_predictions": individual.tolist(),
    "batch_calls": 1,
    "individual_calls": int(heldout.shape[0]),
    "python": sys.version.split()[0],
    "scikit_learn_distribution": distribution,
    "sklearn": sklearn.__version__,
    "training_labels": fit.labels_.tolist(),
},sort_keys=True,separators=(",",":"),allow_nan=False))
print("LX_KMEANS_FUEL:10", flush=True)
