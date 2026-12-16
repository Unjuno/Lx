"""Restricted GaussianNB 1.6.1 fitted-state interchange for offline LX."""
import json
import math

SCHEMA = "lx.sklearn161.gaussian-nb.numeric.v1"
MAX_BYTES = 4096
MAX_FEATURES = 8
MAX_CLASSES = 4

def pairs(items):
    obj = {}
    for k,v in items:
        if k in obj:
            raise ValueError("duplicate key")
        obj[k]=v
    return obj

def constant(_):
    raise ValueError("nonfinite constant")

def read(raw):
    if type(raw)!=bytes or not 1<=len(raw)<=MAX_BYTES:
        raise ValueError("size")
    try:
        return json.loads(raw.decode("ascii"),object_pairs_hook=pairs,parse_constant=constant)
    except RecursionError as exc:
        raise ValueError("JSON nesting") from exc

def number(x,lower,upper):
    return type(x) in (int,float) and lower<=x<=upper and math.isfinite(x)

def validate(obj):
    if type(obj)!=dict or set(obj)!={"schema","classes","n_features","prior","theta","var"}:
        raise ValueError("fields")
    if obj["schema"]!=SCHEMA:
        raise ValueError("schema")
    n,classes=obj["n_features"],obj["classes"]
    if type(n)!=int or not 1<=n<=MAX_FEATURES:
        raise ValueError("features")
    if (type(classes)!=list or not 2<=len(classes)<=MAX_CLASSES
            or any(type(x)!=int or not -32768<=x<=32767 for x in classes)
            or any(a>=b for a,b in zip(classes,classes[1:]))):
        raise ValueError("classes")
    prior=obj["prior"]
    if (type(prior)!=list or len(prior)!=len(classes)
            or not all(number(x,1e-12,1.0) for x in prior)
            or abs(math.fsum(prior)-1.0)>2e-15):
        raise ValueError("prior")
    for name,low,high in (("theta",-1e4,1e4),("var",1e-12,1e9)):
        matrix=obj[name]
        if (type(matrix)!=list or len(matrix)!=len(classes)
                or any(type(row)!=list or len(row)!=n
                       or not all(number(x,low,high) for x in row)
                       for row in matrix)):
            raise ValueError(name)
    return obj

def dump(obj):
    return json.dumps(validate(obj),sort_keys=True,separators=(",",":"),allow_nan=False).encode("ascii")

def export(model):
    return dump({"schema":SCHEMA,"classes":model.classes_.tolist(),
                 "n_features":model.n_features_in_,"prior":model.class_prior_.tolist(),
                 "theta":model.theta_.tolist(),"var":model.var_.tolist()})

def restore(raw,estimator,np):
    obj=validate(read(raw))
    if raw!=dump(obj):
        raise ValueError("noncanonical encoding")
    model=estimator()
    model.classes_=np.array(obj["classes"],dtype=np.int64)
    model.class_prior_=np.array(obj["prior"],dtype=np.float64)
    model.theta_=np.array(obj["theta"],dtype=np.float64)
    model.var_=np.array(obj["var"],dtype=np.float64)
    model.n_features_in_=obj["n_features"]
    return model

def features(rows,n):
    if (type(rows)!=list or not 1<=len(rows)<=32
            or any(type(r)!=list or len(r)!=n or not all(number(x,-1e4,1e4) for x in r) for r in rows)):
        raise ValueError("query rows")
    return rows
