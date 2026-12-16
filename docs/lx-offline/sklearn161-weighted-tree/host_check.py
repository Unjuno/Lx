"""Exact upstream Python classes atop compatible host-native extensions."""
from hashlib import sha256,sha1
import ast
import json
from zipfile import ZipFile
import sklearn.utils.validation as host_validation
from pathlib import Path
from types import ModuleType
import sys
import sklearn
import sklearn.tree
from tree_eval import measure
from oracle import audit,DATA
source=(Path(__file__).with_name("upstream")/"sklearn/tree/_classes.py").read_bytes()
assert sha256(source).hexdigest()=="6c2adae99e8f6c1bd4be58946ee13b302e80ad89292e209d21a10d50a5242fd1"
assert sha1(b"blob %d\x00"%len(source)+source).hexdigest()=="646aa7fb034c4dcce9d2330d837d194a3e20f10e"
name="sklearn.tree._classes"
m=ModuleType(name)
m.__package__="sklearn.tree"
previous=sys.modules[name]
sys.modules[name]=m
exec(compile(source,"<pinned upstream tree class module>","exec"),m.__dict__)
# Host 1.8 made dtype keyword-only; preserve exact archived 1.6.1 helper.
with ZipFile(sys.argv[1]) as z:
    support=z.read("sklearn/utils/validation.py")
assert sha256(support).hexdigest()=="8edffbaee09928cf7b8274690ebf29e45840929f526605ff513f001b36b80295"
node=next(x for x in ast.parse(support).body if isinstance(x,ast.FunctionDef) and x.name=="_check_sample_weight")
ns=dict(vars(host_validation))
exec(compile(ast.Module(body=[node],type_ignores=[]),"<pinned upstream weight validation>","exec"),ns)
m._check_sample_weight=ns[node.name]
out=measure(m.DecisionTreeClassifier,DATA)
body=json.dumps(out,separators=(",",":"),allow_nan=False)
assert len(body)<4000
stock_out=measure(previous.DecisionTreeClassifier,DATA)
assert out==stock_out
print(json.dumps(dict(host_native_sklearn=sklearn.__version__,python_class_source="1.6.1",stdout_bytes=len(body)+1,
                       independent=audit(out)),sort_keys=True))
