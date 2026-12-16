"""One fixed stress run: reject missing inputs before genuine serial LambdaRank fit."""
import json,sys
sys.path.insert(0,"/work")
import ranking_table as api
import ranking_stress as s
import lx_lightgbm as native
bad=s.check_missing(lambda data:api.fit(data,native))
X=[[1.0,3.0],[0.0,3.0],[0.0,3.0],[1.0,3.0]]
# Direct native gate, in addition to adapter negatives: NaN isn't supported for ranking.
try:
    native.train([[float("nan"),3.0],*X[1:]], [1,0,3,2], group=[2,2], objective="lambdarank")
except (ValueError, TypeError):
    bad+=1
else:
    raise AssertionError("native ranking admitted NaN")
model,manifest,metrics=api.fit(api.wire(s.table()),native)
s.check(metrics)
assert json.loads(manifest)["columns"]==["x","constant"]
print(json.dumps(dict(invalid_rejected=bad,metrics=metrics,model_sha256=api.sha(model)),sort_keys=True,separators=(",",":")))
