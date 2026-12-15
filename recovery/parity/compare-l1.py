"""Offline comparator for the public, fixed synthetic L1 fixture."""
import hashlib
import json
from pathlib import Path
import re
import sys
import runpy

if len(sys.argv) != 4:
    raise SystemExit("usage: compare-l1.py REBUILT_ROOT LOCAL_SMOKE_JSON LIVE_RECEIPT_JSON")
root, local_json, receipt_json = map(Path, sys.argv[1:])
source = Path(__file__).with_name("l1_numeric.py").read_bytes()
compiled_worker = root / "dist/server/index.js"
with compiled_worker.open(encoding="utf-8") as handle:
    stamp = re.fullmatch(r'const l1BuildRuntimeDigest = "([0-9a-f]{64})";\n', handle.readline())
if not stamp:
    raise SystemExit("missing rebuilt runtime identity")
local = json.loads(local_json.read_text())
live = json.loads(receipt_json.read_text())
manifest, result = live.get("execution_manifest", {}), live.get("result", {})
expected = '{"dot":32,"gradient":[2.0,4.0,6.0],"ols":[2.0,1.0],"root":1.41421356,"solve":[2.0,3.0]}\n'
validator = Path(__file__).resolve().parents[2] / "dispatch/verify_text_result.py"
complete_output = runpy.run_path(str(validator))["complete_output"]
try:
    _, stderr = complete_output(live)
    confirmed = stderr == ""
except ValueError:
    confirmed = False
checks = {
    "same_build": manifest.get("runtime_build") == stamp[1],
    "same_source": manifest.get("source_sha256") == hashlib.sha256(source).hexdigest(),
    "confirmed_success": confirmed,
    "exact_output": local.get("result") == result.get("stdout") == expected,
}
print(json.dumps({"checks": checks, "outputs_sha256": hashlib.sha256(expected.encode()).hexdigest(),
                  "expected_stdout_bytes": len(expected.encode()), "build": stamp[1]}, sort_keys=True))
raise SystemExit(0 if all(checks.values()) else 1)
