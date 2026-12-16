"""Bounded offline LX guest fixture; NOT authorized to run by staging."""
import hashlib
import json
import math
import lx_lightgbm
import sys
from pathlib import Path
from oracle_rank import ROWS,PROFILES,HELD,expected,ndcg
from check_model_rank import stump

kind=sys.argv[1]
if kind not in {"fit","reload"}:
    raise ValueError("expected fit/reload")
directory=Path(sys.argv[2])
target=expected()
results={}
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
        with path.open("x",encoding="ascii") as f:
            f.write(saved)
    else:
        pinned=(directory/(key+".sha256")).read_text(encoding="ascii").strip()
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
print(json.dumps(results,sort_keys=True,separators=(",",":")))
