"""Strict LX genuine sklearn weighted decision-tree class."""
import os
import sys
import json
from zipfile import ZipFile
if sys.platform!="wasi" or sys.path[:2]!=["/work/project.zip","/work/dependencies.zip"]:
    raise RuntimeError("strict LX guest required")
os.environ["JOBLIB_MULTIPROCESSING"]="0"
import sklearn
from sklearn.tree import DecisionTreeClassifier
from tree_eval import measure
if sklearn.__version__!="1.6.1" or not sys.modules["sklearn.tree._classes"].__file__.startswith("/work/project.zip/"):
    raise RuntimeError("wrong sklearn version or class origin")
for name in ("_criterion","_splitter","_partitioner","_tree","_utils"):
    from importlib import import_module
    if import_module("sklearn.tree."+name).__spec__.origin!="built-in":
        raise RuntimeError("real WASI tree extensions required")
with ZipFile("/work/project.zip") as z:
    data=json.loads(z.read("job.json"))
print(json.dumps(measure(DecisionTreeClassifier,data),separators=(",",":"),allow_nan=False))
