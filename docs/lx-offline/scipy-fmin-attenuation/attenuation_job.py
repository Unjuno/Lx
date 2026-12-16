"""Strict LX evaluation of genuine archived SciPy fmin Nelder–Mead."""
import hashlib
import json
import sys
from zipfile import ZipFile
if sys.platform!="wasi" or sys.path[:2]!=["/work/project.zip","/work/dependencies.zip"]:
    raise RuntimeError("strict LX guest required")
import scipy
from scipy.optimize import fmin
from attenuation_eval import evaluate
mod=sys.modules["scipy.optimize._optimize"]
if scipy.__version__!="1.18.1" or mod.__file__.startswith("/work/") or fmin.__module__!=mod.__name__:
    raise RuntimeError("wrong upstream operation or SciPy origin")
if hashlib.sha256(mod.__loader__.get_data(mod.__file__)).hexdigest()!="f5ad5bc0ec01d9f0adafad622631a59ab8efc90019f41efbbef19c8b2feaf430":
    raise RuntimeError("wrong archived exact optimizer")
with ZipFile("/work/project.zip") as z:
    data=json.loads(z.read("job.json"))
print(json.dumps(evaluate(fmin,data),separators=(",",":"),allow_nan=False))
