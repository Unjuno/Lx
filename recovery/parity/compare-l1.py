"""Offline comparator for the public, fixed synthetic L1 fixture."""
import hashlib
import json
from pathlib import Path
import re
import sys
import runpy


def as_object(value):
    return value if isinstance(value, dict) else {}


def evidence(path):
    try:
        return as_object(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, ValueError, RecursionError):
        return {}  # Invalid/missing evidence always fails its own check.


def text_sha256(value):
    if not isinstance(value, str):
        return None
    try:
        return hashlib.sha256(value.encode("utf-8")).hexdigest()
    except UnicodeEncodeError:
        return None


if len(sys.argv) != 4:
    raise SystemExit("usage: compare-l1.py REBUILT_ROOT LOCAL_SMOKE_JSON LIVE_RECEIPT_JSON")
root, local_json, receipt_json = map(Path, sys.argv[1:])
source = Path(__file__).with_name("l1_numeric.py").read_bytes()
compiled_worker = root / "dist/server/index.js"
try:
    with compiled_worker.open(encoding="utf-8") as handle:
        stamp = re.fullmatch(r'const l1BuildRuntimeDigest = "([0-9a-f]{64})";\n', handle.readline())
except (OSError, UnicodeError):
    stamp = None
if not stamp:
    raise SystemExit("missing rebuilt runtime identity")
local, live = evidence(local_json), evidence(receipt_json)
manifest = as_object(live.get("execution_manifest"))
result = as_object(live.get("result"))
expected = '{"dot":32,"gradient":[2.0,4.0,6.0],"ols":[2.0,1.0],"root":1.41421356,"solve":[2.0,3.0]}\n'
validator = Path(__file__).resolve().parents[2] / "dispatch/verify_text_result.py"
complete_output = runpy.run_path(str(validator))["complete_output"]
try:
    _, stderr = complete_output(live)
    confirmed = stderr == ""
except ValueError:
    confirmed = False
# smoke-v58.mjs asserts the exact archive reads and a normal exit before
# emitting this shape. It does not itself attest the source or worker digest.
checks = {
    "local_smoke": (set(local) == {"serial_objects", "result", "fuel"}
                    and local["serial_objects"] == ["zip-head", "zip-tail", "fonts"]
                    and type(local["fuel"]) is int and local["fuel"] > 0
                    and text_sha256(local["result"]) is not None),
    "live_manifest": (manifest.get("schema") == "l1.execution/v1"
                      and manifest.get("runtime") == "site-wasi-python"
                      and type(manifest.get("source_bytes")) is int
                      and manifest["source_bytes"] == len(source)),
    "same_build": manifest.get("runtime_build") == stamp[1],
    "same_source": manifest.get("source_sha256") == hashlib.sha256(source).hexdigest(),
    "confirmed_success": confirmed,
    "exact_output": local.get("result") == result.get("stdout") == expected,
}
passed = all(checks.values())
print(json.dumps({
    "checks": checks,
    "outputs_sha256": text_sha256(expected) if passed else None,
    "expected_stdout_sha256": text_sha256(expected),
    "local_stdout_sha256": text_sha256(local.get("result")),
    "live_stdout_sha256": text_sha256(result.get("stdout")),
    "expected_stdout_bytes": len(expected.encode()),
    "build": stamp[1],
}, sort_keys=True))
raise SystemExit(0 if passed else 1)
