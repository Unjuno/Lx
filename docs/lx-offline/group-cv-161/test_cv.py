"""Host check of pinned splitters and GaussianNB against independent folds."""
from hashlib import sha1
from pathlib import Path
import copy
import json
import sys
import types
import sklearn

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from cv_extract import select
from cv_eval import compare
from cv_oracle import observe


def executable(package,name,body):
    mod=types.ModuleType(package+"."+name)
    mod.__package__=package
    sys.modules[mod.__name__]=mod
    exec(compile(body,mod.__name__,"exec"),mod.__dict__)
    return mod


root=Path(sys.argv[1])
nb=(Path(sys.argv[2])/"sklearn/naive_bayes.py").read_bytes()
assert sha1(b"blob %d\x00"%len(nb)+nb).hexdigest()=="0bb2daab25d0b43f584527e6a588cb567fa92bbd"
mods=executable("sklearn.model_selection","_lx_reference_splits",select(root))
est=executable("sklearn","_lx_reference_nb",nb)
raw=(HERE/"cv-job.json").read_bytes()
out=compare(mods,est.GaussianNB,json.loads(raw))
payload=json.dumps(out,separators=(",",":"),allow_nan=False).encode()
checked=observe(raw,payload)
bad=[]
for fld,value in [("test",[0]*9),("probability",[.5]*9),("label",[2]*9)]:
    x=copy.deepcopy(out)
    x["group"][0][fld]=value
    bad.append(json.dumps(x).encode())
x=copy.deepcopy(out);x["group"]=x["row"];bad.append(json.dumps(x).encode())
x=copy.deepcopy(out);x["group"].pop();bad.append(json.dumps(x).encode())
bad.append(b'{"row":[],"row":[],"group":[]}')
for v in bad:
    try: observe(raw,v)
    except ValueError: continue
    raise AssertionError("accepted corrupt split or posterior")
print(json.dumps(dict(scope="host_cv_leakage_controls",hosted=False,guest_count=0,
      sklearn_support=sklearn.__version__,upstream_estimator="1.6.1",upstream_splitters="1.6.1",
      bytes=len(payload),corrupt_rejections=len(bad),verification=checked),allow_nan=False))
