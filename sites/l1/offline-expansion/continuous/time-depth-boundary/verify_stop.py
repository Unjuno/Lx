"""Audit only the saved fuel stop and independent native host control."""
from hashlib import sha256
import json
from pathlib import Path
import runpy


here = Path(__file__).resolve().parent


def need(condition, tag):
    if not condition:
        raise ValueError(tag)


def read(name, pin):
    raw = (here/name).read_bytes()
    need(sha256(raw).hexdigest() == pin, name)
    return raw


start = json.loads(read("started.json","de306bf1dc014e8d75556dbc49ffce980e2bb6458738845ba3d96754d4561971"))
stop = json.loads(read("terminal.json","e059da9fcb83875f3280f85683189e45498aeab4e4cb8ae07101ac9d34b30e99"))
need(start.pop("state") == "pending_or_started", "start")
need(all(stop[k] == v for k,v in start.items()), "binding")
need(stop["hosted"] is False and stop["stop_observed"] is True
     and stop["guest_calls"] == 1 and stop["exit_code"] == 124, "stop")
need(stop["fuel_cap"] == stop["fuel_used"] == 650000000
     and stop["termination"] == "fuel_exhausted", "fuel")
need(stop["stdout"] == stop["stderr"] == "" and stop["stdout_bytes"] == 0
     and stop["stdout_sha256"] == sha256(b"").hexdigest(), "no output")
for file,key in (("run.mjs","runner"),("time_depth.py","source"),("verify.py","verifier")):
    read(file, start[key+"_sha256"])
host = json.loads(read("host-only.json","d490dcdc120fd0b6dd9407cd0a01338d9fd4d3c19ba0078e1774f70840fb51fc"))
audit = runpy.run_path(str(here/"verify.py"))["audit"]
checks = audit(host)
need(len(checks) == 8 and all(v.startswith("PASS:") for v in checks.values()), "host")
print(json.dumps({"guest":"FUEL_EXHAUSTED","verified_guest_components":0,
                  "native_host_only":checks}, sort_keys=True))
