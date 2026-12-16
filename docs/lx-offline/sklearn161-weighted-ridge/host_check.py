import json
from pathlib import Path
import sys
from types import ModuleType
import numpy as np
import sklearn.linear_model
from ridge_extract import pack_sources
from oracle import DATA,audit
src=pack_sources(Path(__file__).with_name("upstream"))
for n in ("sklearn/linear_model/_base.py","sklearn/linear_model/_ridge.py"):
    key=n[:-3].replace("/",".")
    m=ModuleType(key)
    m.__package__=key.rsplit(".",1)[0]
    exec(compile(src[n],key,"exec"),m.__dict__)
    sys.modules[key]=m
Ridge=sys.modules["sklearn.linear_model._ridge"].Ridge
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


print(json.dumps(dict(host_support_sklearn=sklearn.__version__,model_sources="1.6.1",
                       independent=audit(measure(Ridge,DATA))),sort_keys=True))
