import json
from pathlib import Path
import sys
from types import ModuleType
import sklearn.impute
import sklearn.preprocessing
import numpy as np
from robust_extract import pack_sources
from oracle import FIXTURE,audit
src=pack_sources(Path(__file__).with_name("upstream"))
for n in ("sklearn/impute/_base.py","sklearn/preprocessing/_data.py"):
    key=n[:-3].replace("/",".")
    m=ModuleType(key)
    m.__package__=key.rsplit(".",1)[0]
    exec(compile(src[n],key,"exec"),m.__dict__)
    sys.modules[key]=m
SimpleImputer=sys.modules["sklearn.impute._base"].SimpleImputer
RobustScaler=sys.modules["sklearn.preprocessing._data"].RobustScaler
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


print(json.dumps(dict(host_support_sklearn=sklearn.__version__,model_sources="1.6.1",
                       independent=audit(compute(SimpleImputer,RobustScaler,FIXTURE))),sort_keys=True))
