"""Zero-training fresh guest: accepts only bytes matching the original fit digest."""
import json, pathlib, sys
sys.path.insert(0,"/work")
import lx_lightgbm as native
from weighted_regression_oracle import HELD
from weighted_artifact_fixture import PIN,verified_model,checked_result
raw=pathlib.Path("/work/weighted-model.txt").read_bytes()
model=native.model_from_string(verified_model(raw))
held=[[x] for x in HELD]
metrics=checked_result(native.predict(model,held),native.predict(model,held,pred_leaf=True),native.feature_importance(model,gain=True))
print(json.dumps(dict(phase="artifact-reload",training_calls=0,model_sha256=PIN,model_size=len(raw),metrics=metrics),
                 sort_keys=True,separators=(",",":")))
