"""Strict LX GaussianNB streaming fixture."""
import os
import sys
import json
from zipfile import ZipFile
if sys.platform!="wasi" or sys.path[:2]!=["/work/project.zip","/work/dependencies.zip"]:
    raise RuntimeError("strict LX guest required")
os.environ["JOBLIB_MULTIPROCESSING"]="0"
import sklearn
from sklearn.naive_bayes import GaussianNB
from stream_eval import evaluate
if sklearn.__version__!="1.6.1" or not sys.modules["sklearn.naive_bayes"].__file__.startswith("/work/project.zip/"):
    raise RuntimeError("wrong sklearn version or origin")
with ZipFile("/work/project.zip") as z:
    data=json.loads(z.read("job.json"))
    out=evaluate(GaussianNB,data,lambda:z.open("stream.json"))
print(json.dumps(out,separators=(",",":"),allow_nan=False))
