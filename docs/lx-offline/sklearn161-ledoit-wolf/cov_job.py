"""Strict LX dense LedoitWolf covariance/precision verification."""
import json
import os
import sys
from zipfile import ZipFile
if sys.platform!="wasi" or sys.path[:2]!=["/work/project.zip","/work/dependencies.zip"]:
    raise RuntimeError("strict LX guest required")
os.environ["JOBLIB_MULTIPROCESSING"]="0"
import sklearn
from sklearn.covariance import LedoitWolf
from scipy.linalg import pinvh
from cov_eval import eval_covariance
if sklearn.__version__!="1.6.1":
    raise RuntimeError("wrong sklearn")
for n in ("sklearn.covariance._shrunk_covariance","sklearn.covariance._empirical_covariance"):
    if not sys.modules[n].__file__.startswith("/work/project.zip/"):
        raise RuntimeError("wrong covariance method origin")
if not pinvh.__module__.startswith("scipy.linalg."):
    raise RuntimeError("real SciPy pinvh required")
with ZipFile("/work/project.zip") as z:
    data=json.loads(z.read("job.json"))
print(json.dumps(eval_covariance(LedoitWolf,data),separators=(",",":"),allow_nan=False))
