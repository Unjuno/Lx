"""Validate a legacy case ledger; optionally resolve pinned files using only local Git."""
import argparse
from collections import Counter
from pathlib import Path
import hashlib
import json
import os
import re
import subprocess


PYWT206_RUN = "pr206_pywavelets_1d_archive"
PYWT206_KIND = "original_pywavelets_1d_wasi_and_ci_disk_readback"
# These two canonical JSON pins lock the one public CI receipt, not other PRs.
PYWT206_RUN_PIN = "3045263e20544f3e61a0917c66afb9d83440a123a0ef3b61677455263e438a67"
PYWT206_EVIDENCE_PIN = "76d21f6f214d4888aa1e46e851543119d48682f63cf4989b3e8ed38338fea21f"


def evidence_pin(record):
    encoded = json.dumps(record, sort_keys=True, separators=(",", ":")).encode("ascii")
    return hashlib.sha256(encoded).hexdigest()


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


def check_science_ci_anchor(record, repo):
    demand(record["conclusion"] == "success" and record["sites_calls"] == 0
           and all(oid(record[k]) for k in ("tested_commit", "merged_main_commit")),
           "invalid GitHub CI anchor")
    demand(all(type(record[k]) is int and record[k] > 0
               for k in ("pr", "run_id", "job_id", "attempt")), "bad workflow identifier")
    revision_pair = (record["tested_commit"], record["merged_main_commit"])
    if record["pr"] == 203:
        # #202 landed during that check, adding a separate compiler-only workflow.
        additions = [".github/workflows/lx-pywt-native-object.yml",
                     *("docs/lx-offline/legacy-native-api-closure/pywt-ci/" + name
                       for name in ("README.md", "compile_one.py", "test_compile_one.py"))]
        trees = (record["tested_git_tree"], record["merged_git_tree"])
        demand("shared_git_tree" not in record and all(oid(tree) for tree in trees)
               and trees[0] != trees[1] and record["intervening_only_added_paths"] == additions,
               "Control CI tree delta must be only the four #202 additions")
        if repo is not None:
            delta = git(repo, "diff-tree", "--no-commit-id", "-r", "--name-status", "--no-renames",
                        *revision_pair).decode().splitlines()
            demand(delta == ["A\t" + name for name in additions], "unexpected Control CI tree changes")
    else:
        demand(oid(record["shared_git_tree"]), "invalid CI shared tree")
        trees = (record["shared_git_tree"],) * 2
    wf = record["workflow"]
    workflow_path = ".github/workflows/lx-archive-readback.yml"
    if record["pr"] == 206:
        demand(evidence_pin(record) == PYWT206_RUN_PIN, "wrong #206 CI anchor")
        workflow_path = ".github/workflows/lx-pywt-old1d-cold.yml"
    demand(wf["path"] == workflow_path and oid(wf["git_blob_sha1"]), "wrong workflow pin")
    if repo is not None:
        if record["pr"] == 206:
            demand(git(repo, "rev-parse", record["run_head_sha"] + "^{tree}").decode().strip()
                   == trees[0], "wrong #206 PR head tree")
        for rev, tree in zip(revision_pair, trees):
            demand(git(repo, "rev-parse", rev + "^{tree}").decode().strip() == tree,
                   "CI or merged tree differs from its pin")
            demand(git(repo, "rev-parse", rev + ":" + wf["path"]).decode().strip()
                   == wf["git_blob_sha1"], "workflow blob differs")


