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
    receipt = (ROOT / "damped-terminal.json").read_bytes()
    if digest(receipt) != "3626e81a987b447dfce55e2a1c9dd784619341f155f7aa7161493287b04d5137":
        raise ValueError("terminal changed")
    record = json.loads(receipt, object_pairs_hook=read_unique)
    pair = (ROOT / "damped-attempt.json").read_bytes()
    if digest(pair) != "ca33843d178b885013daa127573b8927fd8d6bc290fdb2b18925e4804ad1e48d":
        raise ValueError("attempt changed")
    started = json.loads(pair, object_pairs_hook=read_unique)
    if (started.pop("state") != "invocation_pending_or_started"
            or any(record.get(k) != v for k, v in started.items())):
        raise ValueError("attempt did not match terminal")
    if (digest((ROOT / "run_once.mjs").read_bytes()) !=
            "f6ac21ee72a9a88432903c112aa8d91bb7e5d14260c0e328475b49cebbc0e162"
            or digest((ROOT / "build_slice.py").read_bytes()) !=
            "21c6e36e823c096c1c7fe5a95a94f572f490d524877b272339aa566e8efd004b"):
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
        and digest((ROOT / "damped.py").read_bytes()) == record["source_sha256"]
        and digest((ROOT / "oracle.py").read_bytes()) == record["oracle_sha256"]
    ):
        raise ValueError("inconsistent run")
    data = json.loads(stdout, object_pairs_hook=read_unique)
    result = validate(data)
    if result != record["oracle_errors"]:
        raise ValueError("wrong errors")
    changed = []
    for i in range(4):
        for key in ("rho_re", "rho_im"):
            for r in range(2):
                for c in range(2):
                    alt = deepcopy(data)
                    alt[i][key][r][c] += .001
                    changed.append(alt)
        alt = deepcopy(data)
        alt[i]["purity"] += .001
        changed.append(alt)
    changed += [data[1:], list(reversed(data)), data + [data[-1]]]
    alt = deepcopy(data)
    alt[0]["purity"] = float("nan")
    changed.append(alt)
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
