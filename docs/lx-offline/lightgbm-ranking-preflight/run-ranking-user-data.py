"""Guest entry: accepts data only, never evals row values. No executor invoked at staging."""
import base64,json,sys,zlib
from pathlib import Path
sys.path.insert(0,"/work")
import ranking_table as t
import lx_lightgbm
base=Path("/work")
data=(base/"ranking-table.json").read_bytes()
if PHASE=="fit":
    model,manifest,metrics=t.fit(data,lx_lightgbm)
    response=dict(model=base64.b64encode(zlib.compress(model,9)).decode("ascii"),
                  manifest=json.loads(manifest),metrics=metrics)
elif PHASE=="reload":
    model=(base/"rank-model.txt").read_bytes()
    manifest=(base/"rank-model.json").read_bytes()
    response=dict(model_sha256=t.sha(model),metrics=t.reload(data,model,manifest,lx_lightgbm))
else:
    raise ValueError("invalid fixed phase")
payload=json.dumps(response,allow_nan=False,separators=(",",":"),sort_keys=True)
if len(payload.encode("ascii"))>3950:
    raise ValueError("result cannot fit the bounded offline stdout route")
print(payload)
