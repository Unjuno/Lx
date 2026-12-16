"""LX WASI: original Linux KMeans case, out-of-sample checks and weighted 3-D fit."""
import os
import sys

if sys.platform != "wasi":
    raise RuntimeError("this fixture must run inside LX WASI")
os.environ["JOBLIB_MULTIPROCESSING"] = "0"
assert sys.path[:2] == ["/work/project.zip", "/work/dependencies.zip"]

import numpy as np
import sklearn
from sklearn.cluster import KMeans
from sklearn.utils._openmp_helpers import _openmp_parallelism_enabled
from sklearn.base import BaseEstimator, clone

assert sklearn.__version__ == "1.6.1"
assert issubclass(KMeans, BaseEstimator) and KMeans.__module__ == "sklearn.cluster._kmeans"
for name in ("sklearn", "sklearn.base", "sklearn.cluster", "sklearn.cluster._kmeans",
             "sklearn.metrics.pairwise"):
    assert sys.modules[name].__file__.startswith("/work/project.zip/"), name
for name in ("sklearn.utils._cython_blas", "scipy.linalg.cython_blas",
             "sklearn.cluster._k_means_common", "sklearn.cluster._k_means_lloyd"):
    assert sys.modules[name].__spec__.origin == "built-in", name
assert not _openmp_parallelism_enabled()
assert "dgemm" in sys.modules["scipy.linalg.cython_blas"].__pyx_capi__


def verify(model, centers, labels, expected_loss, queries, expected):
    assert model._algorithm == "lloyd" and model._n_threads == 1
    assert model.n_iter_ == 2
    assert model.labels_.tolist() == labels
    assert np.max(np.abs(model.cluster_centers_ - centers)) < 1e-12
    assert abs(model.inertia_ - expected_loss) < 1e-12
    prediction = model.predict(queries).tolist()
    assert prediction == expected
    dist = model.transform(queries)
    direct = np.sum((np.asarray(queries)[:, None, :] - np.asarray(centers))**2, axis=2)
    assert dist.shape == direct.shape and np.max(np.abs(dist**2 - direct)) < 1e-10
    return prediction


x = np.array([[0., 0.], [0., 1.], [10., 10.], [10., 11.]])
r = KMeans(n_clusters=2, init=np.array([[0., 0.], [10., 10.]]),
           n_init=1, random_state=3).fit(x)
legacy = verify(r, [[0., .5], [10., 10.5]], [0, 0, 1, 1], 1.,
                [[0, -2], [5, 5.25], [5, 5.5], [5, 5.75], [10, 2], [-2, 13],
                 [13, -3], [10, 10.5], [0, .5], [-50, 61]],
                [0, 0, 0, 1, 1, 1, 0, 1, 0, 1])
print("KMeans", sklearn.__version__, "legacy", float(r.inertia_), legacy, flush=True)
template = KMeans(n_clusters=3, init=np.array([[0., 0., 0.], [10., 3., 1.], [-4., 8., 7.]]),
                  n_init=1, random_state=3)
model = clone(template).fit(
    [[0, -1, 1], [9, 4, 1], [-5, 8, 8], [0, 0, 0], [10, 3, 1],
     [-4, 8, 7], [1, 1, -1], [11, 2, 2], [-3, 9, 6]],
    sample_weight=[1, 2, 3, 3, 1, 2, 2, 1, 1])
assert not hasattr(template, "labels_")
weighted = verify(model, [[1/3, 1/6, -1/6], [39/4, 13/4, 5/4], [-13/3, 49/6, 22/3]],
                  [0, 1, 2, 0, 1, 2, 0, 1, 2], 83/4,
                  [[0, 1, 0], [8, 3, 2], [-1, 7, 5], [5, 2, 0], [-2, 4, 3],
                   [2, 6, 4], [-1, -2, 9], [6, 1, 3]],
                  [0, 1, 2, 0, 0, 0, 0, 1])
print("weighted %.6f" % model.inertia_, weighted)
