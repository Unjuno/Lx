"""Fixed trusted formula only; user data never supplies Patsy code."""
import hashlib,json,math,sys
from zipfile import ZipFile
import numpy as np
import patsy
from patsy import dmatrix,build_design_matrices,PatsyError
FORMULA="1 + C(batch, Sum, levels=['A', 'B', 'C']) * center(x)"
with ZipFile("/work/project.zip") as z:
    raw=z.read("model.json")
dg=hashlib.sha256(raw).hexdigest()
def need(ok):
    if not ok:raise ValueError("invalid fixed batch calibration input")
def data(d,train=False,unknown=False):
    keys={"batch","x","y"} if train else {"batch","x"}
    need(type(d) is dict and set(d)==keys and all(type(d[k]) is list for k in keys))
    n=len(d["batch"]);need(1<=n<=12 and all(len(d[k])==n for k in keys))
    need(all(type(z) is str and z in ("D",) if unknown else type(z) is str and z in ("A","B","C") for z in d["batch"]))
    for k in keys-{"batch"}:need(all(type(v) in (int,float) and math.isfinite(v) and abs(v)<=100 for v in d[k]))
    return d
need(len(sys.argv)==2 and dg==sys.argv[1] and len(raw)<=1024 and patsy.__version__=="1.0.3")
m=json.loads(raw); need(type(m) is dict and set(m)=={"schema","train","holdout","unknown"} and m["schema"]=="lx-patsy-batch-v1")
tr,ho,bad=data(m["train"],train=True),data(m["holdout"]),data(m["unknown"],unknown=True)
X=dmatrix(FORMULA,tr,eval_env=-1,NA_action="raise")
hold=build_design_matrices([X.design_info],ho,NA_action="raise")[0]
try:
    build_design_matrices([X.design_info],bad,NA_action="raise")
except PatsyError as e:
    need("does not match any of the expected levels" in str(e))
    refused=True
else:
    raise RuntimeError("unknown category accepted")
coef,_,rank,_=np.linalg.lstsq(np.asarray(X),np.asarray(tr["y"]),rcond=None)
need(rank==6)
out=dict(schema="lx-patsy-batch-result-v1",patsy=patsy.__version__,model_sha256=dg,rank=int(rank),
         columns=X.design_info.column_names,train=np.asarray(X).tolist(),held_out=np.asarray(hold).tolist(),
         coefficients=coef.tolist(),prediction=(hold@coef).tolist(),rejected_unknown=refused)
print(json.dumps(out,separators=(",",":"),allow_nan=False))