def check_original_science_archive(key, row, entry, pr):
    batches = {
        ("science-plus", "ase"): (200, "public-v59-native-v68-derived-local-ci-loader"),
        ("engineering", "dask"): (201, "public-v59-native-v68-derived-dask-only-local-ci"),
        ("engineering", "control"): (203, "public-v59-ordinary-two-zip-project"),
        ("base", "optuna"): (204, "v68-derived-old-optuna-only-local-ci"),
    }
    expected_python_zip = ("b5f35e71fbd6c8284a66f80d9abf3e5a5d36a4e1ac8f550e2d36652411c395e1"
                           if pr == 204 else "7e70ecf12328a7f7026fee3695ececf596727f310254aef23573efcae9fb1ea3")
    demand(batches.get(key) == (pr, entry["mode"])
           and entry["primary_distribution"] == row["selected_legacy_distribution_versions"]
           and entry["native_wasm_sha256"] == "03ad477d68e5f332614cd18dd4441df701066f8087022bb28724051ffbf6a652"
           and entry["python_zip_sha256"] == expected_python_zip
           and entry["archive_scope"] == "local-disk-support-adapter"
           and entry["archive_identity_origin"] == "local_ci_not_sites"
           and entry["fresh_wasi_executions"] == 1 and entry["same_attempt_archive_reads"] == 2
           and entry["named_fd_tested"] is False and entry["missing_archive_refused"] is True
           and sha256(entry["stdout_sha256"]), "wrong original science CI execution or archive scope")
    if pr != 203:
        gate = entry["ci_readonly_loader"]
        demand(gate["baseline_v68_git_blob"] == "e53acaab2afee0e08755fb7eaad051e072429b76"
               and all(sha256(gate[k]) for k in ("derived_loader_sha256", "gate_sha256", "bootstrap_sha256"))
               and gate["readonly_open_passed"] is True and gate["write_and_readwrite_opens_denied"] is True,
               "scope must use the case-specific read-only CI loader")
    result, inputs = entry["result"], entry["original_inputs"]
    if pr == 200:
        demand(inputs == {"lattice_A": 3.6, "symbol": "Cu", "cubic": True} and entry["stdout_bytes"] == 117
               and [result[k] for k in ("atoms", "neighbors_per_atom", "max_force_ev_a")] == [4, 78, 0]
               and result["pbc"] == [True, True, True] and result["volume_a3"] == 46.656,
               "wrong original ASE cubic EMT certificate")
    elif pr == 201:
        demand(inputs == {"records": 100000, "requested_chunk": 8192, "dtype": "int64", "scheduler": "synchronous"}
               and entry["numpy"] == {"old_linux": "2.2.6", "wasi": "2.5.4"}
               and result == {"case": "dask", "chunks": 13, "dask": "2025.5.1", "numpy": "2.5.4",
                              "platform": "wasi", "records": 100000, "sum": 4999950000}
               and entry["ordinary_v59_dependency_route_proven"] is False,
               "wrong original Dask result or NumPy/transport scope")
    elif pr == 203:
        demand(inputs == {"numerator": [1], "denominator": [1, 1], "t_span": [0, 5], "points": 101}
               and result["points"] == 101 and result["final_value"] == "0.9932620530009145"
               and entry["profiled_calls"] == {"true_scipy_tf2ss": 1, "true_scipy_expm_3x3": 1,
                                               "native_matrix_exponential": 1}
               and entry["fitpack_dierckx_loaded"] is False and entry["negative_gain_wasi_tested"] is False
               and "ci_readonly_loader" not in entry and sha256(entry["scipy_tf2ss_source_sidecar_sha256"]),
               "wrong original Control response or dependency scope")
    elif pr == 204:
        demand(inputs == {"grid": [0, 1, 2, 3], "seed": 4, "trial_count": 4, "objective": "(x-2)^2"}
               and entry["input_scope"] == "unchanged_original_4.3.0_grid_sampler_no_new_candidate"
               and entry["original_rdb_profile"] == "same_deferred_unused_sqlite_import_only"
               and entry["prior_local_capture_same_stdout"] is True
               and result == {"argmin": 2, "expected_losses": [4, 1, 1, 0], "minimum": 0,
                              "optuna": "4.3.0", "trial_order": [0, 1, 3, 2]},
               "wrong fixed Optuna case or archive")


