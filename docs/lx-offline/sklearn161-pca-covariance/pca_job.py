"""Test dense covariance_eigh PCA, in both unwhitened and whitened two-component bases."""
import os
import sys
import json
from zipfile import ZipFile
if sys.platform!="wasi" or sys.path[:2]!=["/work/project.zip","/work/dependencies.zip"]:
    raise RuntimeError("strict LX guest required")
os.environ["JOBLIB_MULTIPROCESSING"]="0"
import numpy as np
import numpy.linalg._umath_linalg
import sklearn
from sklearn.decomposition import PCA
if sklearn.__version__!="1.6.1":
    raise RuntimeError("wrong sklearn")
for name in ("sklearn.decomposition._pca","sklearn.decomposition._base"):
    if not sys.modules[name].__file__.startswith("/work/project.zip/"):
        raise RuntimeError("wrong PCA origin")
if numpy.linalg._umath_linalg.__spec__.origin!="built-in":
    raise RuntimeError("native NumPy eigen backend required")
with ZipFile("/work/project.zip") as z:
    obj=json.loads(z.read("job.json"))
x=np.array(obj["train"],dtype=np.float64)
h=np.array(obj["holdout"],dtype=np.float64)
out={}
for whiten in (False,True):
    m=PCA(n_components=2,svd_solver="covariance_eigh",whiten=whiten)
    fit=m.fit_transform(x)
    test=m.transform(h)
    rec=m.inverse_transform(test)
    out[str(int(whiten))]=dict(
        fit=fit.tolist(),test=test.tolist(),rec=rec.tolist(),components=m.components_.tolist(),
        ratio=m.explained_variance_ratio_.tolist(),variance=m.explained_variance_.tolist(),
        noise=float(m.noise_variance_),singular=m.singular_values_.tolist(),mean=m.mean_.tolist(),
        solver=m._fit_svd_solver,samples=m.n_samples_)
print(json.dumps(out,separators=(",",":"),allow_nan=False))
