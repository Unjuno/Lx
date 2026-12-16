"""One of two distinct strict LX jobs; prediction has no training input."""
import os
import sys
import json
from hashlib import sha256
from zipfile import ZipFile
if sys.platform!="wasi" or sys.path[:2]!=["/work/project.zip","/work/dependencies.zip"]:
    raise RuntimeError("strict LX guest required")
os.environ["JOBLIB_MULTIPROCESSING"]="0"
import sklearn
import numpy as np
from sklearn.naive_bayes import GaussianNB
from nb_numeric import dump,export,features,read,restore
if sklearn.__version__!="1.6.1":
    raise RuntimeError("wrong sklearn version")
for name in ("sklearn.naive_bayes","nb_numeric"):
    if not sys.modules[name].__file__.startswith("/work/project.zip/"):
        raise RuntimeError("wrong package origin")
with ZipFile("/work/project.zip") as z:
    job=read(z.read("job.json"))
    if job["kind"]=="train" and set(job)=={"kind","rows","labels","probe"}:
        rows,labels=job["rows"],job["labels"]
        if (type(rows)!=list or not rows or type(rows[0])!=list or not 1<=len(rows[0])<=8
                or type(labels)!=list or len(labels)!=len(rows)
                or any(type(x)!=int or not -32768<=x<=32767 for x in labels)
                or not 2<=len(set(labels))<=4):
            raise ValueError("training input")
        fitted=GaussianNB(var_smoothing=0.0).fit(features(rows,len(rows[0])),labels)
        raw=export(fitted)
        model=fitted
        held=features(job["probe"],model.n_features_in_)
    elif job["kind"]=="predict" and set(job)=={"kind","queries","model_sha256"}:
        raw=z.read("model.json")
        if sha256(raw).hexdigest()!=job["model_sha256"]:
            raise ValueError("model pin")
        model=restore(raw,GaussianNB,np)
        held=features(job["queries"],model.n_features_in_)
    else:
        raise ValueError("job envelope")
row={"kind":job["kind"],"model_sha256":sha256(raw).hexdigest(),
     "labels":model.predict(held).tolist(),"probabilities":model.predict_proba(held).tolist()}
if job["kind"]=="train":
    row["model"]=read(raw)
print(json.dumps(row,separators=(",",":"),allow_nan=False))