def github_ci_case_keys(ledger, repo):
    runs = ledger.get("github_ci_runs", {})
    for run_name, record in runs.items():
        demand((record["pr"] == 206) == (run_name == PYWT206_RUN), "wrong #206 run key")
        check_science_ci_anchor(record, repo)
    pywt206_joined = False
    joined = []
    for row in ledger["rows"]:
        for entry in row.get("github_ci_evidence", []):
            key = (row["profile"], row["case"])
            demand(entry["github_run"] in runs and entry["sites_calls"] == 0
                   and entry["physical_hosted_archive"] is False,
                   "CI evidence must not claim formal hosting")
            kind = entry["kind"]
            demand((kind == PYWT206_KIND) == (entry["github_run"] == PYWT206_RUN),
                   "wrong #206 evidence kind")
            infra = kind in {"local_wasi_file_behavior_component", "historical_local_failure_capture_rechecked"}
            demand(row["kind"] == ("historical_non_science_regression" if infra else "science"),
                   "infrastructure evidence cannot count as a scientific case")
            rev = runs[entry["github_run"]]["merged_main_commit"]
            for path, blob in entry["source_git_blobs"].items():
                check_file(repo, rev, {"path": path, "git_blob_sha1": blob})
            if entry["kind"] == "real_local_wasi_and_ci_disk_readback":
                demand(key == ("base", "numpy-scipy-pandas") and entry["mode"] == "public-v59-wasi-run"
                       and entry["storage_scope"] == "temporary_ci_runner_disk_archive_only"
                       and entry["local_wasi_executions"] == 1 and entry["independent_archive_read_processes"] == 2
                       and entry["historical_capture_recheck"]["local_wasi_executions"] == 0
                       and all(sha256(entry[k]) for k in ("project_id", "input_sha256", "stdout_sha256")),
                       "wrong local WASI or disk recovery scope")
            elif kind == "original_artifact_computation_and_ci_disk_readback":
                artifacts = {("base", "sympy"): (193, 147), ("engineering", "meshio"): (195, 955)}
                demand(key in artifacts
                       and (runs[entry["github_run"]]["pr"], entry["artifact_bytes"]) == artifacts[key]
                       and entry["mode"] == "public-v59-wasi"
                       and entry["archive_scope"] == "local-disk-support-adapter"
                       and entry["fresh_wasi_executions"] == 1 and entry["same_attempt_archive_reads"] == 2
                       and entry["named_fd_tested"] is False and entry["missing_archive_refused"] is True
                       and sha256(entry["input_sha256"]) and sha256(entry["artifact_sha256"]),
                       "wrong original artifact execution or disk recovery scope")
                if key == ("base", "sympy"):
                    demand(entry["independent_result"] == [1, 3], "wrong independent integral")
                else:
                    demand([entry[k] for k in ("arrays", "values", "vertices", "triangles", "temperature_sum")]
                           == [5, 17, 3, 1, 6] and oid(entry["meshio_source_commit"])
                           and sha256(entry["profile_sha256"]), "wrong original VTU certificate")
            elif kind == "original_fem_computation_and_ci_disk_readback":
                cases = {("engineering", "poisson-fem"): 196, ("engineering", "portable-fem"): 197}
                demand(key in cases and runs[entry["github_run"]]["pr"] == cases[key]
                       and entry["mode"] == "public-v59-wasi" and entry["runtime"] == "reconstructed-public-v59"
                       and entry["fresh_wasi_executions"] == 1 and entry["same_attempt_archive_reads"] == 2
                       and entry["archive_scope"] == "local-disk-support-adapter" and entry["named_fd_tested"] is False
                       and entry["archive_identity_origin"] == "synthetic_mode_specific_local_disk_not_sites"
                       and sha256(entry["scikit_fem_profile_sha256"]) and sha256(entry["stdout_sha256"]),
                       "wrong fresh FEM execution or local archive scope")
                if key == ("engineering", "poisson-fem"):
                    demand(entry["dofs"] == [81, 289, 1089] and entry["independent_checked_points"] == 9
                           and entry["independent_checked_ratios"] == 2, "wrong three-grid Poisson oracle")
                else:
                    historical = entry["historical_v35_capture"]
                    demand(entry["original_config"] == {"refinement": 3, "amplitude": 2}
                           and [entry[k] for k in ("points", "triangles", "free_dofs")] == [81, 128, 49]
                           and sha256(entry["vtu_sha256"])
                           and entry["payload_scope"] == "one_stdout_record_with_metrics_and_compressed_vtu_not_named_outputs",
                           "wrong portable FEM oracle or output scope")
                    demand(historical["readback_mode"] == "published-wasi-readback"
                           and historical["fresh_wasi_executions_if_selected"] == 0
                           and historical["was_selected_in_this_ci_run"] is False
                           and historical["capture_stdout_sha256"] == entry["stdout_sha256"]
                           and historical["local_synthetic_archive_ids"] != entry["local_synthetic_archive_ids"],
                           "v35 capture cannot stand in for fresh execution")
            elif kind == "original_case_wasi_and_ci_disk_readback":
                check_original_science_archive(key, row, entry, runs[entry["github_run"]]["pr"])
                if runs[entry["github_run"]]["pr"] == 203:
                    tested = runs[entry["github_run"]]["tested_commit"]
                    for path, blob in entry["source_git_blobs"].items():
                        check_file(repo, tested, {"path": path, "git_blob_sha1": blob})
            elif kind == PYWT206_KIND:
                demand(key == ("base", "wavelets") and not pywt206_joined
                       and evidence_pin(entry) == PYWT206_EVIDENCE_PIN,
                       "wrong #206 original wavelets result or duplicate join")
                pywt206_joined = True
            elif kind == "local_wasi_file_behavior_component":
                cases = {("base", "namespace-readonly-input"): "dataset-readonly-selected-range",
                         ("base", "scratch-isolated"): "input-snapshot-per-run"}
                demand(key in cases and entry["ci_case"] == cases[key]
                       and runs[entry["github_run"]]["pr"] == 194
                       and entry["storage_scope"] == "in-process-memory-bucket"
                       and entry["local_wasi_executions"] == 1 and entry["guest_instances_in_batch"] == 2
                       and entry["stop_observed"] is True and entry["exit_code"] == 0
                       and entry["lx_retained_result_reads"] == 0
                       and entry["legacy_linux_full_case_proven"] is False
                       and bool(entry["unverified_legacy_conditions"]),
                       "wrong bounded file behavior scope")
            elif kind == "historical_local_failure_capture_rechecked":
                demand(key == ("base", "expected-failure") and runs[entry["github_run"]]["pr"] == 194
                       and entry["storage_scope"] == "saved-capture-with-simulated-retention"
                       and entry["new_wasi_executions"] == 0 and entry["stopped_exit_code"] == 1
                       and entry["stopped_exception"] == "ValueError: fixed expected failure"
                       and entry["read_after_simulated_expiry_in_capture"] is True,
                       "wrong saved expected-failure scope")
            else:
                demand(kind == "saved_native_linux_outputs_rechecked"
                       and key == ("engineering", "control")
                       and entry["ci_new_control_executions"] == entry["ci_new_wasi_executions"]
                       == entry["lx_retained_result_reads"] == 0
                       and entry["total_response_points"] == sum(entry["saved_cases_points"].values()),
                       "wrong saved Linux verification scope")
            joined.append(key)
    demand(pywt206_joined == (PYWT206_RUN in runs), "missing #206 wavelets join")
    return len(set(joined))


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
            "admitted_current_v71_hosted_cases":total_hosted,"github_ci_evidence_rows":github_ci_case_keys(value, repo),"optional_local_git_resolved":repo is not None,
            "jobs_started":0}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("ledger", type=Path)
    ap.add_argument("--repo", type=Path)
    args = ap.parse_args()
    print(json.dumps(check(load(args.ledger.read_text()), args.repo), sort_keys=True))
