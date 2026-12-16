"""Generate a bounded follow-up project from one completed LX forest receipt."""
from hashlib import sha256
import json
from pathlib import Path

from pack_forest import HERE, DEPS, BUNDLE, encode, lx, validate
from verify_forest import LEGACY, verify

NATIVE = "4623d42bf6493d896d048316d584a1776e2c3f33e654da646f32acc13ea5442c"
ORACLE = "52c28c949315f67618455520dfc3a2155eea5b937c90f903027a050160225c85"
EXPLAIN = "307717b39ed75355cde3f70a1b2ffcc9dc6a320e0265b28efec0158ce453ac97"


def accepted(job_bytes, receipt, wasm):
    job = validate(job_bytes)
    if len(receipt) > 16384:
        raise ValueError("unexpected forest record size")
    row = json.loads(receipt)
    response = row["result"]
    raw = response["stdout"].encode()
    if (row["scope"] != "lx_project_sklearn_161_forest" or row["hosted"] is not False
            or row["status"] != "COMPLETED" or row["guest_count"] != 1
            or row["wasm_sha256"] != wasm or row["input_sha256"] != sha256(job_bytes).hexdigest()
            or response["exit_code"] != 0 or response["termination"] is not None
            or response["stderr"] or not 0 < response["fuel_used"] <= 650000000
            or len(raw) >= 4000 or row["stdout_sha256"] != sha256(raw).hexdigest()):
        raise ValueError("requires a completed, matching forest job")
    result = json.loads(raw)
    if result["sklearn"] != "1.6.1":
        raise ValueError("unexpected estimator version")
    verify(job, result, sha256(job_bytes).hexdigest() == LEGACY)
    return job, result


def package(classical, dependencies, data, root, receipt, wasm):
    lx.load(classical, BUNDLE)
    lx.load(dependencies, DEPS)
    job, fitted = accepted(data, receipt, wasm)
    pins = json.loads(lx.load(HERE / "forest-native-pins.json", NATIVE))
    members = {
        "shap/__init__.py": b'"""Only the SHAP 0.47.2 native CPU extension is provided here."""\n',
        "shap/LICENSE.txt": lx.load(root / "shap/LICENSE", pins["shap/LICENSE"]["sha256"]),
        "verify_forest.py": lx.load(HERE / "verify_forest.py", ORACLE),
        "lx_model.py": lx.load(HERE / "forest_explain.py", EXPLAIN),
        "job.json": encode(job),
        "forest.json": encode(fitted),
    }
    return lx.encode(members)
