"""Check pinned archive-attempt and terminal text without invoking WASI."""
from copy import deepcopy
from hashlib import sha256
import json
import runpy
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PINNED = {
    "build_pyscf_slice.py": "7509acfa8fc1da956b294390ec8cbf2492267eae0a3204cf1d4b25cd7c1a1050",
    "build_ase_slice.py": "d99fd89ad369bd1dc5c8a6187ee8022baf152a038514962ccc78e92481baa422",
    "fixed_components.py": "5b5e591aba44827ed648204612c75cb62c325f5a1f74e3f4a0258afaddcb7d2b",
    "oracle.py": "875ffe87b4accc03493b6eac2418e581484d766a5aff5ba4bafe149240675391",
    "run_once.mjs": "74057ce7a5b2fe47c0a0c1c694df0ede50f42b82d796c8a50cc77a6032726e6e",
    "components-attempt.json": "db9d6d9cebb76c66855825304bfaf0e37cad0e022e1944a3ae43a820a887fd87",
    "components-terminal.json": "6461cacadf3fddf6391f751f029552137ae7c2a6003e4dd754be8988f081ed57",
}


def insist(condition, message):
    if not condition:
        raise ValueError(message)


def cases(data):
    for i in range(10):
        for j in range(10):
            other = deepcopy(data)
            other["pyscf"]["operator"][i][j] += .001
            yield other
    for i in range(10):
        other = deepcopy(data)
        other["pyscf"]["eigenvalues"][i] += .001
        yield other
    for wrong in (-1.e-14, .001, float("nan")):
        other = deepcopy(data)
        other["pyscf"]["orthogonality"] = wrong
        yield other
    for member in ("operator", "eigenvalues"):
        other = deepcopy(data)
        other["pyscf"][member].pop()
        yield other
    for member, length in (("stiffness", 81), ("stress", 6)):
        for i in range(length):
            other = deepcopy(data)
            other["ase"][member][i] += .001
            yield other
        other = deepcopy(data)
        other["ase"][member].pop()
        yield other
    for member, errors in {"energy_density": (.001, float("nan")), "stress_calls": (17, 19, True)}.items():
        for wrong in errors:
            other = deepcopy(data)
            other["ase"][member] = wrong
            yield other
    for member in ("ase", "pyscf"):
        other = deepcopy(data)
        del other[member]
        yield other


def main():
    for name, expected in PINNED.items():
        insist(sha256((HERE / name).read_bytes()).hexdigest() == expected, "sha256: " + name)
    validate = runpy.run_path(str(HERE / "oracle.py"))["validate"]
    attempt = json.loads((HERE / "components-attempt.json").read_bytes())
    terminal = json.loads((HERE / "components-terminal.json").read_bytes())
    insist(attempt.pop("state") == "invocation_pending_or_started", "attempt journal")
    insist(all(terminal[k] == v for k, v in attempt.items()), "journal identities")
    insist(attempt["source_sha256"] == PINNED["fixed_components.py"], "fixture identity")
    insist(attempt["oracle_sha256"] == PINNED["oracle.py"], "oracle identity")
    insist(terminal["guest_calls"] == 1 and terminal["stop_observed"] is True, "single guest termination")
    insist(terminal["verified"] is True and terminal["hosted_transfer"] is False, "receipt scope")
    insist(terminal["exit_code"] == 0 and terminal["termination"] is None and
           terminal["stderr_bytes"] == 0 and terminal["stderr"] == "", "clean guest stop")
    insist(terminal["fuel_cap"] == 220000000 and 0 < terminal["fuel_used"] <= terminal["fuel_cap"]
           and terminal["memory_max_mib"] == 96, "bounded guest")
    raw = terminal["stdout"].encode()
    insist(0 < len(raw) == terminal["stdout_bytes"] < terminal["stdout_cap_bytes"] and
           sha256(raw).hexdigest() == terminal["stdout_sha256"], "guest stdout integrity")
    result = json.loads(raw)
    stats = validate(result)
    insist(stats == terminal["oracle_errors"], "oracle agreement")

    refusals = 0
    for mutation in cases(result):
        try:
            validate(mutation)
        except (TypeError, ValueError, IndexError, KeyError):
            refusals += 1
        else:
            raise ValueError("oracle accepted a known invalid mutation")
    insist(refusals == 211, "unexpected mutation count")
    print(json.dumps({"receipt": "PASS", "oracle": stats, "mutations_rejected": refusals,
                      "new_guest_calls": 0}, sort_keys=True))


if __name__ == "__main__":
    insist(len(sys.argv) == 1, "verify.py accepts no arguments")
    main()
