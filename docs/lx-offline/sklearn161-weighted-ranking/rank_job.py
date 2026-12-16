"""Strict LX held-out ranking-metrics guest."""
import os
import sys
import json
from zipfile import ZipFile
if sys.platform!="wasi" or sys.path[:2]!=["/work/project.zip","/work/dependencies.zip"]:
    raise RuntimeError("strict LX guest required")
os.environ["JOBLIB_MULTIPROCESSING"]="0"
import sklearn
from sklearn.metrics import average_precision_score,roc_auc_score,precision_recall_curve,roc_curve
from rank_eval import observe
if sklearn.__version__!="1.6.1":
    raise RuntimeError("wrong sklearn")
for n in ("sklearn.metrics._ranking","sklearn.metrics._base","sklearn.preprocessing._label"):
    if not sys.modules[n].__file__.startswith("/work/project.zip/"):
        raise RuntimeError("wrong ranking source")
if sys.modules["scipy.integrate._quadrature"].__file__.startswith("/work/"):
    raise RuntimeError("archived SciPy quadrature required")
with ZipFile("/work/project.zip") as z:
    data=json.loads(z.read("job.json"))
print(json.dumps(observe((average_precision_score,roc_auc_score,precision_recall_curve,roc_curve),data),
                 separators=(",",":"),allow_nan=False))
