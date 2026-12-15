import hashlib,json,sys,subprocess
from pathlib import Path
p=Path(__file__).resolve().parent
h=lambda b:hashlib.sha256(b).hexdigest()
a=json.loads((p/"started.json").read_bytes())
t=json.loads((p/"terminal.json").read_bytes())
assert a.pop("state")=="pending_or_started" and all(t[k]==v for k,v in a.items())
assert t["hosted"] is False and t["stop_observed"] and t["guest_calls"]==1 and t["exit_code"]==0 and not t["stderr"] and t["termination"] is None
assert 0<t["fuel_used"]<=t["fuel_cap"]==250000000 and t["memory_cap_mib"]==96
for n,k in (("fixture.py","source"),("oracle.py","verifier"),("run.mjs","runner")):
    assert h((p/n).read_bytes())==t[k+"_sha256"]
raw=t["stdout"].encode()
assert h(raw)==t["stdout_sha256"] and len(raw)==t["stdout_bytes"]==941
assert raw==(p/"host.json").read_bytes()
assert t["zip_sha256"]=="dd754d7bff2e91c392d05e0a2413c1440dece63858d4a6dbfe24bc9ed0475864"
subprocess.run([sys.executable,"-IB",str(p/"oracle.py"),str(p/"terminal.json")],check=True)
