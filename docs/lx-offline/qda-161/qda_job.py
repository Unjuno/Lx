"""Two small strict LX fits of genuine sklearn 1.6.1 QDA."""
import json
import os
import sys
from zipfile import ZipFile

if sys.platform!="wasi" or sys.path[:2]!=["/work/project.zip","/work/dependencies.zip"]:
    raise RuntimeError("strict LX guest required")
os.environ["JOBLIB_MULTIPROCESSING"]="0"
import numpy.linalg._umath_linalg
import sklearn
from sklearn.discriminant_analysis import QuadraticDiscriminantAnalysis
from qda_eval import compute

if sklearn.__version__!="1.6.1":
    raise RuntimeError("wrong sklearn version")
if not sys.modules["sklearn.discriminant_analysis"].__file__.startswith("/work/project.zip/"):
    raise RuntimeError("wrong QDA source")
if numpy.linalg._umath_linalg.__spec__.origin!="built-in":
    raise RuntimeError("native WASI NumPy linalg required")
with ZipFile("/work/project.zip") as z:
    data=json.loads(z.read("job.json"))
print(json.dumps(compute(QuadraticDiscriminantAnalysis,data),separators=(",",":"),allow_nan=False))
