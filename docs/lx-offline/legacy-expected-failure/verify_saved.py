"""Verify the saved local expected-failure evidence without executing a guest."""
from hashlib import sha256
import json
from pathlib import Path
import re

PIN = "1e8cf5f9097a9aabba200212643709e48dac6509cfef4a340a90707a300c35ac"
FIXTURE = b"raise ValueError('fixed expected failure')"
FULL_FUEL = 650_000_000
LOW_FUEL = 64_000_000
HASH = re.compile(r"[0-9a-f]{64}\Z")
ID = re.compile(r"[0-9a-f]{32}\Z")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def exact_object(pairs):
    output = {}
    for key, value in pairs:
        require(key not in output, "duplicate JSON key")
        output[key] = value
    return output


def bad_constant(value):
    raise ValueError("non-finite JSON value: " + value)


def verify(raw):
    require(type(raw) is bytes and 1 <= len(raw) <= 4096, "unexpected saved evidence size")
    require(sha256(raw).hexdigest() == PIN, "saved evidence SHA-256 mismatch")
    value = json.loads(raw, object_pairs_hook=exact_object, parse_constant=bad_constant)
    require(value["old_case"] == "eb36f74e482edd41fbb5911754a28160037a12a3:L28"
            and value["case"] == "expected-failure", "wrong legacy anchor")
    require(value["first_state"] == "failed" and value["stop_observed"] is True
            and type(value["exit_code"]) is int and value["exit_code"] == 1,
            "expected stopped language exception")
    require(value["stderr"].splitlines()[-1] == "ValueError: fixed expected failure"
            and value["output"] == "" and value["stdout_sha256"] == sha256(b"").hexdigest(),
            "wrong exception or stdout")
    manifest = value["execution_manifest"]
    require(manifest["schema"] == "l1.execution/v1" and manifest["runtime"] == "site-wasi-python"
            and manifest["runtime_build"] == "local-development"
            and manifest["source_bytes"] == len(FIXTURE)
            and manifest["source_sha256"] == sha256(FIXTURE).hexdigest(),
            "wrong fixture or local execution identity")
    require(manifest["result_retention"] == "archived"
            and manifest["limits"]["fuel"] == FULL_FUEL
            and type(value["fuel_used"]) is int and LOW_FUEL < value["fuel_used"] <= FULL_FUEL,
            "wrong archived run or fuel measurement")
    saved = value["receipt"]
    require(HASH.fullmatch(saved["request_fingerprint"])
            and saved["request_fingerprint"] == manifest["request_fingerprint"]
            and ID.fullmatch(value["job_id"]) and ID.fullmatch(value["attempt_id"])
            and saved["job_id"] == value["job_id"] and saved["attempt_id"] == value["attempt_id"]
            and saved["state"] == "failed" and saved["stop_observed"] is True
            and saved["dispatch"] == "not_requested",
            "not the same non-dispatching terminal receipt")
    counts = [value[name] for name in ("instances", "callback_count", "claim_count",
                                       "terminal_writes", "archives")]
    require(all(type(x) is int and x == 1 for x in counts)
            and value["readonly_after_simulated_expiry_same"] is True
            and value["real_site_r2_zip"] == "not tested",
            "wrong local readback or storage scope")
    low = value["prior_budget_attempt"]
    require(low["fuel_limit"] == LOW_FUEL and low["observed_exit_code"] == 124
            and low["fixture_exception_not_observed"] is True, "wrong low-fuel observation")
    return {"case": "expected-failure", "classification": "legacy infrastructure only",
            "stopped_exit_code": 1, "stopped_exception": "ValueError: fixed expected failure",
            "fuel_used": value["fuel_used"], "low_budget_exit_code": 124,
            "saved_guest_count": value["instances"], "verification_guest_count": 0,
            "same_terminal_after_simulated_expiry": True,
            "scope": "saved evidence; local WASI and simulated storage only"}


if __name__ == "__main__":
    raw = Path(__file__).with_name("wasi-terminal.json").read_bytes()
    print(json.dumps(verify(raw), sort_keys=True))
