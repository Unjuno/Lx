"""Legacy four-row KMeans acceptance in an actual WASI runtime."""
from importlib import metadata
import json
import sys

if sys.platform != "wasi":
    raise SystemExit("WASI runtime required; a host import is not acceptance")

import numpy as np
import sklearn
from sklearn.cluster import KMeans
from sklearn.cluster import _k_means_lloyd

assert sklearn.__version__ == "1.9.1"
try:
    distribution = metadata.version("scikit-learn")
except metadata.PackageNotFoundError:
    distribution = None
assert distribution is None, distribution
assert KMeans.__module__ == "sklearn.cluster._kmeans"
assert sklearn.__file__.replace("\\", "/").endswith("/sklearn/__init__.pyc")
assert _k_means_lloyd.__spec__.origin == "built-in", _k_means_lloyd.__spec__
assert _k_means_lloyd.lloyd_iter_chunked_dense.__module__ == "sklearn.cluster._k_means_lloyd"

x = np.array([[0., 0.], [0., 1.], [10., 10.], [10., 11.]])
init = np.array([[0., 0.], [10., 10.]])
fit = KMeans(n_clusters=2, init=init, n_init=1, random_state=3).fit(x)
assert isinstance(fit, KMeans) and fit.algorithm == "lloyd"
assert fit.cluster_centers_.shape == (2, 2)
assert np.isfinite(fit.cluster_centers_).all()
assert np.array_equal(fit.cluster_centers_, [[0., .5], [10., 10.5]])
assert fit.labels_.tolist() == [0, 0, 1, 1] == fit.predict(x).tolist()
assert fit.inertia_ == 1.0
print(json.dumps({
    "estimator": "sklearn.cluster.KMeans",
    "estimator_module": KMeans.__module__,
    "sklearn": sklearn.__version__,
    "scikit_learn_distribution": distribution,
    "numpy": np.__version__,
    "python": sys.version.split()[0],
    "platform": sys.platform,
    "lloyd_kernel": _k_means_lloyd.__spec__.origin,
    "random_state": fit.random_state,
    "centers": fit.cluster_centers_.tolist(),
    "labels": fit.labels_.tolist(),
    "inertia": fit.inertia_,
    "iterations": fit.n_iter_,
}, sort_keys=True, separators=(",", ":"), allow_nan=False))
