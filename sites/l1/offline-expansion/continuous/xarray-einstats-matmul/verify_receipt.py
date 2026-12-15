import hashlib,json,subprocess,sys
from pathlib import Path
p=Path(__file__).resolve().parent
a=json.loads((p/"started.json").read_bytes());t=json.loads((p/"terminal.json").read_bytes())
h=lambda b:hashlib.sha256(b).hexdigest()
assert a.pop("state")=="pending_or_started" and all(t[k]==v for k,v in a.items())
assert t["hosted"] is False and t["guest_calls"]==1 and t["stop_observed"] and t["exit_code"]==0 and not t["stderr"] and t["termination"] is None
assert 0<t["fuel_used"]<=t["fuel_cap"]==650000000 and t["memory_cap_mib"]==96
for n,k in [("run.mjs","runner"),("fixture.py","source"),("oracle.py","verifier")]:
 assert h((p/n).read_bytes())==t[k+"_sha256"]
assert json.loads((p/"original-projection.json").read_bytes())["projected_sha256"]==t["zip_sha256"]
assert json.loads((p/"source-pins.json").read_bytes())["zip_sha256"]==t["project_sha256"]
raw=t["stdout"].encode()
assert len(raw)==t["stdout_bytes"]==277 and h(raw)==t["stdout_sha256"]
subprocess.run([sys.executable,"-IB",str(p/"oracle.py"),str(p/"terminal.json")],check=True)
