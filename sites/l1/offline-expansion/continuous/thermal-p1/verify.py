"""Read back and verify archived output. No guest invocation or scientific packages."""
import hashlib
import json
from pathlib import Path
import sys
from copy import deepcopy

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from oracle import validate


def digest(b):
    return hashlib.sha256(b).hexdigest()


def read_unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate key")
    return obj


def verify():
    receipt = (ROOT / "thermal-terminal.json").read_bytes()
    if digest(receipt) != "ceb61e54fa777cb1a7321e922ca2f801c0454922835d91d30e51082487894ead":
        raise ValueError("terminal changed")
    record = json.loads(receipt, object_pairs_hook=read_unique)
    pair = (ROOT / "thermal-attempt.json").read_bytes()
    if digest(pair) != "1060784de650f476e070c19d05c01094180fc06026291c76e07b656dd70b2441":
        raise ValueError("attempt changed")
    started = json.loads(pair, object_pairs_hook=read_unique)
    if (started.pop("state") != "invocation_pending_or_started"
            or any(record.get(k) != v for k, v in started.items())):
        raise ValueError("attempt did not match terminal")
    if (digest((ROOT / "run_once.mjs").read_bytes()) !=
            "0e86cbcafd3af2a3679645dbfaf69dc9b5e6118ffb10dfd8498f0f61c058557f"
            or digest((ROOT / "build_slice.py").read_bytes()) !=
            "3cc12f9064aed0fafaa6b070702e2af187e2d13b91d163d430df0b752288e3f2"):
        raise ValueError("runner or builder changed")
    stdout = record["stdout"].encode("utf-8")
    if not (
        record["verified"] is True and record["stop_observed"] is True
        and record["hosted_transfer"] is False and record["guest_calls"] == 1
        and record["exit_code"] == 0 and record["termination"] is None
        and record["stderr"] == "" and record["stderr_bytes"] == 0
        and 0 < record["fuel_used"] <= record["fuel_cap"] <= 650000000
        and 0 < len(stdout) == record["stdout_bytes"] < record["stdout_cap_bytes"] <= 4000
        and digest(stdout) == record["stdout_sha256"]
        and digest((ROOT / "layered.py").read_bytes()) == record["source_sha256"]
        and digest((ROOT / "oracle.py").read_bytes()) == record["oracle_sha256"]
    ):
        raise ValueError("inconsistent run")
    data = json.loads(stdout, object_pairs_hook=read_unique)
    result = validate(data)
    if result != record["oracle_errors"]:
        raise ValueError("wrong errors")
    changed = []
    for i in range(7):
        for j in range(5):
            altered = deepcopy(data)
            altered["temperature_by_x_y_c"][i][j] += .001
            changed.append(altered)
    for key, value in (("triangles", 47), ("dofs", 34), ("dirichlet_w_k", 321.),
                       ("outward_w", [-16., 16.]), ("outward_w", [16., -15.]),
                       ("max_free_residual_w", float("nan")), ("max_free_residual_w", -.1),
                       ("temperature_by_x_y_c", [])):
        changed.append(dict(data, **{key: value}))
    for mutated in changed:
        try:
            validate(mutated)
        except ValueError:
            pass
        else:
            raise ValueError("counterexample accepted")
    print(json.dumps({"rejected_mutations": len(changed), "fresh_guest_calls": 0, **result},
                     sort_keys=True))


if __name__ == "__main__":
    verify()
