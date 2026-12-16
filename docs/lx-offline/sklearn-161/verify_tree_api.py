"""Verify one original TreeExplainer/RandomForest regression output.

Predictions, expected value and SHAP contributions are binary64 little
endian in one base64 field. The second field encodes the split witness.
The checked fixture compares all 24 predictions and 48 attributions.
"""
import base64
from hashlib import sha256
import json
import math
from pathlib import Path
from struct import unpack
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pack_forest import validate
from pack_job import distinct
from verify_forest import LEGACY, verify
from verify_forest_explain import compare


def decode_and_verify(raw, data, *, version="1.6.1"):
    if not 0 < len(raw) < 4000:
        raise ValueError("wrong stdout size")
    job = validate(data)
    item = json.loads(raw, object_pairs_hook=distinct)
    if (not isinstance(item, dict) or set(item) != {"model", "sklearn", "witness", "values"} or
            item["model"] != "tree_api" or item["sklearn"] != version):
        raise ValueError("wrong model identity")
    width = len(job["train"][0])
    q = len(job["queries"])
    rows = min(q, 16, 48 // width)
    count = q + 1 + rows * width
    binary = base64.b64decode(item["values"], validate=True)
    if len(binary) != 8 * count:
        raise ValueError("wrong shape")
    values = list(unpack("<%dd" % count, binary))
    if not all(map(math.isfinite, values)):
        raise ValueError("nonfinite data")
    fit = dict(model="forest", sklearn=item["sklearn"], witness=item["witness"],
               predictions=values[:q])
    legacy = sha256(data).hexdigest() == LEGACY
    fit_summary = verify(job, fit, legacy)
    phi = [values[j:j+width] for j in range(q+1, count, width)]
    audit = dict(model="tree_shap", baseline=values[q], contributions=phi,
                 kernel="shap._cext.dense_tree_shap")
    summary = compare({**job, "queries": job["queries"][:rows]}, fit, audit, legacy)
    # The shared checker labels the previous native-only path. The caller
    # records the actual code path separately via its pinned project/runner.
    summary["reference_uses_python_tree_explainer"] = summary.pop("python_tree_explainer")
    return (dict(forest=fit_summary, attribution=summary),
            dict(predictions=fit["predictions"], baseline=values[q], contributions=phi))


if __name__ == "__main__":
    data, terminal = (Path(x).read_bytes() for x in sys.argv[1:])
    record = json.loads(terminal, object_pairs_hook=distinct)
    response = record["result"]
    raw = response["stdout"].encode()
    if (record["scope"] != "lx_project_sklearn_161_tree_api"
            or record["status"] != "COMPLETED" or record["hosted"] is not False
            or record["guest_count"] != 1 or record["fuel_cap"] != 650000000
            or record["input_sha256"] != sha256(data).hexdigest()
            or record["stdout_sha256"] != sha256(raw).hexdigest()
            or record["stdout_bytes"] != len(raw) or response["exit_code"] != 0
            or response["termination"] is not None or response["stderr"]
            or not 0 < response["fuel_used"] <= record["fuel_cap"]):
        raise SystemExit("wrong or incomplete receipt")
    summary, outputs = decode_and_verify(raw, data)
    if summary != record["verification"]:
        raise SystemExit("different verification")
    print(json.dumps(dict(summary=summary, values=outputs), allow_nan=False))
