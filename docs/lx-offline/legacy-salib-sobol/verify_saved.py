"""Recheck the recorded SALib donor output without starting a guest."""
from hashlib import sha256
from pathlib import Path
import json
import runpy

d=Path(__file__).resolve().parent
check=runpy.run_path(str(d/"verify_stdout.py"))["verify"]
r=json.loads((d/"public-wasi-evidence.json").read_bytes())
h=json.loads((d/"host-evidence.json").read_bytes())
meta=r["manifest"]
old={"S1":[0.19997813334395206,0.8000224388439989],
     "ST":[0.1999781420127384,0.80000416382445],"evaluations":2048}
for out in (h["output"],json.loads(r["stdout"])):
    if any(out[k]!=v for k,v in old.items()):
        raise ValueError("record disagrees with original fixed Linux case")
raw=r["stdout"].encode()
checks=[
 (r["exit"]==0 and not r["stderr"] and not r["trap"] and not r["truncated"],"unsuccessful terminal"),
 (r["guest_instances"]==1 and r["hosted_jobs"]==0,"execution scope"),
 (len(raw)==r["stdout_bytes"]==185 and sha256(raw).hexdigest()==r["stdout_sha256"]
  =="f98a59bd0f5f2146efc1dc04ef751282720a928f4235d0e433ac21c16965e840","digest mismatch"),
 (meta["project_id"]=="156bd14ab23d4fce9e4f1520f325bfa4f6e3dee7745b8287ae87901ac54ff9a6" and
  meta["directory_dependency_id"]=="fb738ab3e46e2af89ab6f9e6135f95b88748ce6c1a88ccf4fe1ce5d1e7c16201",
  "artifact mismatch"),
 (check(raw)==r["certificate"],"independent variance certificate mismatch"),
]
for verified,reason in checks:
    if not verified: raise ValueError(reason)
print(json.dumps({"certificate":r["certificate"],"old_metrics_match":True,
                  "guests_started":0,"scope":r["scope"]},sort_keys=True))
