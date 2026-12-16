import json,os,sys
from zipfile import ZipFile
if sys.platform!="wasi" or sys.path[:2]!=["/work/project.zip","/work/dependencies.zip"]:
    raise RuntimeError("strict LX guest required")
os.environ["JOBLIB_MULTIPROCESSING"]="0"
import sklearn
from sklearn.kernel_ridge import KernelRidge
from sklearn.metrics.pairwise import polynomial_kernel
from scipy.linalg import solve
from krr_eval import evaluate
assert sklearn.__version__=="1.6.1" and solve.__module__.startswith("scipy.linalg.")
assert all(sys.modules[n].__file__.startswith("/work/project.zip/") for n in
           ("sklearn.kernel_ridge","sklearn.linear_model._ridge","sklearn.metrics.pairwise"))
with ZipFile("/work/project.zip") as f:
    d=json.loads(f.read("job.json"))
print(json.dumps(evaluate(KernelRidge,polynomial_kernel,d),separators=(",",":"),allow_nan=False))
