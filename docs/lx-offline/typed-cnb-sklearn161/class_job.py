import json,os,sys
from zipfile import ZipFile
if sys.platform!="wasi" or sys.path[:2]!=["/work/project.zip","/work/dependencies.zip"]:
    raise RuntimeError("strict LX guest required")
os.environ["JOBLIB_MULTIPROCESSING"]="0"
import sklearn
from sklearn.naive_bayes import ComplementNB
from scipy.special import logsumexp
from sklearn.metrics import average_precision_score,roc_auc_score
from class_eval import evaluate
assert sklearn.__version__=="1.6.1" and logsumexp.__module__.startswith("scipy.special.")
assert sys.modules["sklearn.naive_bayes"].__file__.startswith("/work/project.zip/")
with ZipFile("/work/project.zip") as f:
    raw=f.read("job.json")
print(json.dumps(evaluate(ComplementNB,average_precision_score,roc_auc_score,raw),separators=(",",":"),allow_nan=False))
