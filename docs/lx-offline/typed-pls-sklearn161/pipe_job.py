import json,os,sys
from zipfile import ZipFile
if sys.platform!="wasi" or sys.path[:2]!=["/work/project.zip","/work/dependencies.zip"]:
    raise RuntimeError("strict LX guest required")
os.environ["JOBLIB_MULTIPROCESSING"]="0"
import sklearn
from sklearn.cross_decomposition import PLSRegression
from sklearn.impute import SimpleImputer
from scipy.linalg import pinv
from pipe_eval import evaluate
assert sklearn.__version__=="1.6.1" and pinv.__module__.startswith("scipy.linalg.")
assert sys.modules["sklearn.cross_decomposition._pls"].__file__.startswith("/work/project.zip/")
with ZipFile("/work/project.zip") as f:
    raw=f.read("job.json")
print(json.dumps(evaluate(SimpleImputer,PLSRegression,raw),separators=(",",":"),allow_nan=False))
