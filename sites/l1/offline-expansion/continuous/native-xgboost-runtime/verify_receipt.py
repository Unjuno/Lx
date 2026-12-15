"""Verify terminal and float32 oracle without starting a guest."""
import hashlib
import json
from pathlib import Path
import struct
d = Path(__file__).resolve().parent
r = json.loads((d / "terminal.json").read_bytes())
assert r["guest_started"] and r["stop_observed"] and r["exit_code"] == 0
assert not r["stderr"] and r["termination"] is None
assert 0 < r["fuel_used"] <= 2_000_000
assert hashlib.sha256((d / "attempt.json").read_bytes()).hexdigest() == r["attempt_sha256"]
assert hashlib.sha256(r["stdout"].encode()).hexdigest() == r["stdout_sha256"]
a = json.loads((d / "oracle.json").read_bytes())["scores"]
v = [float(x) for x in r["stdout"].splitlines()]
assert len(a) == len(v) == 5
assert [struct.pack("<f", x) for x in a] == [struct.pack("<f", x) for x in v]
print("PASS: all five matching float32 words")
