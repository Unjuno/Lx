"""Fit weighted 1.6.1 LinearRegression in the original offline LX WASI guest."""
import json
import os
import sys
import zipfile

if sys.platform != "wasi" or sys.path[:2] != ["/work/project.zip", "/work/dependencies.zip"]:
    raise RuntimeError("LX WASI project entry required")
os.environ["JOBLIB_MULTIPROCESSING"] = "0"

import numpy as np
from scipy import linalg, sparse
import sklearn
from sklearn.linear_model import LinearRegression

if sklearn.__version__ != "1.6.1":
    raise RuntimeError("wrong scikit-learn version")
for name in ("sklearn", "sklearn.linear_model", "sklearn.linear_model._base"):
    if not sys.modules[name].__file__.startswith("/work/project.zip/"):
        raise RuntimeError("unexpected module source")
with zipfile.ZipFile("/work/project.zip") as z:
    job = json.loads(z.read("job.json"))
if job["model"] != "linear" or job["format"] not in ("csr", "dense"):
    raise ValueError("unsupported job")
X = np.asarray(job["train"], dtype=float)
Q = np.asarray(job["queries"], dtype=float)
y = np.asarray(job["targets"], dtype=float)
if job["format"] == "csr":
    X = sparse.csr_matrix(X)
    Q = sparse.csr_matrix(Q)
    y = y[:, 0]
fit = LinearRegression(n_jobs=1).fit(X, y, sample_weight=job.get("weights"))
prediction = fit.predict(Q).reshape(len(job["queries"]), -1)
residual = (fit.predict(X) - y).reshape(len(job["train"]), -1)
w = np.asarray(job.get("weights", [1.] * residual.shape[0]), dtype=float)
loss = np.sum(residual**2 * w[:, None], axis=0)
result = {
    "model": "linear",
    "format": job["format"],
    "coefficients": np.atleast_2d(fit.coef_).tolist(),
    "intercepts": np.atleast_1d(fit.intercept_).tolist(),
    "predictions": prediction.tolist(),
    "weighted_sse": loss.tolist(),
}
if job["format"] == "dense":
    result.update(rank=int(fit.rank_), singular_values=fit.singular_.tolist())
elif hasattr(fit, "rank_"):
    raise RuntimeError("CSR did not take the LSQR path")
print(json.dumps(result, sort_keys=True, separators=(",", ":"), allow_nan=False))
