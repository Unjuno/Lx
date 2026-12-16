"""Bounded user-data-only table schema for a fixed LX LightGBM project."""
from hashlib import sha256
import json
import math
import re

SCHEMA = "lx.lightgbm.table/v1"
MAX_DATA = 32768
MAX_MODEL = 65535
MAX_OUTPUT = 3980
HEX = re.compile(r"[0-9a-f]{64}", re.ASCII)
LXID = re.compile(r"[0-9a-f]{32}", re.ASCII)
NAME = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,31}", re.ASCII)


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def pairs(items):
    out = {}
    for k, v in items:
        need(k not in out, "duplicate JSON field")
        out[k] = v
    return out


def non_json(value):
    raise ValueError("non-JSON numeric constant")


def load(data):
    return json.loads(data, object_pairs_hook=pairs, parse_constant=non_json)


def hash_of(data):
    return sha256(data).hexdigest()


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def is_name(value):
    return type(value) is str and NAME.fullmatch(value) is not None


def is_sha(value):
    return type(value) is str and HEX.fullmatch(value) is not None


def num(value, allow_missing=False):
    if value is None and allow_missing:
        return None
    need(type(value) in (int, float) and -1e9 <= value <= 1e9, "expected bounded finite numeric cell")
    return float(value)


def parse_table(obj, columns, min_rows, max_rows, objective, labels=False):
    need(type(obj) is dict and obj.keys() == {"columns", "rows"}, "invalid table object")
    need(type(obj["columns"]) is list and obj["columns"] == columns, "column names/order differ from declared schema")
    rows = obj["rows"]
    need(type(rows) is list and min_rows <= len(rows) <= max_rows, "invalid table row count")
    x, y = [], []
    width = len(columns)
    binary = objective == "binary"
    for row in rows:
        need(type(row) is list and len(row) == width, "invalid table row width")
        x.append([num(v,binary) for v in (row[:-1] if labels else row)])
        if labels:
            label = num(row[-1])
            need(not binary or label in (0.0,1.0), "binary labels must be 0 or 1")
            y.append(label)
    if labels and binary:
        need(set(y) == {0.0,1.0}, "binary training needs both classes")
    return x,y


def read_request(data):
    need(type(data) is bytes and 0 < len(data) <= MAX_DATA, "invalid workload byte size")
    obj = load(data)
    need(type(obj) is dict and obj.keys() == {"schema","action","jobs"}, "invalid workload fields")
    need(obj["schema"] == SCHEMA and obj["action"] in ("fit","predict"), "unsupported project operation")
    fitting = obj["action"] == "fit"
    jobs = obj["jobs"]
    need(type(jobs) is list and 1 <= len(jobs) <= 2, "expected one or two jobs")
    ids,out = set(),[]
    common = {"id","objective","features","predict"}
    for job in jobs:
        need(type(job) is dict and job.keys() == common | ({"train","target","options"} if fitting else {"source"}),
             "unknown or missing job fields")
        uid,features,objective = job["id"],job["features"],job["objective"]
        need(is_name(uid) and uid not in ids, "invalid or duplicate job ID")
        ids.add(uid)
        need(objective in ("regression","binary"), "unsupported objective")
        need(type(features) is list and 1 <= len(features) <= 32 and all(is_name(k) for k in features)
             and len(set(features)) == len(features), "invalid feature schema")
        rows,_ = parse_table(job["predict"],features,1,128,objective)
        item = dict(id=uid,objective=objective,features=features,predict=rows)
        if fitting:
            target,params=job["target"],job["options"]
            need(is_name(target) and target not in features, "invalid target column")
            need(type(params) is dict and params.keys() == {"rounds","depth","rate"},"unknown training parameters")
            rounds,depth,rate=params["rounds"],params["depth"],params["rate"]
            need(type(rounds) is int and 1 <= rounds <= 8 and type(depth) is int and 1 <= depth <= 3
                 and type(rate) in (int,float) and .05 <= rate <= 1,"invalid training bounds")
            x,y=parse_table(job["train"],features+[target],4,1024,objective,True)
            item.update(train=x,labels=y,options=dict(num_boost_round=rounds,max_depth=depth,learning_rate=float(rate)))
        else:
            src=job["source"]
            need(type(src) is dict and src.keys() == {"fit_job_id","fit_project_id","fit_request_fingerprint","model_sha256"}
                 and type(src["fit_job_id"]) is str and LXID.fullmatch(src["fit_job_id"])
                 and all(is_sha(src[k]) for k in ("fit_project_id","fit_request_fingerprint","model_sha256")),
                 "invalid saved-model provenance")
            item["source"]=src
        out.append(item)
    return obj["action"],out


def check_model(raw, objective, nfeatures, digest=None):
    need(type(raw) is bytes and 0 < len(raw) <= MAX_MODEL, "invalid model size")
    if digest is not None:
        need(is_sha(digest) and hash_of(raw) == digest, "model digest mismatch")
    text = raw.decode("ascii")
    top = text.split("\n",7)
    objline = "regression" if objective == "regression" else "binary sigmoid:1"
    need(top[:7] == ["tree","version=v4","num_class=1","num_tree_per_iteration=1","label_index=0",
                     "max_feature_idx="+str(nfeatures-1),"objective="+objline],
         "saved model objective/width differs from declared schema")
    return text
