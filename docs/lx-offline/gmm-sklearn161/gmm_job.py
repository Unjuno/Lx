import json,os,sys
from zipfile import ZipFile
if sys.platform!="wasi" or sys.path[:2]!=["/work/project.zip","/work/dependencies.zip"]:
    raise RuntimeError("strict LX guest required")
os.environ["JOBLIB_MULTIPROCESSING"]="0"
import sklearn
from sklearn.mixture import GaussianMixture
from scipy.special import logsumexp
from gmm_eval import evaluate
assert sklearn.__version__=="1.6.1" and logsumexp.__module__.startswith("scipy.special.")
assert sys.modules["sklearn.mixture._gaussian_mixture"].__file__.startswith("/work/project.zip/")
with ZipFile("/work/project.zip") as f:
    d=json.loads(f.read("job.json"))
print(json.dumps(evaluate(GaussianMixture,d),separators=(",",":"),allow_nan=False))
