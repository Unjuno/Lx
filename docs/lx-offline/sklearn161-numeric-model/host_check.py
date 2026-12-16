from copy import deepcopy
from hashlib import sha256
import json
import math
import numpy as np
import sklearn
from sklearn.naive_bayes import GaussianNB
from nb_numeric import dump,export,features,read,restore
from oracle import DATA,audit

model=GaussianNB(var_smoothing=0.0).fit(DATA["rows"],DATA["labels"])
raw=export(model)
query=features(DATA["heldout"],model.n_features_in_)

class PredictOnly(GaussianNB):
    def fit(self,*a,**kw):
        raise AssertionError("prediction must not call fit")

rebuilt=restore(raw,PredictOnly,np)
def result(kind,estimator):
    obj=dict(kind=kind,model_sha256=sha256(raw).hexdigest(),
         probabilities=estimator.predict_proba(query).tolist(),labels=estimator.predict(query).tolist())
    if kind=="train":
        obj["model"]=read(raw)
    return obj
train,predict=result("train",model),result("predict",rebuilt)
assert train["labels"]==predict["labels"] and train["probabilities"]==predict["probabilities"]
assert audit(train,"train") and audit(predict,"predict",read(raw))

bad=[b"{}",b"\x80\x04pickle",b"[]"*3000,b'{"x":[NaN]}',
     raw+b"\n",raw.replace(b'"classes"',b'"schema":1,"classes"'),raw[:-1],b"["*1500+b"]"*1500]
for k,v in [("schema","v2"),("classes",[2,2,9]),("classes",[True,2,9]),("classes",[9,2,-3]),
            ("prior",[0.3,0.4,0.4]),("prior",[0,0.7,0.3]),("theta",[[0]]),
            ("var",[[-1,1],[1,1],[1,1]]),("n_features",True),("n_features",300),
            ("code","import os"),("theta",[[1e200,2],[3,4],[5,6]])]:
    obj=deepcopy(read(raw))
    obj[k]=v
    bad.append(json.dumps(obj,separators=(",",":"),sort_keys=True).encode())
for case in bad:
    try: restore(case,PredictOnly,np)
    except ValueError: pass
    else: raise AssertionError(case)
query_bad=[[],[[]],[[True,1]],[[float("nan"),3]],[[1e5,3]],[[3,4]]*33]
for case in query_bad:
    try: features(case,2)
    except ValueError: pass
    else: raise AssertionError(case)
print(json.dumps(dict(host_sklearn=sklearn.__version__,model_bytes=len(raw),malformed_model_refusals=len(bad),
                      malformed_query_refusals=len(query_bad),bit_exact_host_posteriors=True,
                      posteriors=audit(train,"train")),sort_keys=True))
