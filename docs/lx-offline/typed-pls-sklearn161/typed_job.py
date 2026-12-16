"""Bounded data-only input and real sklearn estimator composition."""
import json,math,re

KEYS={"schema","features","targets","train","y","hold"}
def decode(raw):
    if len(raw)>65536: raise ValueError("input too large")
    def uniq(items):
        d={}
        for k,v in items:
            if k in d: raise ValueError("duplicate key")
            d[k]=v
        return d
    def reject(token): raise ValueError("nonfinite JSON")
    return checked(json.loads(raw,object_pairs_hook=uniq,parse_constant=reject))

def checked(d):
    if not isinstance(d,dict) or set(d)!=KEYS or d["schema"]!="lx-impute-pls/1":
        raise ValueError("schema")
    def names(rows,limit):
        if (not isinstance(rows,list) or not 1<=len(rows)<=limit
            or not all(isinstance(x,str) and re.fullmatch("[a-z][a-z_0-9]{0,23}",x) for x in rows)
            or len(set(rows))!=len(rows)):
            raise ValueError("invalid names")
    names(d["features"],8);names(d["targets"],4)
    def matrix(a,width,lower,upper,allow_null):
        if not isinstance(a,list) or not lower<=len(a)<=upper: raise ValueError("row count")
        for row in a:
            if not isinstance(row,list) or len(row)!=width: raise ValueError("width")
            for x in row:
                if x is None and allow_null: continue
                if type(x) not in (int,float) or abs(x)>1e6 or not math.isfinite(x):
                    raise ValueError("number")
    width=len(d["features"])
    matrix(d["train"],width,4,96,True)
    matrix(d["y"],len(d["targets"]),len(d["train"]),len(d["train"]),False)
    matrix(d["hold"],width,1,64,True)
    if any(all(x is None for x in col) for col in zip(*d["train"],strict=True)):
        raise ValueError("all missing training feature")
    # Refuse a degenerate calibration before invoking NIPALS.
    if all(len(set(c))==1 for c in zip(*d["y"],strict=True)):
        raise ValueError("constant target matrix")
    return d

def fit_predict(imputer,pls,d):
    import numpy as np
    checked(d)
    x,y,h=(np.asarray(d[k],dtype=float) for k in ("train","y","hold"))
    imp=imputer(strategy="median")
    xm=imp.fit_transform(x)
    m=pls(n_components=1,scale=False).fit(xm,y)
    pred=m.predict(imp.transform(h))
    # Reject numerically unsupported zero-cross-covariance/unstable fit rather than
    # exposing a meaningless latent projection.
    if not np.all(np.isfinite(pred)) or not np.any(m.x_weights_):
        raise ValueError("no usable learned latent factor")
    return dict(features=d["features"],targets=d["targets"],medians=imp.statistics_.tolist(),
                completed_train=xm.tolist(),completed_hold=imp.transform(h).tolist(),
                coefficients=m.coef_.tolist(),intercept=m.intercept_.tolist(),
                predictions=pred.tolist())
