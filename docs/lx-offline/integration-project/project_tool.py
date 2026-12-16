"""Prepare data-only LX project jobs and independently certify saved results."""
import argparse
import base64
from decimal import Decimal
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
from zipfile import ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent
PARAM = ROOT.parent / "parameterized-integration"
MODEL_SHA = "e7509d1aa133cbb235b5abcda6057ee7c6d16f02bb6c59432ba27eb3f732abd0"
ORACLE_SHA = "ab709d56d7170b0ab3532835213e905a5d65b83935ad364233e93fedf7533743"
ENTRY_SHA = "513ed9305222953c94c9fc324135dc95c5bd529ebe496385481054c6d63552b7"
ENTRY_MODULE = "lx_integration_entry"
FUEL_MAX = 650000000
MEMORY_MAX = 100663296
HEX64 = re.compile(r"[0-9a-f]{64}")
JOB = re.compile(r"[0-9a-f]{32}")
REQUEST = re.compile(r"[A-Za-z0-9_-]{1,80}")


def demand(condition, detail):
    if not condition:
        raise ValueError(detail)


def hash_of(data):
    return sha256(data).hexdigest()


def read(path, cap):
    demand(path.is_file() and not path.is_symlink(), f"missing or unsafe input: {path}")
    with path.open("rb") as stream:
        data = stream.read(cap+1)
    demand(0 < len(data) <= cap, f"invalid file size: {path}")
    return data


def pinned(path, digest):
    source = read(path, 16384)
    demand(hash_of(source) == digest, f"unreviewed source: {path.name}")
    return source


def module(source, path):
    scope = {"__file__": str(path), "__name__": "__project_support__"}
    exec(compile(source, str(path), "exec"), scope)
    return scope


def prepare(data, request_id, runtime_build):
    demand(type(request_id) is str and REQUEST.fullmatch(request_id), "invalid request ID")
    demand(type(runtime_build) is str and HEX64.fullmatch(runtime_build), "expected an LX runtime_build SHA-256")
    workload = pinned(PARAM / "workload.py", MODEL_SHA)
    entry = pinned(ROOT / "lx_integration_entry.py", ENTRY_SHA)
    parser = module(workload, PARAM / "workload.py")
    cases = parser["read_workload"](data)
    output = BytesIO()
    with ZipFile(output, "w") as project:
        entries = {"lx_integration_entry.py": entry, "workload.py": workload, "workload.json": data}
        for name, content in sorted(entries.items()):
            info = ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            project.writestr(info, content)
    bundle = output.getvalue()
    demand(len(bundle) <= 256*1024, "project transport cap")
    project_id = hash_of(bundle)
    profile = {
        "schema": "lx.parameterized-project/v1", "project_id": project_id,
        "request_id": request_id, "runtime_build": runtime_build, "project_bytes": len(bundle),
        "entry_module": ENTRY_MODULE, "input_bytes": len(data), "input_sha256": hash_of(data),
        "workload_sha256": MODEL_SHA, "oracle_sha256": ORACLE_SHA, "entry_sha256": ENTRY_SHA,
        "case_ids": [case["id"] for case in cases],
    }
    upload = {"base64": base64.b64encode(bundle).decode("ascii"), "expected_sha256": project_id}
    run = {"project_id": project_id, "request_id": request_id, "entry_module": ENTRY_MODULE, "argv":[]}
    return bundle, profile, upload, run, cases, parser


def read_envelope(reply, profile):
    demand(type(reply) is dict and type(reply.get("job_id")) is str and JOB.fullmatch(reply["job_id"]),
           "missing authenticated LX job ID")
    if reply.get("request_id") is not None:
        demand(reply["request_id"] == profile["request_id"], "request ID mismatch")
    m = reply.get("execution_manifest")
    demand(type(m) is dict and m.get("schema") == "l1.execution/v1"
           and m.get("runtime") == "site-wasi-python" and m.get("runtime_build") == profile["runtime_build"],
           "runtime execution manifest mismatch")
    fp = m.get("request_fingerprint")
    demand(type(fp) is str and HEX64.fullmatch(fp), "request fingerprint missing")
    project = m.get("project")
    demand(type(project) is dict and project.get("project_id") == profile["project_id"]
           and project.get("entry_module") == ENTRY_MODULE and project.get("argv") == []
           and project.get("dependency_id") is None and project.get("dependency_ids") in (None, [])
           and project.get("dataset") is None and project.get("datasets") in (None, [])
           and m.get("dataset") is None and m.get("datasets") in (None, []),
           "project or mount manifest mismatch")
    limits = m.get("limits")
    demand(type(limits) is dict and limits.get("guest_linear_memory_bytes") == MEMORY_MAX
           and limits.get("fuel") == FUEL_MAX and limits.get("stdout_bytes") == 4000,
           "execution limits mismatch")
    return m


