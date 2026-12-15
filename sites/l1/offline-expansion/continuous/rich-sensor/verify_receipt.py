import hashlib,json,subprocess,sys
from pathlib import Path
p=Path(__file__).resolve().parent
def h(b):return hashlib.sha256(b).hexdigest()
def read(n):return (p/n).read_bytes()
a=json.loads(read("started.json"));t=json.loads(read("terminal.json"))
assert a.pop("state")=="pending_or_started" and all(t[k]==v for k,v in a.items())
assert t["hosted"] is False and t["guest_calls"]==1 and t["stop_observed"] and t["exit_code"]==0 and t["termination"] is None and not t["stderr"]
assert t["fuel_used"]==158458719 and t["fuel_cap"]==250000000 and t["memory_cap_mib"]==96
for n,k in [("run.mjs","runner"),("fixture.py","source"),("oracle.py","verifier")]:
 assert h(read(n))==t[k+"_sha256"]
r=json.loads(read("projection.json"))
assert r["projected"]==t["zip_sha256"] and len(r["pinventory"])==r["members_added"]==523
b=t["stdout"].encode()
assert len(b)==t["stdout_bytes"]==309 and h(b)==t["stdout_sha256"] and b==read("host.json")
subprocess.run([sys.executable,"-IB",str(p/"oracle.py"),str(p/"terminal.json")],check=True)
