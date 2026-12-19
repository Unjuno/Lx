import sys
if any(key=='statsmodels' or key.startswith('statsmodels.') for key in sys.modules):
    raise ValueError('Statsmodels already loaded in base artifact')
sys.dont_write_bytecode=True
sys.path.insert(0,'/lx-deps')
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
from zipfile import ZipFile
from hashlib import sha256
with ZipFile('/work/project.zip') as bundle:
    raw=bundle.read('fixture.json')
if len(raw)>4096 or sha256(raw).hexdigest()!='85b074f66cd03bac6f23b66f386cf9f624dcf00db04ec70b9c3de0b5bc981d9f':
    raise ValueError('wrong fixed fixture')
f=json.loads(raw,parse_constant=lambda s: (_ for _ in ()).throw(ValueError(s)))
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
loaded={}
for n,m in sys.modules.items():
    if n=='statsmodels' or n.startswith('statsmodels.'):
        loc=m.__spec__.origin
        if not loc or not loc.startswith('/lx-deps/statsmodels/') or not loc.endswith('.py'):
            raise ValueError('cross-version Statsmodels import: '+n)
        loaded[n]=loc
if statsmodels.__version__!='0.14.5' or OriginalOLS.__module__!='statsmodels.regression.linear_model':
    raise ValueError('expected exact 0.14.5 OLS source')
lowess=sys.modules.get("statsmodels.nonparametric._smoothers_lowess")
origin=lowess.__spec__.origin if lowess else None
print(json.dumps({"platform":sys.platform,"python":".".join(map(str,sys.version_info[:3])),
    "libraries":{"statsmodels":statsmodels.__version__,"numpy":np.__version__,
    "scipy":scipy.__version__,"pandas":pd.__version__,"patsy":patsy.__version__},
    "exact_statsmodels_sources":len(loaded),"native_lowess":{"loaded":lowess is not None,"builtin":origin=="built-in"},"output":out},allow_nan=False,sort_keys=True))
