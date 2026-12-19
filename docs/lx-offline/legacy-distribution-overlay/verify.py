"""Verify the pinned LX distribution overlay from existing Git blobs or an offline corpus."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess

SCHEMA = "lx.legacy-distribution-overlay/v1"
OLD_BUCKETS = {"exact_version_wasi": 16, "different_or_substitute": 8, "unverified": 90}
RELATIONS = {"original_api", "original_api_adapted", "subset_api",
             "different_version_api", "substitute", "kernel_only", "scoped_extension"}
RUNTIMES = {"lx_local_wasi", "reference_wasi", "pyodide_wasm", "standalone_wasm", "host_native"}
STORAGE = {"mock_storage_only", "no_saved_result_demonstrated", "native_file_check_only"}
GIT_ID = re.compile(r"[0-9a-f]{40}\Z")
PATH = re.compile(r"[a-zA-Z0-9_.\-/]+\Z")
MAX_BLOB_BYTES = 2 * 1024 * 1024

class VerificationError(ValueError):
    """A condition did not match a fixed evidence record."""


def need(condition, reason):
    if not condition:
        raise VerificationError(reason)


def unique_pairs(pairs):
    obj = {}
    for k, v in pairs:
        need(k not in obj, "duplicate JSON field in evidence")
        obj[k] = v
    return obj


def decode(raw):
    return json.loads(raw, object_pairs_hook=unique_pairs,
                      parse_constant=lambda v: (_ for _ in ()).throw(
                          VerificationError(f"non-finite evidence value: {v}")))


def git_blob_id(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode("ascii") + raw, usedforsecurity=False).hexdigest()


def normalize(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def pointer(value, path):
    safe = path.split(".")
    need(all(safe), "empty key in witness path")
    for part in safe:
        if isinstance(value, list) and part.isdecimal() and int(part) < len(value):
            value = value[int(part)]
        elif isinstance(value, dict) and part in value:
            value = value[part]
        else:
            raise VerificationError(f"witness path missing: {path}")
    return value


def read_from_git(repo, ref, path):
    env = dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_OPTIONAL_LOCKS="0",
               GIT_NO_REPLACE_OBJECTS="1", GIT_TERMINAL_PROMPT="0")
    return subprocess.check_output(
        ["git", "--no-optional-locks", "-c", "protocol.allow=never",
         "-c", "protocol.https.allow=never", "-c", "protocol.ssh.allow=never",
         "-c", "protocol.ext.allow=never", "-c", "protocol.file.allow=never",
         "-C", str(repo), "cat-file", "blob", f"{ref}:{path}"],
        env=env, stderr=subprocess.DEVNULL, timeout=10)


def checked(read, ref, item):
    need(GIT_ID.fullmatch(ref) is not None, "bad evidence commit")
    need(set(item) == {"path", "git_blob_sha1"}, "unexpected evidence reference")
    path, pin = item["path"], item["git_blob_sha1"]
    need(PATH.fullmatch(path) and all(x not in ("", ".", "..") for x in path.split("/"))
         and not PurePosixPath(path).is_absolute(), "unsafe evidence path")
    need(GIT_ID.fullmatch(pin) is not None, "bad evidence blob")
    data = read(ref, path, pin)
    need(isinstance(data, bytes) and len(data) <= MAX_BLOB_BYTES, f"large or non-byte evidence: {path}")
    need(git_blob_id(data) == pin, f"mismatched public Git blob: {path}")
    return data


def platforms(items):
    return sorted({env for env, *_ in items})


def strength(prior, seen):
    if prior == "exact_version_wasi" or any(
        env == "lx_local_wasi" and rel in {"original_api", "original_api_adapted"}
        for env, rel, _ in seen
    ):
        return "lx_scoped_exact_version"
    if prior == "different_or_substitute" or any(
        env == "lx_local_wasi" and rel in {"different_version_api", "substitute"}
        for env, rel, _ in seen
    ):
        return "lx_different_version_or_substitute"
    if any(env in {"reference_wasi", "pyodide_wasm"} for env, _, _ in seen):
        return "other_wasm_runtime"
    if any(env == "standalone_wasm" for env, _, _ in seen):
        return "standalone_kernel_only"
    if any(env == "host_native" for env, _, _ in seen):
        return "native_only"
    return "unverified_under_this_audit"


def audit(manifest, read):
    need(manifest["schema"] == SCHEMA, "wrong coverage overlay schema")
    reviewed, legacy = manifest["reviewed_main"], manifest["legacy_linux"]
    old = decode(checked(read, reviewed, manifest["historical_ledger"]))
    need(old["legacy_commit"] == legacy and
         old["audited_main_commit"] == manifest["historical_main"], "wrong audited snapshot")
    need(len(old["locked_files"]) == 4, "wrong number of lockfiles")
    locked = {}
    rows_raw = 0
    for path, pin in old["locked_files"].items():
        for row in decode(checked(read, legacy, {"path": path, "git_blob_sha1": pin})):
            name, version = normalize(row["name"]), row["version"]
            need(name not in locked or locked[name] == version, f"conflicting versions: {name}")
            locked[name] = version
            rows_raw += 1
    need(len(locked) == 114 and rows_raw == 150 and "pip" not in locked,
         "legacy denominator changed")
    rows = {r["name"]: r for r in old["rows"]}
    need(len(old["rows"]) == 114 and len(rows) == 114 and set(locked) == set(rows),
         "historical ledger incomplete")
    historical = Counter(r["bucket"] for r in rows.values())
    need(historical == OLD_BUCKETS, "historical assessment changed")
    need(all(r["legacy_version"] == locked[n] for n, r in rows.items()),
         "legacy version does not match fixed locks")

    joined = defaultdict(list)
    ids = set()
    ran = 0
    for entry in manifest["entries"]:
        id_, env, storage = entry["id"], entry["environment"], entry["storage"]
        need(id_ not in ids and bool(entry["prerequisite"]), "duplicate or incomplete receipt join")
        ids.add(id_)
        need(env in RUNTIMES and storage in STORAGE,
             "this overlay may not assert formal serving or retained storage")
        witness = decode(checked(read, reviewed, entry["receipt"]))
        need(len(entry["checks"]) >= 3, f"insufficient receipt checks: {id_}")
        for check in entry["checks"]:
            value = decode(pointer(witness, check["parse"])) if "parse" in check else witness
            v, desired = pointer(value, check["at"]), check["equals"]
            need(type(v) is type(desired) and v == desired, f"observed field differs: {id_}/{check['at']}")
            ran += 1
        need(bool(entry["claims"]), f"empty distribution join: {id_}")
        seen = set()
        for c in entry["claims"]:
            n, rel, ver = c["name"], c["relation"], c["version"]
            need(n in locked and n not in seen and rel in RELATIONS and bool(c["scope"]),
                 f"unrecognized distribution assertion: {id_}/{n}")
            seen.add(n)
            if rel in {"original_api", "original_api_adapted", "subset_api", "kernel_only"}:
                need(ver == locked[n], f"precise version differs: {id_}/{n}")
            elif rel == "different_version_api":
                need(ver != locked[n], f"migration version distinction disappeared: {id_}/{n}")
            if env == "standalone_wasm":
                need(rel == "kernel_only", "standalone kernels cannot claim legacy Python API")
            if rel == "scoped_extension":
                need(rows[n]["bucket"] == "exact_version_wasi" and ver == locked[n],
                     "scoped extension cannot invent an exact-version package claim")
            joined[n].append((env, rel, id_))
    for row in manifest["excluded"]:
        need(bool(row["reason"]), "excluded candidate missing explanation")
        checked(read, reviewed, row["source"])

    table = []
    for name, version in sorted(locked.items()):
        prior = rows[name]["bucket"]
        observed = joined[name]
        table.append({"distribution": name, "legacy_version": version,
                      "historical_bucket": prior, "strongest_reviewed_evidence": strength(prior, observed),
                      "observed_added_runtimes": platforms(observed),
                      "receipt_ids": sorted(i for _, _, i in observed),
                      "exact_original_api": sorted(i for _, r, i in observed if
                                                   r in {"original_api", "original_api_adapted"}),
                      "formal_current_v71_execution_and_recovery": "not_admitted"})
    counts = Counter(r["strongest_reviewed_evidence"] for r in table)
    return {"reviewed_main": reviewed, "legacy_lock_commit": legacy,
            "historical_main": manifest["historical_main"], "lock_rows": rows_raw,
            "distributions": len(table), "historical_counts": dict(historical),
            "strongest_reviewed_evidence": dict(counts),
            "current_v71_same_job_stored_result_claims_admitted": 0,
            "new_receipts": len(ids), "scope_exclusions": len(manifest["excluded"]),
            "receipt_fields_checked": ran, "rows": table}


def as_tsv(table):
    keys = ("distribution", "legacy_version", "historical_bucket", "strongest_reviewed_evidence",
            "observed_added_runtimes", "receipt_ids", "exact_original_api",
            "formal_current_v71_execution_and_recovery")
    yield "\t".join(keys)
    for row in table:
        yield "\t".join(",".join(v) if isinstance(v, list) else v for v in (row[k] for k in keys))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument("--repo", type=Path, help="existing clone containing all pinned blobs; never fetch")
    source.add_argument("--corpus", type=Path, help="independently acquired raw pinned public blobs by Git SHA")
    p.add_argument("--format", choices=("summary", "json", "tsv"), default="summary")
    a = p.parse_args()
    read = (lambda ref, path, pin: read_from_git(a.repo, ref, path)) if a.repo else (
        lambda ref, path, pin: (a.corpus / pin).read_bytes())
    try:
        outcome = audit(decode(Path(__file__).with_name("overlay.json").read_bytes()), read)
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        p.exit(1, f"coverage proof incomplete: {error}\n")
    if a.format == "tsv":
        print("\n".join(as_tsv(outcome["rows"])))
    else:
        if a.format == "summary":
            del outcome["rows"]
        print(json.dumps(outcome, sort_keys=True))


if __name__ == "__main__":
    main()
