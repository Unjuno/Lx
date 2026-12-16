"""Fresh prediction only: no fit, model writer or executable model input."""
import json, pathlib, sys
sys.path.insert(0,"/work")
import lx_lightgbm as native
import ranking_ensemble_fixture as f
import ranking_table as t
from ranking_ensemble_oracle import parse,score
PINS={"1":"4e844cd19fabf882242a41da68ef791ec999cb1cccbcce591c66464c47a90c26",
      "4":"63056bbd6473e29abf0322c8f44ce9893b81d0340b0235abd01b78b91c73806b"}
table=f.fit_table()
assert t.sha(table)=="8f05c21e8a05ebf696d5a9b000f024defd32b27835cea21ca68e1795d72b8d97"
held=t.work(table)[2]
results={}
for r,pin in PINS.items():
    raw=pathlib.Path("/work/ensemble-"+r+".txt").read_bytes()
    assert t.sha(raw)==pin
    parsed=parse(raw)
    assert len(parsed[1])==int(r)
    model=native.model_from_string(t.strict_rank_text(raw))
    scores=native.predict(model,held[0])
    leaves=native.predict(model,held[0],pred_leaf=True)
    ref,expected_leaf=score(parsed,held[0])
    assert leaves==expected_leaf
    assert all(abs(a-b)<=5e-13 for a,b in zip(scores,ref,strict=True))
    results[r]=dict(tree_count=int(r),model_sha256=pin,metrics=f.assess(held,scores,leaves,int(r)))
print(json.dumps(dict(table_sha256=t.sha(table),training_calls=0,results=results),sort_keys=True,separators=(",",":")))
