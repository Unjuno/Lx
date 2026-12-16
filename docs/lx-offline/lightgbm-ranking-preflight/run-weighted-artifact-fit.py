"""Artifact-producing fit distinct from historical digest-only execution."""
import base64, json, sys, zlib
sys.path.insert(0,"/work")
import lx_lightgbm as native
from weighted_regression_oracle import X,Y,WEIGHTED,HELD
from weighted_artifact_fixture import PIN,verified_model,checked_result
model=native.train([[x] for x in X],list(Y),sample_weight=list(WEIGHTED))
raw=native.model_to_string(model).encode("ascii")
verified_model(raw)
held=[[x] for x in HELD]
metrics=checked_result(native.predict(model,held),native.predict(model,held,pred_leaf=True),native.feature_importance(model,gain=True))
output=json.dumps(dict(phase="artifact-fit",training_calls=1,model_sha256=PIN,model_size=len(raw),metrics=metrics,
                       private_model_deflate_b64=base64.b64encode(zlib.compress(raw,9)).decode("ascii")),
                  sort_keys=True,separators=(",",":"))
assert len(output.encode("ascii"))<3950
print(output)