def certify(bundle, profile, accepted, terminal):
    demand(hash_of(bundle) == profile.get("project_id"), "prepared project digest mismatch")
    with ZipFile(BytesIO(bundle)) as project:
        demand(project.namelist() == ["lx_integration_entry.py", "workload.json", "workload.py"],
               "invalid project inventory")
        info = project.getinfo("workload.json")
        demand(0 < info.file_size <= 8192, "invalid project JSON size")
        data = project.read(info)
    check_bundle, check_profile, _, _, cases, model = prepare(data, profile["request_id"], profile["runtime_build"])
    demand((check_bundle, check_profile) == (bundle, profile), "package or input was changed")
    first = read_envelope(accepted, profile)
    last = read_envelope(terminal, profile)
    demand(accepted["job_id"] == terminal["job_id"] and first == last, "not the original accepted job")
    demand(terminal.get("state") == "succeeded" and terminal.get("stop_observed") is True,
           "unknown or failed stop; do not replay")
    if accepted.get("attempt_id") is not None:
        demand(accepted["attempt_id"] == terminal.get("attempt_id"), "different execution attempt")
    result = terminal.get("result")
    demand(type(result) is dict and result.get("exit_code") == 0 and result.get("termination") is None
           and result.get("stderr") == "" and type(result.get("fuel_used")) is int
           and 0 < result["fuel_used"] <= FUEL_MAX, "failed or out-of-budget guest")
    stdout = result.get("stdout")
    demand(type(stdout) is str and 0 < len(stdout.encode()) <= 4000, "invalid output length")
    output = json.loads(stdout, parse_float=Decimal, parse_constant=model["rejected_constant"],
                        object_pairs_hook=model["object_from_pairs"])
    demand(type(output) is dict and output.get("input_sha256") == profile["input_sha256"],
           "result belongs to different input bytes")
    oracle = module(pinned(PARAM / "verify_workload.py", ORACLE_SHA), PARAM / "verify_workload.py")
    certificate = oracle["check_results"](cases, output)
    return {"job_id": terminal["job_id"], "project_id": profile["project_id"],
            "runtime_build": profile["runtime_build"], "request_fingerprint": last["request_fingerprint"],
            "input_sha256": profile["input_sha256"], "stdout_sha256": hash_of(stdout.encode()),
            "fuel_used": result["fuel_used"], "certificate": certificate}


def encode(data):
    return (json.dumps(data, sort_keys=True, indent=2) + "\n").encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    pack = sub.add_parser("prepare")
    pack.add_argument("workload", type=Path)
    pack.add_argument("output", type=Path)
    pack.add_argument("--request-id", required=True)
    pack.add_argument("--runtime-build", required=True)
    cert = sub.add_parser("certify")
    cert.add_argument("output", type=Path)
    cert.add_argument("accepted", type=Path)
    cert.add_argument("result", type=Path)
    args = parser.parse_args()
    if args.mode == "prepare":
        bundle, profile, upload, run, _, _ = prepare(read(args.workload, 8192), args.request_id, args.runtime_build)
        args.output.mkdir(mode=0o700)
        for name, data in (("project.zip", bundle), ("manifest.json", encode(profile)),
                           ("dataset-put.args.json", encode(upload)), ("project-run.args.json", encode(run))):
            with (args.output / name).open("xb") as stream:
                stream.write(data)
        print(json.dumps(profile, sort_keys=True))
    else:
        result = certify(read(args.output / "project.zip", 256*1024),
                         json.loads(read(args.output / "manifest.json", 16384)),
                         json.loads(read(args.accepted, 32768)), json.loads(read(args.result, 32768)))
        print(json.dumps(result, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
