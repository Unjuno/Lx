"""Fixed honest calibration comparison in a strict LX guest."""
import json
import os
import sys
from zipfile import ZipFile

if sys.platform!="wasi" or sys.path[:2]!=["/work/project.zip","/work/dependencies.zip"]:
    raise RuntimeError("strict LX guest required")
os.environ["JOBLIB_MULTIPROCESSING"]="0"
import sklearn
from sklearn.naive_bayes import GaussianNB
from sklearn._lx_calibration_scores import calibration_curve,brier_score_loss
from cal_eval import compare

if sklearn.__version__!="1.6.1":
    raise RuntimeError("wrong sklearn version")
for name in ("sklearn.naive_bayes","sklearn._lx_calibration_scores","cal_eval"):
    if not sys.modules[name].__file__.startswith("/work/project.zip/"):
        raise RuntimeError("wrong package origin")
with ZipFile("/work/project.zip") as z:
    data=json.loads(z.read("job.json"))
print(json.dumps(compare(GaussianNB,calibration_curve,brier_score_loss,data),
                 separators=(",",":"),allow_nan=False))
