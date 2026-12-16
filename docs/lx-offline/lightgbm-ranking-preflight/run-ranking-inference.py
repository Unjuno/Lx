"""Fixed offline inference entry. It cannot train and receives no labels."""
import json,sys
from pathlib import Path
sys.path.insert(0,"/work")
import ranking_inference
import lx_lightgbm
p=Path("/work")
out=ranking_inference.predict((p/"unlabeled.json").read_bytes(),(p/"rank-model.txt").read_bytes(),
                              (p/"rank-model.json").read_bytes(),VERIFIED_MANIFEST_SHA,lx_lightgbm)
b=json.dumps(out,allow_nan=False,sort_keys=True,separators=(",",":"))
if len(b)>3950:raise ValueError("response too large for the offline fixture route")
print(b)
