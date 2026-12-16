"""Genuine native fit, diagnostics, and in-guest reload on an interpretable tree."""
import hashlib,json,math,sys
sys.path.insert(0,"/work")
import lx_lightgbm as native
from depth2_oracle import TRAIN,HELD,derive
expected=derive()
model=native.train([list(x) for x,_ in TRAIN],[y for _,y in TRAIN],max_depth=2,num_boost_round=1,learning_rate=1.0,objective="regression")
rows=[list(x) for x in HELD]
def read(handle):
    result=dict(scores=native.predict(handle,rows),leaves=native.predict(handle,rows,pred_leaf=True),
                gain=native.feature_importance(handle,gain=True),split=native.feature_importance(handle,gain=False))
    assert all(math.isclose(a,b,rel_tol=1e-7,abs_tol=1e-8) for key in expected for a,b in zip(result[key],expected[key],strict=True))
    assert len({tuple(x) for x in result["leaves"]})==4
    return result
fit=read(model)
saved=native.model_to_string(model)
assert read(native.model_from_string(saved))==fit
print(json.dumps(dict(model_sha256=hashlib.sha256(saved.encode("ascii")).hexdigest(),fit=fit,reload_match=True),sort_keys=True,separators=(",",":")))
