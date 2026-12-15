"""Fixed synthetic sensor-drift logistic research fixture (LX 140 WASI only)."""
import json
import sys
assert sys.platform=="wasi"

def mark(s):
    print("LX_DRIFT_PHASE:"+s,flush=True)

def dotsummary(a,b):
    assert a.shape==b.shape
    p=a.tolist(); y=b.tolist()
    pos=[v for v,t in zip(p,y,strict=True) if t==1]
    neg=[v for v,t in zip(p,y,strict=True) if t==0]
    assert pos and neg
    return sum(1.0 if a>b else 0.5 if a==b else 0.0 for a in pos for b in neg)/(len(pos)*len(neg))

import numpy as np
import sklearn
from sklearn.linear_model import LogisticRegression
from sklearn._loss import _loss
from scipy.optimize import _lbfgsb, minimize
assert sklearn.__version__=="1.9.1"
assert LogisticRegression.__module__=="sklearn.linear_model._logistic"
assert _loss.__spec__.origin==_lbfgsb.__spec__.origin=="built-in"
assert _loss.CyHalfBinomialLoss.__name__=="CyHalfBinomialLoss"
assert _lbfgsb.setulb.__name__=="setulb"
assert minimize.__module__=="scipy.optimize._minimize"
mark("public_and_native_ready")

with open("/work/dataset.bin","rb") as f:
    d=json.load(f)
a,b=d["train"],d["heldout"]
x=np.asarray(a["x"],dtype=np.float64);y=np.asarray(a["y"],dtype=np.int64)
u=np.asarray(b["x"],dtype=np.float64);v=np.asarray(b["y"],dtype=np.int64)
assert (x.shape,y.shape,u.shape,v.shape)==((192,6),(192,),(64,6),(64,))
assert set(a["batch"])==set(range(12)) and set(b["batch"])==set(range(12,16))
assert d["solver"]=={"name":"lbfgs","C":0.75,"fit_intercept":True,"tol":1e-10,"max_iter":80}
assert np.isfinite(x).all() and np.isfinite(u).all()
mark("fit_begin")
model=LogisticRegression(C=0.75,solver="lbfgs",fit_intercept=True,tol=1e-10,max_iter=80).fit(x,y)
mark("fit_complete")
pred=model.predict(u)
ph=model.predict_proba(u)[:,1]
z=model.decision_function(x);zh=model.decision_function(u)
w=model.coef_[0]
assert pred.shape==ph.shape==(64,) and model.classes_.tolist()==[0,1]
assert np.all(np.logical_and(ph>0,ph<1)) and 0<model.n_iter_[0]<=80
conf=[[int(np.sum((v==i)&(pred==j))) for j in (0,1)]for i in (0,1)]
mark("heldout_complete")
print(json.dumps({
    "estimator_module":model.__class__.__module__,"python":sys.version.split()[0],
    "platform":sys.platform,"sklearn":sklearn.__version__,"loss_origin":_loss.__spec__.origin,
    "solver_origin":_lbfgsb.__spec__.origin,"optimizer_module":minimize.__module__,
    "classes":model.classes_.tolist(),"intercept":float(model.intercept_[0]),"coef":w.tolist(),
    "iterations":model.n_iter_.tolist(),"train_positive":int(y.sum()),"heldout_positive":int(v.sum()),
    "mean_regularized_objective":float(np.mean(np.logaddexp(0,z)-y*z)+np.dot(w,w)/(2*0.75*len(x))),
    "heldout":{"accuracy":float(np.mean(pred==v)),"labels":pred.tolist(),"auc":dotsummary(ph,v),
               "brier":float(np.mean((ph-v)**2)),"log_loss":float(np.mean(np.logaddexp(0,zh)-v*zh)),
               "confusion":conf},
    "probabilities_class_1":ph.tolist(),
},sort_keys=True,separators=(",",":"),allow_nan=False),flush=True)
