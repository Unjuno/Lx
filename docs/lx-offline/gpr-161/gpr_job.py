"""Scoped upstream sklearn GP workload, executed only in a strict LX guest."""
import json
import math
import os
import sys
from zipfile import ZipFile

if sys.platform!="wasi" or sys.path[:2]!=["/work/project.zip","/work/dependencies.zip"]:
    raise RuntimeError("strict LX guest required")
os.environ["JOBLIB_MULTIPROCESSING"]="0"
import numpy as np
import scipy.linalg
import scipy.linalg._flapack
import sklearn
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import RBF

if sklearn.__version__!="1.6.1":
    raise RuntimeError("wrong sklearn version")
for n in ("sklearn.gaussian_process._gpr","sklearn.gaussian_process.kernels"):
    if not sys.modules[n].__file__.startswith("/work/project.zip/"):
        raise RuntimeError("wrong estimator source")
if scipy.linalg._flapack.__spec__.origin!="built-in":
    raise RuntimeError("native WASI LAPACK required")
with ZipFile("/work/project.zip") as archive:
    d=json.loads(archive.read("job.json"))
x=np.asarray(d["train"],dtype=np.float64)
q=np.asarray(d["query"],dtype=np.float64)
y=np.asarray(d["target"],dtype=np.float64)
alpha=np.asarray(d["noise_variance"],dtype=np.float64)
m=GaussianProcessRegressor(kernel=RBF(1/math.sqrt(2*math.log(2)),length_scale_bounds="fixed"),
                           optimizer=None, normalize_y=False,alpha=alpha).fit(x,y)
mean,cov=m.predict(q,return_cov=True)
again,std=m.predict(q,return_std=True)
assert np.array_equal(mean,again)
print(json.dumps(dict(mean=mean.tolist(),cov=cov.tolist(),std=std.tolist(),
                      lml=float(m.log_marginal_likelihood_value_)),
                 separators=(",",":"),allow_nan=False))
