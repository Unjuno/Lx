"""Strict LX synthetic sensor preprocessing and held-out recovery."""
import json
import os
import sys
from zipfile import ZipFile
if sys.platform!="wasi" or sys.path[:2]!=["/work/project.zip","/work/dependencies.zip"]:
    raise RuntimeError("strict LX guest required")
os.environ["JOBLIB_MULTIPROCESSING"]="0"
import numpy as np
import sklearn
from sklearn.preprocessing import RobustScaler
from sklearn.impute import SimpleImputer
if sklearn.__version__!="1.6.1":
    raise RuntimeError("wrong sklearn")
for n in ("sklearn.preprocessing._data","sklearn.impute._base"):
    if not sys.modules[n].__file__.startswith("/work/project.zip/"):
        raise RuntimeError("wrong source")
with ZipFile("/work/project.zip") as z:
    obj=json.loads(z.read("job.json"))

def compute(SimpleImputer,RobustScaler,obj):
    x=np.array(obj["train"],dtype=np.float64)
    h=np.array(obj["heldout"],dtype=np.float64)
    imputer=SimpleImputer(strategy="median",add_indicator=True,keep_empty_features=True)
    tx=imputer.fit_transform(x)
    th=imputer.transform(h)
    width=x.shape[1]
    variants={}
    for q in obj["ranges"]:
        scaler=RobustScaler(quantile_range=tuple(q))
        scaler.fit(tx[:,:width])
        scaled=scaler.transform(th[:,:width])
        variants[str(q[0])]=dict(center=scaler.center_.tolist(),scale=scaler.scale_.tolist(),
            held=scaled.tolist(),recovered=scaler.inverse_transform(scaled).tolist())
    return dict(medians=imputer.statistics_.tolist(),indicator_columns=imputer.indicator_.features_.tolist(),
                imputed_holdout=th.tolist(),variants=variants)

print(json.dumps(compute(SimpleImputer,RobustScaler,obj),separators=(",",":"),allow_nan=False))
