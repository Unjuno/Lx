import hashlib,json,subprocess,sys
from pathlib import Path
p=Path(__file__).resolve().parent
h=lambda b:hashlib.sha256(b).hexdigest()
def b(n):return (p/n).read_bytes()
a=json.loads(b("started.json"));t=json.loads(b("terminal.json"))
assert a.pop("state")=="pending_or_started" and all(t[k]==v for k,v in a.items())
assert t["hosted"] is False and t["guest_calls"]==1 and t["stop_observed"] and t["exit_code"]==0 and not t["stderr"] and t["termination"] is None
assert t["fuel_used"]==134332111 and t["fuel_cap"]==150000000 and t["memory_cap_mib"]==96
assert t["zip_sha256"]=="dd754d7bff2e91c392d05e0a2413c1440dece63858d4a6dbfe24bc9ed0475864"
for name,k in [("fixture.py","source"),("run.mjs","runner"),("oracle.py","verifier")]:
    assert h(b(name))==t[k+"_sha256"]
raw=t["stdout"].encode()
assert len(raw)==t["stdout_bytes"]==696 and h(raw)==t["stdout_sha256"] and b("host.json")==raw
subprocess.run([sys.executable,"-IB",str(p/"oracle.py"),str(p/"terminal.json")],check=True)
