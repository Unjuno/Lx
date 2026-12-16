"""One fixed, offline LX fit and prediction. Not a host fallback."""
import os
import sys

if sys.platform != "wasi":
    raise RuntimeError("this fixture must run inside LX WASI")
os.environ["JOBLIB_MULTIPROCESSING"] = "0"
sys.path[:0] = ["/work/project.zip", "/work/dependencies.zip"]

import numpy as np
from sklearn.base import BaseEstimator, clone
from sklearn.naive_bayes import GaussianNB
import sklearn
import joblib
import joblib._multiprocessing_helpers as helpers
import threadpoolctl

assert sklearn.__version__ == "1.6.1"
assert joblib.__version__ == "1.5.3" and helpers.mp is None
assert threadpoolctl.__version__ == "3.6.0"
for name in ("sklearn", "sklearn.base", "sklearn.naive_bayes"):
    assert sys.modules[name].__file__.startswith("/work/project.zip/")
for name in ("joblib", "threadpoolctl"):
    assert sys.modules[name].__file__.startswith("/work/dependencies.zip/")
for name in ("sklearn.__check_build._check_build", "sklearn.utils._isfinite",
             "sklearn.utils.sparsefuncs_fast", "sklearn.utils.murmurhash",
             "sklearn.utils._openmp_helpers"):
    assert sys.modules[name].__spec__.origin == "built-in", name
assert GaussianNB.__module__ == "sklearn.naive_bayes"
assert issubclass(GaussianNB, BaseEstimator)

X = [[-2, 0], [2, 1], [0, 2], [4, 3], [-1, 1], [3, -1], [1, 0], [1, 4]]
y = [-2, 7, -2, 7, -2, 7, -2, 7]
weights = [1, 1, 2, 1, 2, 3, 1, 2]
queries = [[-2, 1], [3, 0], [1, 1], [1, 3], [0, -1], [1.5, 1.5], [2, 2], [0, 3]]

template = GaussianNB().set_params(var_smoothing=0.0)
est = clone(template)
assert est is not template and est.get_params()["var_smoothing"] == 0.0
assert not hasattr(est, "classes_")
assert est.fit(X, y, sample_weight=weights) is est
assert not hasattr(template, "classes_")
assert est.classes_.tolist() == [-2, 7]
assert est.class_count_.tolist() == [6.0, 7.0]


def check(actual, expected):
    expected = np.asarray(expected)
    assert actual.shape == expected.shape
    assert np.all(np.isfinite(actual))
    assert np.max(np.abs(actual - expected)) < 1e-12


check(est.class_prior_, [6/13, 7/13])
check(est.theta_, [[-1/2, 1], [17/7, 9/7]])
check(est.var_, [[11/12, 2/3], [54/49, 234/49]])
pred = est.predict(queries).tolist()
assert pred == [-2, 7, -2, 7, -2, 7, 7, -2]
proba = est.predict_proba(queries)
assert proba.shape == (8, 2)
check(proba.sum(axis=1), [1.0] * 8)
check(proba[:, 1], [0.0001837331683205125, 0.9979506338606982,
                    0.3475966946783231, 0.8880757408418625,
                    0.2671774223412036, 0.7409451796768367,
                    0.9568894007436569, 0.3165495350252409])
print("GaussianNB", sklearn.__version__, est.class_count_.tolist(), pred)
print("p7", " ".join("%.8f" % value for value in proba[:, 1]))
