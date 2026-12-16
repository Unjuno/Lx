"""Run genuine dense weighted Ridge on exact collinearity."""
import json
import os
import sys
from zipfile import ZipFile
if sys.platform!="wasi" or sys.path[:2]!=["/work/project.zip","/work/dependencies.zip"]:
    raise RuntimeError("strict LX guest required")
os.environ["JOBLIB_MULTIPROCESSING"]="0"
import numpy as np
import numpy.linalg._umath_linalg
import sklearn
from sklearn.linear_model import Ridge
if sklearn.__version__!="1.6.1":
    raise RuntimeError("wrong sklearn")
for n in ("sklearn.linear_model._ridge","sklearn.linear_model._base"):
    if not sys.modules[n].__file__.startswith("/work/project.zip/"):
        raise RuntimeError("wrong Ridge origin")
if numpy.linalg._umath_linalg.__spec__.origin!="built-in":
    raise RuntimeError("native NumPy SVD required")
with ZipFile("/work/project.zip") as z:
    data=json.loads(z.read("job.json"))

def measure(Ridge,data):
    X,Y,W,H=(np.array(data[k],dtype=np.float64) for k in ("train","targets","weights","holdout"))
    out=[]
    for penalty in data["penalties"]:
        m=Ridge(alpha=np.array(penalty,dtype=np.float64),solver="svd")
        m.fit(X,Y,sample_weight=W)
        pred=m.predict(X)
        res=pred-Y
        loss=np.sum(W[:,None]*res**2,axis=0)+np.array(penalty)*np.sum(m.coef_**2,axis=1)
        g=(X.T@(W[:,None]*res)).T + np.array(penalty)[:,None]*m.coef_
        out.append(dict(solver=m.solver_,coefficients=m.coef_.tolist(),intercept=m.intercept_.tolist(),
            holdout=m.predict(H).tolist(),weighted_objective=loss.tolist(),grad_coef=g.tolist(),
            grad_intercept=np.sum(W[:,None]*res,axis=0).tolist()))
    return out

print(json.dumps(measure(Ridge,data),separators=(",",":"),allow_nan=False))
