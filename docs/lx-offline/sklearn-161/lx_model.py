"""Read a bounded job from the trusted LX project and fit in the WASI guest."""
import json
import os
import sys
import zipfile

if sys.platform != "wasi" or sys.path[:2] != ["/work/project.zip", "/work/dependencies.zip"]:
    raise RuntimeError("LX WASI project entry required")
os.environ["JOBLIB_MULTIPROCESSING"] = "0"

import numpy as np
import sklearn

if sklearn.__version__ != "1.6.1" or not sklearn.__file__.startswith("/work/project.zip/"):
    raise RuntimeError("unexpected scikit-learn build")
with zipfile.ZipFile("/work/project.zip") as z:
    job = json.loads(z.read("job.json"))
X = np.asarray(job["train"], dtype=float)
q = np.asarray(job["queries"], dtype=float)
w = job.get("weights")

if job["model"] == "gaussian":
    from sklearn.naive_bayes import GaussianNB
    fitted = GaussianNB().fit(X, job["labels"], sample_weight=w)
    posterior = fitted.predict_proba(q)
    if not np.allclose(posterior.sum(axis=1), 1, rtol=0, atol=1e-10):
        raise ArithmeticError("invalid posterior")
    result = {"classes": fitted.classes_.tolist(), "probabilities": posterior.tolist()}
elif job["model"] == "kmeans":
    from sklearn.cluster import KMeans
    init = np.asarray(job["centers"], dtype=float)
    fitted = KMeans(n_clusters=len(init), init=init, n_init=1, random_state=3,
                    algorithm="lloyd").fit(X, sample_weight=w)
    if len(set(fitted.labels_.tolist())) != len(init):
        raise ArithmeticError("empty cluster")
    result = {"centers": fitted.cluster_centers_.tolist(), "inertia": float(fitted.inertia_),
              "iterations": int(fitted.n_iter_)}
else:
    raise ValueError("unsupported model")
result.update(model=job["model"], predictions=fitted.predict(q).tolist())
print(json.dumps(result, sort_keys=True, separators=(",", ":"), allow_nan=False))
