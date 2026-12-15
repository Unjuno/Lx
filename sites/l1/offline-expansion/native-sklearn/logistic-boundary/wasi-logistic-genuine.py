"""New synthetic genuine scikit-learn LogisticRegression diagnostic, no fallback."""
import json
import sys

assert sys.platform == "wasi"
import numpy as np
import sklearn
assert sklearn.__version__ == "1.9.1"
assert sklearn.__file__.replace("\\", "/").endswith("/sklearn/__init__.pyc")

def issue(exc):
    frames=[]
    t=exc.__traceback__
    while t and len(frames)<8:
        frames.append([t.tb_frame.f_code.co_filename,t.tb_lineno])
        t=t.tb_next
    return {"type":type(exc).__name__,"name":getattr(exc,"name",None),
            "message":str(exc),"frames":frames}

report={"sklearn":sklearn.__version__,"python":sys.version.split()[0],"platform":sys.platform,
        "public_export":False,"private_diagnostic_import":False,"fit_run":False}
model_class=None
try:
    from sklearn.linear_model import LogisticRegression
except ImportError as exc:
    report["public_export_error"]=issue(exc)
    try:
        from sklearn.linear_model._logistic import LogisticRegression
    except ImportError as e:
        report["private_diagnostic_import_error"]=issue(e)
    else:
        report["private_diagnostic_import"]=True
        model_class=LogisticRegression
else:
    report["public_export"]=True
    model_class=LogisticRegression

if model_class is None:
    print(json.dumps(report,sort_keys=True,separators=(",",":")))
    raise SystemExit(31)

assert model_class.__module__=="sklearn.linear_model._logistic"
with open("/work/dataset.bin","rb") as inp:
    data=json.load(inp)
x=np.asarray(data["train"],dtype=np.float64)
y=np.asarray(data["labels"],dtype=np.int64)
heldout=np.asarray(data["heldout"],dtype=np.float64)
assert (x.shape,y.shape,heldout.shape)==((8,2),(8,),(6,2)) and data["C"]==1 and data["solver"]=="lbfgs"
report["fit_attempted"]=True
try:
    model=model_class(C=1.0,solver="lbfgs",fit_intercept=True,tol=1e-11,max_iter=100).fit(x,y)
except (ImportError,AttributeError) as exc:
    report["fit_error"]=issue(exc)
    print(json.dumps(report,sort_keys=True,separators=(",",":")))
    raise SystemExit(32)
report["fit_run"]=True
report["estimator_module"]=model_class.__module__
report["coef"]=model.coef_[0].tolist()
report["intercept"]=float(model.intercept_[0])
report["classes"]=model.classes_.tolist()
report["probability_class_1"]=model.predict_proba(heldout)[:,1].tolist()
report["heldout_labels"]=model.predict(heldout).tolist()
report["iterations"]=model.n_iter_.tolist()
print(json.dumps(report,sort_keys=True,separators=(",",":"),allow_nan=False))
if not report["public_export"]:
    raise SystemExit(33)
