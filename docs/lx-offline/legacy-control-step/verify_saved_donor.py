"""Recheck saved donor output without running WASI or contacting LX."""
import hashlib
import json
from pathlib import Path
import runpy

root = Path(__file__).resolve().parent
oracle = runpy.run_path(str(root / "verify_stdout.py"))
r = json.loads((root / "public-wasi-evidence.json").read_text(encoding="utf-8"))
raw = r["stdout"].encode("utf-8")
meta = r["manifest"]
expected = [
    (r["exit"] == 0 and r["trap"] is None and not r["stderr"] and not r["truncated"], "bad terminal"),
    (len(raw) == r["stdout_bytes"] == 3013, "output byte length"),
    (hashlib.sha256(raw).hexdigest() == r["stdout_sha256"]
     == "2b544a047c33e4b0d225092cc3294fd20e14c017fd4cadb791f40156644e5c95", "output digest"),
    (meta["project_id"] == "23c0a976f752150e4f4180d7e48ca642a0189e72fc439dee65001d3cb1c0101b"
     and meta["directory_dependency_id"] == "a0190f2642c55f5e4fb05836fe62d214c545a3f15a2ad1ffcb05fd1f6025e0ce",
     "candidate identity"),
    (r["guest_instances"] == 1 and r["hosted_jobs"] == 0, "wrong execution scope"),
    (r["fuel"] == 19170460914 and r["fuel_cap"] == 24000000000, "wrong execution limits"),
    (r["observed_versions"] == {"control": "0.10.2", "numpy": "2.5.4", "scipy": "1.18.1"},
     "wrong library versions"),
]
for valid, reason in expected:
    if not valid:
        raise ValueError(reason)
result = oracle["check_result"](oracle["strict_stdout"](raw))
if result != r["certificate"]:
    raise ValueError("stored certificate differs")
print(json.dumps({"scope": r["scope"], "certificate": result, "guests_started": 0}, sort_keys=True))
