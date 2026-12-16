"""Strict offline LX: k-means++ and original cluster metrics on two 96-row datasets."""
import os
import sys

if sys.platform != "wasi":
    raise RuntimeError("this fixture must run inside LX WASI")
os.environ["JOBLIB_MULTIPROCESSING"] = "0"
assert sys.path[:2] == ["/work/project.zip", "/work/dependencies.zip"]

import numpy as np
import sklearn
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score, fowlkes_mallows_score, pair_confusion_matrix, rand_score
from sklearn.metrics.cluster import contingency_matrix

assert sklearn.__version__ == "1.6.1"
for name in ("sklearn", "sklearn.cluster._kmeans", "sklearn.metrics.cluster._supervised"):
    assert sys.modules[name].__file__.startswith("/work/project.zip/"), name
assert sys.modules["sklearn.cluster._k_means_lloyd"].__spec__.origin == "built-in"
assert adjusted_rand_score.__module__ == "sklearn.metrics.cluster._supervised"


def run(seed, centers, noise, inertia):
    rng = np.random.default_rng(seed)
    truth = np.repeat(np.arange(3), 32)
    centers = np.array(centers, dtype=float)
    shape = (96, centers.shape[1])
    X = np.repeat(centers, 32, axis=0) + rng.normal(0, noise, shape)
    model = KMeans(n_clusters=3, init="k-means++", random_state=seed, n_init=1).fit(X)
    assert model._n_threads == 1 and model._algorithm == "lloyd"
    assert abs(model.inertia_ - inertia) < 1e-10
    centers_labels = model.predict(centers)
    assert len(set(centers_labels)) == 3
    assert np.array_equal(centers_labels[truth], model.labels_)
    assert adjusted_rand_score(truth, model.labels_) == 1
    # Six reassigned rows. Score invariance must not rely on the assigned cluster IDs.
    wrong = model.labels_.copy()
    wrong[[0, 2, 32, 64, 65, 66]] = wrong[[32, 64, 66, 1, 33, 36]]
    assert np.array_equal(contingency_matrix(truth, wrong)[:, centers_labels],
                          [[30, 1, 1], [0, 31, 1], [1, 2, 29]])
    pairs = pair_confusion_matrix(truth, wrong)
    assert pairs.tolist() == [[5776, 368], [362, 2614]]
    score = adjusted_rand_score(truth, wrong)
    assert abs(score - 155888/190563) < 1e-12
    assert abs(rand_score(truth, wrong) - 839/912) < 1e-12
    assert abs(fowlkes_mallows_score(truth, wrong)**2 - 1708249/2218608) < 1e-12
    print("96x%d SSE %.8f ARI 1 perturbed %.8f" % (shape[1], model.inertia_, score), flush=True)


run(8, [[-5, 0], [5, 0], [0, 7]], .2, 8.113952985717198)
run(11, [[-7, 0, 0, 0, 0, 0], [7, 0, 0, 0, 0, 0], [0, 9, 0, 0, 0, 0]], .18,
    16.511596856732467)
