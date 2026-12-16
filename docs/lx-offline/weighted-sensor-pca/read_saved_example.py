"""Rebuild the pinned data-only example and verify the saved result. No network or guest."""
from hashlib import sha1, sha256
from pathlib import Path
import json
import runpy

HERE = Path(__file__).resolve().parent
PINS = {
    "started.json": "aca47cbe170ac10a45890f75b5f5b99275f2019f",
    "terminal.json": "340e9017634796d9270716f80dd7e693d8c7fb34",
    "example.json": "23863e13d2058df710fd9c1d6d861f628d01c6d8",
}
PROJECT_ID = "7c340c1d09194d7121e302ec936ca57d27be356b45c7161a4d99284210fd7b4a"
START_COMMIT = "9872515c14ad649435f5fbccd4a113bce4007cfc"

def check(condition, message):
    if not condition:
        raise ValueError(message)

def pinned(name):
    p = HERE / name
    check(p.is_file() and not p.is_symlink(), "unsafe file: " + name)
    with p.open("rb") as f:
        data = f.read(32769)
    check(0 < len(data) <= 32768, "invalid length: " + name)
    key = sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
    check(key == PINS[name], "immutable fixture mismatch: " + name)
    return data

def read_saved():
    start = json.loads(pinned("started.json"))
    done = json.loads(pinned("terminal.json"))
    check(start["state"] == "pending_or_started" and done["state"] == "terminal" and
          done["start_commit"] == START_COMMIT and done["verified"] is True, "invalid journal pair")
    for k in ("profile", "runtime_build", "runtime_pins", "worker_pins", "fuel_cap",
              "memory_initial_mib", "memory_max_mib", "stdout_cap", "stderr_cap"):
        check(start[k] == done[k], "mismatched start/terminal: " + k)
    check((done["memory_initial_mib"], done["memory_max_mib"], done["fuel_cap"],
           done["stdout_cap"], done["stderr_cap"]) == (40,96,650000000,4000,2000), "unexpected caps")
    check(all(done[k] == 1 for k in ("instances","callbacks","claims","terminal_writes")) and
          done["repeat_read_identical"] is True, "not a one-run recovery")
    check(done["receipt"]["stop_observed"] is True and
          done["receipt"]["attempt_id"] == done["result"]["attempt_id"] and
          done["receipt"]["outcome"]["result"] == done["result"]["result"], "receipt mismatch")

    tool = runpy.run_path(str(HERE / "project_tool.py"))["scope"]
    p = done["profile"]
    bundle, profile, *_ = tool["prepare"](pinned("example.json"), p["request_id"], p["runtime_build"])
    check(profile == p and len(bundle) == 7000 and sha256(bundle).hexdigest() == PROJECT_ID,
          "project bytes changed")
    actual = tool["certify"](bundle, profile, done["accepted"], done["result"])
    check(actual == done["certificate"], "saved certificate differs from independent rerun of checks")

    values = json.loads(done["result"]["result"]["stdout"])
    first = values["cases"][0]
    return {
        "scope": "saved offline WASI result only; no execution or hosted service",
        "project_id": PROJECT_ID,
        "job_id": actual["job_id"],
        "stdout_sha256": actual["stdout_sha256"],
        "example": first["id"],
        "covariance": first["covariance"],
        "weighted_mean": first["mean"],
        "leading_projector": first["top_projector"],
        "explained_variance_fraction": first["top_fraction"],
        "verified_cases": actual["certificate"]["cases"],
    }

if __name__ == "__main__":
    print(json.dumps(read_saved(), indent=2, sort_keys=True))
