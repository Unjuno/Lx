#!/usr/bin/env python3
"""Choose and verify an existing LX optimization profile. Does not run a solver."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
MIB = 1024 * 1024
SHIM_SET = "699778ae49064945dae446582301c8b2b619b0dd1051fc2a3442506b70a8fea9"
SHIM_PACKAGE = "4025e157abfadd44037158899001a4ea0407651c2ee9c8a9f51d5c9d0ecf613c"


def require(ok, why):
    if not ok:
        raise ValueError(why)


def canonical_json(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def check_file(path, spec, cap, gzip_ok=False):
    require(path.is_file(), f"{path.name}: regular file required")
    require(path.stat().st_size <= cap, f"{path.name}: input exceeds profile cap")
    digest = hashlib.sha256()
    seen = 0
    def consume(stream):
        nonlocal seen
        while True:
            data = stream.read(min(1024 * 1024, cap + 1 - seen))
            if not data:
                break
            seen += len(data)
            require(seen <= cap, f"{path.name}: payload exceeds profile cap")
            digest.update(data)
    with path.open("rb") as fp:
        compressed = gzip_ok and fp.read(2) == b"\x1f\x8b"
        fp.seek(0)
        if compressed:
            with gzip.GzipFile(fileobj=fp) as contents:
                consume(contents)
        else:
            consume(fp)
    if "bytes" in spec:
        require(seen == spec["bytes"], f"{path.name}: byte count differs from profile")
    require(digest.hexdigest() == spec["sha256"], f"{path.name}: SHA-256 differs from profile")
    return seen


def check_loader(directory, spec):
    check_file(directory / "site-wasi-runtime.mjs", spec, MIB)
    files = sorted((directory / "shim/dist").iterdir())
    require(len(files) == 9, "archive shim file count differs from profile")
    keys = []
    for f in files:
        require(f.is_file() and f.stat().st_size <= MIB, "invalid shim component")
        keys.append([f.name, hashlib.sha256(f.read_bytes()).hexdigest()])
    require(hashlib.sha256(canonical_json(keys)).hexdigest() == SHIM_SET, "archive shim differs from profile")
    check_file(directory / "shim/package.json", {"sha256": SHIM_PACKAGE}, MIB)


def check_assets(directory, spec):
    n = check_file(directory / "fonts.raw", spec["fonts"], 10 * MIB)
    p = directory / "runtime-archive.json"
    require(p.is_file() and p.stat().st_size <= MIB, "invalid plot metadata")
    paths = json.loads(p.read_text(encoding="utf-8"))["paths"]
    require(isinstance(paths, dict) and len(paths) == 204 and
            hashlib.sha256(canonical_json(paths)).hexdigest() == spec["path_table_sha256"],
            "archive path table differs from profile")
    return n


def verify(a, p):
    artifacts = p["artifacts"]
    require(("project" in artifacts) == (a.project is not None),
            "this profile requires --project" if "project" in artifacts else "this profile does not take --project")
    require(("fonts" in artifacts) == (a.assets is not None),
            "this profile requires --assets" if "fonts" in artifacts else "this profile does not take --assets")
    sizes = {
        "wasm": check_file(a.wasm, artifacts["wasm"], p["runtime_wasm_cap_mib"] * MIB, gzip_ok=True),
        "stdlib": check_file(a.stdlib, artifacts["stdlib"], 32 * MIB, gzip_ok=True),
    }
    check_loader(a.loader_dir, artifacts["loader"])
    if a.project is not None:
        sizes["project"] = check_file(a.project, artifacts["project"], 256 * 1024)
    if a.assets is not None:
        sizes["fonts"] = check_assets(a.assets, artifacts)
    print(json.dumps({"profile": a.profile, "matching_artifacts": True, "raw_payload_bytes": sizes,
                      "guest_started": False, "scope": "identity only; not a solver run or hosted admission"}))


def main():
    info = json.loads((HERE / "profiles.json").read_text(encoding="utf-8"))
    profiles = info["profiles"]
    cold = info["cold_checkout"]
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)
    sub.add_parser("list", help="list the six evidence-backed choices")
    sub.add_parser("show", help="show exact pins, guide and receipts").add_argument("profile", choices=profiles)
    sub.add_parser("recommend", help="suggest by structure; no automatic backend fallback").add_argument(
        "problem", choices=("integer-linear", "continuous-linear", "linprog-api", "modeled-qp", "sparse-qp",
                            "soc", "exponential-cone", "psd2", "other"))
    v = sub.add_parser("verify", help="verify retained file hashes only")
    v.add_argument("profile", choices=profiles)
    for flag in ("wasm", "stdlib", "loader-dir", "project", "assets"):
        v.add_argument("--" + flag, type=Path, required=flag in ("wasm", "stdlib", "loader-dir"))
    a = p.parse_args()
    if a.action == "list":
        for name, info in profiles.items():
            print(f"{name}: {info['problem']}")
    elif a.action == "show":
        print(json.dumps({"profile": a.profile, "cold_checkout": cold, **profiles[a.profile]}, ensure_ascii=False, indent=2))
    elif a.action == "recommend":
        match = {
            "integer-linear": "highs-compact", "continuous-linear": "highs-compact",
            "linprog-api": "highs-linprog", "modeled-qp": "cvxpy-qp", "sparse-qp": "osqp-matrices",
            "soc": "cvxpy-conic", "exponential-cone": "cvxpy-conic", "psd2": "cvxpy-psd2",
        }.get(a.problem)
        if match is None:
            p.error("no verified profile for this problem family; no execution or fallback")
        print(json.dumps({"profile": match, "scope": "fixed-case evidence", "guest_started": False,
                          "runtime_artifacts_in_checkout": cold["solver_binaries_included"],
                          "guide": profiles[match]["guide"]}))
    else:
        try:
            verify(a, profiles[a.profile])
        except (ValueError, OSError, EOFError, KeyError) as exc:
            p.error(str(exc))


if __name__ == "__main__":
    main()
