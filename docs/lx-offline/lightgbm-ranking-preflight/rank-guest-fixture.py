"""Bounded offline LX guest fixture; NOT authorized to run by staging."""
import base64
import hashlib
import zlib
import json
import math
import lx_lightgbm
import sys
from pathlib import Path
sys.path.insert(0,'/work')
from oracle_rank import ROWS,PROFILES,HELD,expected,ndcg
from check_model_rank import stump

kind=PHASE
if kind not in {"fit","reload"}:
    raise ValueError("expected fit/reload")
directory=Path('/work')
target=expected()
results={}
models={}
if kind=="fit":
    table=[[float(x)] for x,_ in ROWS]
    labels=[float(y) for _,y in ROWS]
    for objective, groups, target_labels in (
        ("lambdarank", None, labels),
        ("lambdarank", [2.0]*12, labels),
        ("lambdarank", [True]*24, labels),
        ("lambdarank", [2]*11, labels),
        ("lambdarank", [2]*13, labels),
        ("lambdarank", [2]*12, [4.0]+labels[1:]),
        ("lambdarank", [2]*12, [0.5]+labels[1:]),
        ("regression", [2]*12, labels),
    ):
        try:
            lx_lightgbm.train(table,target_labels,objective=objective,group=groups)
        except (ValueError, TypeError):
            pass
        else:
            raise AssertionError((objective,groups))
for key,sizes in PROFILES.items():
    table=[[float(x)] for x,_ in ROWS]
    labels=[float(y) for _,y in ROWS]
    path=directory/(key+".txt")
    if kind=="fit":
        model=lx_lightgbm.train(table,labels,group=sizes,objective="lambdarank",
                                 max_depth=1,num_boost_round=1,learning_rate=1)
        saved=lx_lightgbm.model_to_string(model)
        models[key]=base64.b64encode(zlib.compress(saved.encode("ascii"),9)).decode("ascii")
    else:
        pinned=MODEL_PINS[key]
        raw=path.read_bytes()
        assert hashlib.sha256(raw).hexdigest()==pinned
        saved=raw.decode("ascii")
        model=lx_lightgbm.model_from_string(saved)
    sample=[[0.0],[1.0]]
    scores=lx_lightgbm.predict(model,sample)
    leaves=lx_lightgbm.predict(model,sample,pred_leaf=True)
    assert leaves==[[0],[1]],leaves
    for feature,score in enumerate(scores):
        assert math.isclose(score,target[key]["scores"][feature],abs_tol=5e-4),scores
        assert score==stump(saved,feature)
    by_x={0:scores[0],1:scores[1]}
    metrics=[ndcg(list(q),by_x) for q in HELD]
    assert metrics==target[key]["ndcg_heldout"]
    results[key]={"scores":scores,"leaves":leaves,"ndcg_heldout":metrics,
                  "sha256":hashlib.sha256(saved.encode("ascii")).hexdigest()}
assert results["pairs"]["sha256"]!=results["merged"]["sha256"]
record=json.dumps(dict(results=results,models=models),sort_keys=True,separators=(",",":"))
assert len(record.encode("ascii"))<3950
print(record)
