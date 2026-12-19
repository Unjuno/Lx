"""Validate a legacy case ledger; optionally resolve pinned files using only local Git."""
import argparse
from collections import Counter
from pathlib import Path
import json
import os
import re
import subprocess


def demand(condition, detail):
    if not condition:
        raise ValueError(detail)


def unique_pairs(items):
    out = {}
    for key, value in items:
        demand(key not in out, "duplicate key " + key)
        out[key] = value
    return out


def oid(value):
    return isinstance(value, str) and re.fullmatch("[a-f0-9]{40}", value)


def sha256(value):
    return isinstance(value, str) and re.fullmatch("[a-f0-9]{64}", value)


def load(raw):
    def nonfinite(value):
        raise ValueError("non-finite JSON value: " + value)
    return json.loads(raw, object_pairs_hook=unique_pairs, parse_constant=nonfinite)


def git(repo, *args):
    env = dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0")
    return subprocess.check_output(["git", "--no-pager", "-c", "protocol.allow=never",
                                    "-C", str(repo), *args], env=env)


def check_file(repo, revision, ref, *, expected_case=None):
    demand(oid(revision) and oid(ref["git_blob_sha1"]), "invalid source pin")
    path = ref["path"]
    demand(path.startswith(("recovery/", "docs/", "sites/")) and ".." not in Path(path).parts, "unsafe reference")
    if repo is None:
        return
    spec = f"{revision}:{path}"
    demand(git(repo, "rev-parse", spec).decode().strip() == ref["git_blob_sha1"], "blob differs: " + spec)
    if "line" in ref:
        lines = git(repo, "show", spec).splitlines()
        lineno = ref["line"]
        demand(0 < lineno <= len(lines), "line unavailable: " + spec)
        if expected_case is not None:
            receipt = load(lines[lineno - 1])
            demand(receipt.get("name") == expected_case and receipt.get("kind") == "case"
                   and receipt.get("pass") is True and receipt["result"].get("stop_observed") is True,
                   "wrong original case: " + expected_case)


def check(value, repo):
    demand(value.get("schema") == "lx.legacy-operation-proof-ledger/v1", "wrong schema")
    rows = value["rows"]
    old = value["legacy_commit"]
    main = value["main_at_crosswalk"]
    demand(oid(old) and oid(main), "wrong snapshot pins")
    demand(len(rows) == len({(row["profile"],row["case"]) for row in rows}) == 41, "missing or duplicate case")
    all_profiles = Counter(row["profile"] for row in rows)
    sci_profiles = Counter(row["profile"] for row in rows if row["kind"] == "science")
    demand(dict(all_profiles) == {"base": 17, "science-plus": 9, "engineering": 12, "analysis": 3}, "wrong old counts")
    demand(dict(sci_profiles) == {"base": 14, "science-plus": 9, "engineering": 12, "analysis": 3}, "wrong science counts")
    aud = value["old_distribution_audit"]
    demand(aud["population"] == 114 and len(aud["old_audit_lock_blobs"]) == 4, "wrong package population")
    demand(aud["verified"] == {"exact_version_wasi": 16, "different_or_substitute": 8, "unverified": 90}, "wrong historical audit")
    exact_origin_cases = {"namespace-readonly-input", "scratch-isolated", "expected-failure"}
    controls = {r["case"] for r in rows if r["kind"] == "historical_non_science_regression"}
    demand(controls == exact_origin_cases, "bad classification")
    total_hosted = 0
    for row in rows:
        check_file(repo, old, row["legacy_fixture"])
        r = row["legacy_terminal"]
        check_file(repo, old, r, expected_case=row["case"])
        demand(sha256(r["profile_runtime_build"]) and r["stop_observed"] is True and r["legacy_reported_pass"] is True,
               "invalid legacy evidence")
        e = "failed" if row["case"] == "expected-failure" else "succeeded"
        demand(r["expected_state"] == e, "bad legacy terminal state")
        for evidence in row["offline_workflow_evidence"]:
            if evidence.get("main_commit") == main:
                for file in evidence["sources"]:
                    check_file(repo, main, file)
            else:
                demand(evidence.get("location") == "isolated_team_workspace_not_merged_on_snapshot"
                       and sha256(evidence.get("sha256")), "workspace evidence has no digest")
        current = row["current_v71_hosted_evidence"]
        if current is not None:
            demand(row["kind"] == "science" and current.get("scope") == "owner_only_lx_sites"
                   and current.get("real_guest") is True and sha256(current.get("runtime_build"))
                   and current.get("observed_stop") is True and current.get("identical_same_attempt_readback") is True
                   and sha256(current.get("output_sha256")) and current.get("replayed") is False,
                   "do not promote some other evidence to live Sites proof")
            total_hosted += 1
    return {"scientific_cases":sum(sci_profiles.values()),"non_science":len(controls),
            "selected_offline_evidence_rows":sum(bool(r["offline_workflow_evidence"]) for r in rows),
            "selected_historical_hosted_evidence_rows":sum(bool(r["historical_hosted_evidence"]) for r in rows),
            "admitted_current_v71_hosted_cases":total_hosted,"optional_local_git_resolved":repo is not None,
            "jobs_started":0}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("ledger", type=Path)
    ap.add_argument("--repo", type=Path)
    args = ap.parse_args()
    print(json.dumps(check(load(args.ledger.read_text()), args.repo), sort_keys=True))
