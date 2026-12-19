import json,sys
print('lx-stage:boot',file=sys.stderr,flush=True)
import numpy as np
print('lx-stage:numpy',file=sys.stderr,flush=True)
import pandas as pd
print('lx-stage:pandas',file=sys.stderr,flush=True)
import patsy, scipy, statsmodels
print('lx-stage:deps',file=sys.stderr,flush=True)
from statsmodels.regression.linear_model import OLS as OriginalOLS
print('lx-stage:original-regression-OLS',file=sys.stderr,flush=True)
from statsmodels.tools.tools import add_constant
print('lx-stage:original-add-constant',file=sys.stderr,flush=True)
f=json.loads(sys.argv[1],parse_constant=lambda s: (_ for _ in ()).throw(ValueError(s)))
if f.get("schema")!="lx.old-statsmodels-ols/v1":
    raise ValueError("unexpected fixture or non-upstream OLS")
def vector(raw):
    if type(raw) is not list or not 3<=len(raw)<=24 or any(type(x) is not int or abs(x)>1000 for x in raw):
        raise ValueError("bounded signed integer vector required")
    return np.array(raw,dtype=float)
x=vector(f["x"])
if len(set(x))<2:
    raise ValueError("constant x")
out=[]
if type(f["rows"]) is not list or not 1<=len(f["rows"])<=4:
    raise ValueError("invalid case count")
for r in f["rows"]:
    y=vector(r["y"])
    if len(y)!=len(x) or len(set(y))<2:
        raise ValueError("row length or variance mismatch")
    result=OriginalOLS(y,add_constant(x)).fit()
    out.append({"label":r["label"],"params":result.params.tolist(),
        "r_squared":float(result.rsquared),"rss":float(result.ssr)})
lowess=sys.modules.get("statsmodels.nonparametric._smoothers_lowess")
origin=lowess.__spec__.origin if lowess else None
print(json.dumps({"platform":sys.platform,"python":".".join(map(str,sys.version_info[:3])),
    "libraries":{"statsmodels":statsmodels.__version__,"numpy":np.__version__,
    "scipy":scipy.__version__,"pandas":pd.__version__,"patsy":patsy.__version__},
    "native_lowess":{"loaded":lowess is not None,"builtin":origin=="built-in"},"output":out},allow_nan=False,sort_keys=True))
