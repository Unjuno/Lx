import hashlib,json
from pathlib import Path
p=Path(__file__).resolve().parent
a=json.loads((p/"started.json").read_bytes());t=json.loads((p/"terminal.json").read_bytes())
assert a.pop("state")=="pending_or_started" and all(t[k]==v for k,v in a.items())
assert t["guest_calls"]==1 and t["stop_observed"] and t["exit_code"]==0 and not t["stderr"] and t["termination"] is None
assert hashlib.sha256(t["stdout"].encode()).hexdigest()==t["stdout_sha256"]
assert t["source_sha256"]==hashlib.sha256((p/"startup.py").read_bytes()).hexdigest()
s,b,c=[json.loads(l) for l in t["stdout"].splitlines()]
assert s=={"start":"shap"} and b["shap"]["module"]=="shap.utils" and c=={"slicer":[21,22]}
print("slicer exact; SHAP prefix missing its own deliberately omitted utils")
