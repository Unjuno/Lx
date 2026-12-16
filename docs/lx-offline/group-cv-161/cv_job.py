"""Strict LX job comparing held-out row and group validation."""
import json
import os
import sys
from zipfile import ZipFile

if sys.platform!="wasi" or sys.path[:2]!=["/work/project.zip","/work/dependencies.zip"]:
    raise RuntimeError("strict LX guest required")
os.environ["JOBLIB_MULTIPROCESSING"]="0"
import sklearn
import sklearn.model_selection
from sklearn.naive_bayes import GaussianNB
from cv_eval import compare

if sklearn.__version__!="1.6.1":
    raise RuntimeError("wrong sklearn version")
for name in ("sklearn.model_selection._split","sklearn.naive_bayes","cv_eval"):
    if not sys.modules[name].__file__.startswith("/work/project.zip/"):
        raise RuntimeError("wrong upstream package origin")
with ZipFile("/work/project.zip") as z:
    data=json.loads(z.read("job.json"))
print(json.dumps(compare(sklearn.model_selection,GaussianNB,data),
                 separators=(",",":"),allow_nan=False))
