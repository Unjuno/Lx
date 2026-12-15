"""Offline certificate readback: original attempt, terminal, and host oracle."""
import hashlib
import json
from pathlib import Path
import struct
import sys

P34_ATTEMPT = "323659f72c4cb129eec0f443f0da3219c7cae62214e7854f1b77f489df85aab8"
P34_TERMINAL = "851a9a114a7d4b3a180fdb6e6bc731607be051a2a5381e389a9784434e10cf40"


def digest(b):
    return hashlib.sha256(b).hexdigest()


def verify(p):
    static = json.loads((p/"static.json").read_bytes())
    host_bytes = (p/"host.json").read_bytes()
    oracle = json.loads(host_bytes)
    attempt_bytes = (p/"attempt.json").read_bytes()
    terminal_bytes = (p/"terminal.json").read_bytes()
    assert digest(attempt_bytes) == P34_ATTEMPT and digest(terminal_bytes) == P34_TERMINAL
    attempt = json.loads(attempt_bytes)
    terminal = json.loads(terminal_bytes)
    assert attempt["module_sha256"] == static["node_preflight"]["module_sha256"]
    assert attempt["raw_sha256"] == static["node_preflight"]["raw_sha256"]
    assert attempt["profile_sha256"] == static["node_preflight"]["profile_sha256"]
    assert attempt["oracle_sha256"] == digest(host_bytes)
    assert terminal["attempt_sha256"] == digest(attempt_bytes)
    assert attempt["fuel"] == 2_000_000 and terminal["fuel_used"] == 3222
    assert terminal["stop_observed"] and terminal["guest_started"] and terminal["exit_code"] == 0
    assert terminal["termination"] is None and terminal["stderr"] == "" and terminal["matched_host_oracle"]
    out=terminal["stdout"].encode("utf-8")
    assert len(out) == terminal["stdout_bytes"] == 393 and digest(out) == terminal["stdout_sha256"]
    pairs=list(zip(json.loads(out)["rows"],oracle["rows"],strict=True))
    assert len(pairs)==9 and all(a["leaf"]==b["leaf"] and len(a["leaf"])==2 and
        struct.pack(">d",a["score"])==struct.pack(">d",b["score"]) for a,b in pairs)
    assert static["P13"]=={"status":"UNCERTAIN","replayed":False}
    return {"status":"PASS","slot":"P34","exact_scores":len(pairs),"exact_leaf_ids":sum(len(a["leaf"]) for a,_ in pairs),
        "fuel_used":terminal["fuel_used"],"elapsed_ms":terminal["elapsed_ms"],"attempt_sha256":digest(attempt_bytes),
        "terminal_sha256":digest(terminal_bytes),"stdout_sha256":digest(out),
        "scope":"C++ WASM in historical LX WASI loader; no Python import and no Site"}


if __name__ == "__main__":
    print(json.dumps(verify(Path(sys.argv[1])),indent=2))
