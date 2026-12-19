"""Check saved Poisson results only; do not start a guest."""
from pathlib import Path
from hashlib import sha256
import json
import runpy
d=Path(__file__).resolve().parent
s=json.loads((d/"wasi-start.json").read_bytes())
r=json.loads((d/"wasi-terminal.json").read_bytes())
q=r["output"]
m=q["execution_manifest"]
raw=q["result"]["stdout"].encode()
c=runpy.run_path(str(d/"verify_stdout.py"))["verify"](raw)
checks=[
 (all(r[k]==v for k,v in s.items()),"mismatched start"),
 (m["project"]["project_id"]==s["project"]["project_id"]
  =="dec385423acb219ec4d6b55608ced4a29c39a6fe3d3ab0c509ad8148e0fb23ae","mismatched project"),
 (m["directory_dependency_id"]==s["project"]["directory_dependency_id"]
  =="32f2cb282e8bee724e52d3bb3eac206c9115cb4c4b2e14dbf89ec8febc7ad3a5","mismatched dependency"),
 (sha256(raw).hexdigest()==r["std_output_sha256"]
  =="44160a5363f9c13e716a9f821a220abb5061dc98218472eee227519fc9991e89","mismatched output"),
 (c==r["certificate"],"mismatched certificate"),
 ([r[k] for k in ("callbacks","claims","terminalWrites","archives","invocations")]==[1]*5,
  "replay or missing records"),
 (q["state"]=="succeeded" and q["stop_observed"] is True and q["result"]["exit_code"]==0
  and q["result"]["fuel_used"]==456594009 and q["result"]["stderr"]=="",
  "unsuccessful terminal"),
 (r["same_after_mock_24h"] and r["receipt"]["job_id"]==q["job_id"]
  and r["receipt"]["attempt_id"]==q["attempt_id"]
  and r["receipt"]["request_fingerprint"]==m["request_fingerprint"]
  and r["receipt"]["dispatch"]=="not_requested","mismatched archived result"),
]
for passed, reason in checks:
    if not passed:raise ValueError(reason)
print(json.dumps({"certificate":c,"guests_started":0,"scope":r["scope"]},sort_keys=True))
