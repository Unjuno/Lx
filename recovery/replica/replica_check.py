"""Compare an L1 baseline and an LX replica using saved authenticated MCP replies."""
import argparse
import hashlib
import json
from pathlib import Path
import re

SHA256 = re.compile(r"[0-9a-f]{64}")
EXPECTED_CAPTURE = {
    "exit_code": 0,
    "stdout": "a" * 3999 + "b", "stderr": "c" * 1999 + "d",
    "stdout_total_bytes": 4001, "stdout_captured_bytes": 4000, "stdout_truncated": True,
    "stderr_total_bytes": 2001, "stderr_captured_bytes": 2000, "stderr_truncated": True,
}
MISSING = object()

def same(actual, expected):
    return type(actual) is type(expected) and actual == expected

def differences(left, right, at):
    if isinstance(left, dict) and isinstance(right, dict):
        for key in sorted(left.keys() | right.keys()):
            yield from differences(left.get(key,MISSING),right.get(key,MISSING),f"{at}.{key}")
    elif not same(left,right):
        yield at

def check(reference, replica, source):
    caps, findings = [], []
    for label, snapshot in (("reference",reference),("replica",replica)):
        if not isinstance(snapshot,dict):
            raise ValueError("expected a snapshot object")
        cap = snapshot.get("capabilities")
        if not isinstance(cap,dict) or not isinstance(cap.get("runtime_build"),str) or not SHA256.fullmatch(cap["runtime_build"]):
            raise ValueError("missing or malformed runtime fingerprint")
        caps.append({key:value for key,value in cap.items() if key != "site"})
        probe = snapshot.get("probe")
        if not isinstance(probe,dict):
            raise ValueError("missing completed probe object")
        manifest,payload=probe.get("execution_manifest"),probe.get("result")
        for field,record,expected in [("state",probe,"succeeded"),("stop_observed",probe,True)]:
            if not same(record.get(field),expected):
                findings.append(f"{label}.probe.{field}")
        for field,expected in (("source_sha256",source),("runtime_build",cap["runtime_build"])):
            if not isinstance(manifest,dict) or not same(manifest.get(field),expected):
                findings.append(f"{label}.probe.execution_manifest.{field}")
        for field,expected in EXPECTED_CAPTURE.items():
            if not isinstance(payload,dict) or not same(payload.get(field),expected):
                findings.append(f"{label}.probe.result.{field}")
    return [*differences(*caps,"capabilities"),*findings]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("l1",type=Path)
    parser.add_argument("replica",type=Path)
    args=parser.parse_args()
    try:
        source=hashlib.sha256(Path(__file__).with_name("probe_output_capture.py").read_bytes()).hexdigest()
        reports=check(json.loads(args.l1.read_text()),json.loads(args.replica.read_text()),source)
    except (OSError,ValueError):
        print(json.dumps({"status":"invalid_input"}))
        return 2
    print(json.dumps({"status":"drift" if reports else "pass","fields":reports}))
    return int(bool(reports))

if __name__ == "__main__":
    raise SystemExit(main())
