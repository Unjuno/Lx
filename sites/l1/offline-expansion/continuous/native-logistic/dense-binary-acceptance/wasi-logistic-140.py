"""One genuine binary LogisticRegression acceptance on the exact 140 offline pair."""
import json
import sys

assert sys.platform == "wasi"
report={"platform":sys.platform,"python":sys.version.split()[0],"public_export":False,
        "fit_run":False,"predict_run":False}

def phase(name):
    print("LX_LOGISTIC_PHASE:"+name,flush=True)

stage="load_pinned_data"
try:
    with open("/work/dataset.bin","rb") as file:
        data=json.load(file)
    stage="import_sklearn"
    import numpy as np
    import sklearn
    report["sklearn"]=sklearn.__version__
    assert sklearn.__version__=="1.9.1"
    assert sklearn.__file__.replace("\\","/").endswith("/sklearn/__init__.pyc")
    phase("sklearn_ready")

    stage="public_estimator_import"
    from sklearn.linear_model import LogisticRegression
    assert LogisticRegression.__module__=="sklearn.linear_model._logistic"
    report["public_export"]=True
    phase("public_estimator_ready")

    stage="genuine_native_loss_and_optimizer"
    from sklearn._loss import _loss as real_loss
    from scipy.optimize import _lbfgsb, minimize
    assert real_loss.__spec__.origin==_lbfgsb.__spec__.origin=="built-in"
    assert real_loss.CyHalfBinomialLoss.__name__=="CyHalfBinomialLoss"
    assert _lbfgsb.setulb.__name__=="setulb"
    assert minimize.__module__=="scipy.optimize._minimize"
    report.update({"loss_origin":real_loss.__spec__.origin,
                   "solver_origin":_lbfgsb.__spec__.origin,
                   "optimizer_module":minimize.__module__})
    phase("real_loss_and_solver_ready")

    stage="fixture_validation"
    x=np.asarray(data["train"],dtype=np.float64)
    y=np.asarray(data["labels"],dtype=np.int64)
    q=np.asarray(data["heldout"],dtype=np.float64)
    assert (x.shape,y.shape,q.shape)==((8,2),(8,),(6,2))
    assert data["C"]==1 and data["solver"]=="lbfgs"

    stage="fit"
    phase("fit_begin")
    f=LogisticRegression(C=1.0,solver="lbfgs",fit_intercept=True,tol=1e-11,max_iter=100).fit(x,y)
    report["fit_run"]=True
    phase("fit_complete")
    stage="predict"
    report.update({"estimator_module":f.__class__.__module__,"coef":f.coef_[0].tolist(),
                   "intercept":float(f.intercept_[0]),"classes":f.classes_.tolist(),
                   "iterations":f.n_iter_.tolist(),"heldout_labels":f.predict(q).tolist(),
                   "probability_class_1":f.predict_proba(q)[:,1].tolist(),"predict_run":True})
    phase("predict_complete")
except Exception as exc:
    trail=[]; t=exc.__traceback__
    while t and len(trail)<12:
        trail.append([t.tb_frame.f_code.co_filename,t.tb_lineno])
        t=t.tb_next
    report.update({"first_blocker":{"stage":stage,"type":type(exc).__name__,
                     "detail":str(exc),"name":getattr(exc,"name",None),"frames":trail}})
    print(json.dumps(report,sort_keys=True,separators=(",",":")),flush=True)
    raise SystemExit(31)
print(json.dumps(report,sort_keys=True,separators=(",",":"),allow_nan=False),flush=True)
