#!/usr/bin/env python3
"""Version-aware legacy LX checklist validator. No guest, network, or live Site access."""
import argparse
import hashlib
import json
from pathlib import Path

PREVIOUS_SHA256 = "710f6c5e15eb689d11b3e7f5637bae1dd8b0c19af1cfbb02967dfdf85a583ce3"
LEDGER_SHA256 = "0858222a6a6aabff2eeb39b14d7fbebd2f763b93cf952fe665a6944ae7a49e13"
HISTORICAL = {"base/numpy-scipy-pandas", "base/sympy", "science-plus/ase", "engineering/poisson-fem"}
REQUIRED = {"original_fixture", "original_material", "migration_link", "local_original",
            "independent_result", "durable_and_github", "current_v72_site_execution",
            "current_v72_same_id_independent_read"}
VERIFIED = {"verified_scoped", "reported_verified_scoped"}
FORBIDDEN = ("/workspace/", "/agent_notes/", "libfile_", "file_000000", "siwc_bypass",
             "appgprj_", "appgver_", "appgdep_", "Bearer ")
STATE_LABEL = {"verified_reference":"Reference","verified_scoped":"Verified scoped",
               "reported_verified_scoped":"Reported verified","reported_scoped":"Reported scoped",
               "partial":"Partial","blocked":"Blocked","unknown":"Unknown","measured_failed":"Measured failed"}
def require(value, reason):
    if not value:
        raise ValueError(reason)
def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result
def reject_constant(value):
    raise ValueError("nonfinite JSON constant")
def read_json(path, expected=None, cap=262144):
    with Path(path).open("rb") as fd:
        raw = fd.read(cap + 1)
    require(len(raw) <= cap, "JSON input exceeds cap")
    if expected is not None:
        require(hashlib.sha256(raw).hexdigest() == expected, "pinned input digest mismatch")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique, parse_constant=reject_constant)
def read_human(path):
    with Path(path).open("rb") as fd:
        raw = fd.read(65537)
    require(len(raw) <= 65536, "human input exceeds cap")
    return raw.decode("utf-8")
def state_gate(gate, states, additional=()):
    require(type(gate) is dict and set(gate) == {"state", "scope", *additional}, "gate shape")
    require(gate["state"] in states and type(gate["scope"]) is str and bool(gate["scope"].strip()), "gate state/scope")
def tristate(x):
    return x is None or type(x) is bool
LOCAL_CASES = {"base/cvxpy-osqp":"prior_archived_original_pass","base/highs":"prior_archived_original_pass","base/wavelets":"original_assertion_pass","base/scikit-image":"prior_archived_original_pass","science-plus/shapely-pyproj":"prior_reported_original_pass","engineering/gmpy2":"semantic_new_wrapper_pass","engineering/statsmodels":"prior_reported_original_pass","engineering/portable-fem":"original_numerical_science_pass"}
LOCAL_STAGE_RESULTS = {"base/cvxpy-osqp":[["prior_reported_local_guest","numerical_pass"]],"base/wavelets":[["local_guest","science_hold"],["local_guest","assertion_pass"]],"engineering/gmpy2":[["local_guest","semantic_pass"]],"engineering/statsmodels":[["prior_reported_local_guest","numerical_pass"]],"engineering/portable-fem":[["preflight_protocol","not_run"],["local_guest","candidate_only"],["same_result_observer","science_hold"],["same_result_observer","numerical_pass"]],"base/highs":[["prior_reported_local_guest","numerical_pass"]],"base/scikit-image":[["prior_reported_local_guest","numerical_pass"]],"science-plus/shapely-pyproj":[["prior_reported_local_guest","numerical_pass"]]}
LOCAL_CLASS = {
    "original_assertion_pass": ("same_attempt_independent", "assertion_pass", "assertion_marker_only", "Original assertion PASS"),
    "semantic_new_wrapper_pass": ("same_attempt_independent", "semantic_pass", "same_attempt_independent_numeric", "New-wrapper semantic PASS"),
    "original_numerical_science_pass": ("same_attempt_independent", "numerical_pass", "same_attempt_independent_numeric", "Original numerical science PASS"),
    "prior_reported_original_pass": ("prior_owner_index_reported_independent", "numerical_pass", "prior_owner_index_reports_independent_numeric", "Prior independently reported original PASS"),
    "prior_archived_original_pass": ("prior_archive_selected_projection_independent", "numerical_pass", "archived_receipt_fields_independently_projected", "Prior archived original PASS"),
}
LOCAL_ORIGIN_LABEL = {
    "same_attempt_independent": "same-attempt independent local evidence",
    "prior_owner_index_reported_independent": "pre-existing owner index reports independent local evidence; no new execution",
    "prior_archive_selected_projection_independent": "prior archived receipt and current independent selected projection; historical reviewer unknown; no new execution",
}
LOCAL_ATTEMPT_STAGES = {"local_guest", "preflight_protocol", "same_result_observer", "prior_reported_local_guest"}
def local_line(ident, e):
    return "- Local evidence `" + ident + "`: **" + LOCAL_CLASS[e["classification"]][3] + "** (" + LOCAL_ORIGIN_LABEL[e["origin"]] + "); " + e["scope"]
def check_local_evidence(ident, e):
    require(type(e) is dict and set(e) == {"classification","origin","historical_submitted_wrapper_identity","numeric_evidence_scope","scope","attempts"}, "local evidence shape")
    require(e["classification"] == LOCAL_CASES[ident] and e["classification"] in LOCAL_CLASS, "local classification")
    origin, result, numeric, _ = LOCAL_CLASS[e["classification"]]
    require(e["origin"] == origin, "local evidence origin")
    require(type(e["numeric_evidence_scope"]) is str and e["numeric_evidence_scope"] == numeric, "local numerical evidence")
    require(e["historical_submitted_wrapper_identity"] is (False if e["classification"]=="semantic_new_wrapper_pass" else None), "local wrapper identity")
    require(type(e["scope"]) is str and bool(e["scope"].strip()), "local evidence scope")
    attempts=e["attempts"]
    require(type(attempts) is list and 1<=len(attempts)<=16, "local attempt history")
    for a in attempts:
        require(type(a) is dict and set(a)=={"stage","receipt_start_observed","independent_fixed_branch_excludes_start","result","scope"}, "local attempt shape")
        stage=a["stage"];start=a["receipt_start_observed"];excluded=a["independent_fixed_branch_excludes_start"]
        require(stage in LOCAL_ATTEMPT_STAGES and tristate(start) and type(excluded) is bool and type(a["scope"]) is str and bool(a["scope"].strip()), "local attempt types")
        if stage=="preflight_protocol":
            require(start is None and excluded is True and a["result"]=="not_run", "local fixed preflight exclusion")
        elif stage=="same_result_observer":
            require(start is None and excluded is False and a["result"] in {"science_hold","numerical_pass"}, "local observer was not a guest")
        elif stage=="prior_reported_local_guest":
            require(start is (None if ident=="science-plus/shapely-pyproj" else True) and excluded is False and a["result"]=="numerical_pass", "local prior guest evidence")
        else:
            require(start is True and excluded is False and a["result"] in {"science_hold","candidate_only","assertion_pass","semantic_pass","numerical_pass"}, "local actual guest evidence")
    stages=[a["stage"] for a in attempts]
    if origin in {"prior_owner_index_reported_independent","prior_archive_selected_projection_independent"}:
        require(stages==["prior_reported_local_guest"], "local prior evidence is not a new guest")
    else:
        require("local_guest" in stages and "prior_reported_local_guest" not in stages, "local actual evidence")
    require([[a["stage"],a["result"]] for a in attempts]==LOCAL_STAGE_RESULTS[ident], "local exact stage history")
    require(attempts[-1]["result"]==result, "local final disposition")
    return local_line(ident,e)
HISTORICAL_LINUX_EXPECTED = {
    "classification":"exact_historical_linux_submitted_source",
    "fixture_bytes":272,
    "fixture_sha256":"92a8e63e4018a46b8a2f2b5202a5d2d82b058525f0133df8a2e4401cbba9ca4b",
    "submitted_source_bytes":313,
    "submitted_source_sha256":"64626b2d80bf0e58f86a9eea9a154208ac105127034789e5ef7b81ebcc532985",
    "source_terminal_digest_match":True,
    "exit":0,"stop_observed":True,"answer_bytes":6,
    "answer_sha256":"284d1e8c4918248233df17642bbb940c001e1fa856c18aab86ba6dbe7813eb13",
    "fresh_readonly_reopen_in_source":True,
    "prior_writer_explicit_close_in_source":False,
    "historical_wasm_submitted_source_bound":None,
    "current_wasm_compile_measured":None,
    "new_local_wasm_guest_this_snapshot":False,
}
def check_historical_linux(row):
    require(row["id"]=="science-plus/zarr","historical Linux case")
    e=row["historical_linux_evidence"]
    require(type(e) is dict and set(e)==set(HISTORICAL_LINUX_EXPECTED)|{"scope"},"historical Linux evidence shape")
    for key,value in HISTORICAL_LINUX_EXPECTED.items():
        require(type(e[key]) is type(value) and e[key]==value,"historical Linux evidence field: "+key)
    require(type(e["scope"]) is str and bool(e["scope"].strip()),"historical Linux scope")
    require(all(row["gates"][key]["state"]=="partial" for key in ("migration_link","local_original","independent_result")) and "local_evidence" not in row,"historical Linux is not Wasm acceptance")
    return "- Historical Linux reference \x60science-plus/zarr\x60: **Exact submitted source** (313 bytes, terminal digest match); "+e["scope"]
def validate(ledger, previous, doc, human):
    require(previous.get("schema") == "lx.original38.stage-checklist/v1", "previous schema")
    require(doc.get("schema") == "lx.original38.stage-checklist/v2", "current schema")
    require(type(doc.get("snapshot_version")) is int and doc["snapshot_version"]==6, "snapshot version")
    require(doc.get("snapshot_parent_commit")=="7bd3415553a49d51bcb2e04492b07e2a79b720c6", "snapshot parent")
    require(doc["active_site_version"] == 73 and type(doc["active_site_version"]) is int, "active version")
    require(doc["states"] == previous["states"], "state vocabulary changed")
    states = set(doc["states"])
    require(doc["baseline"]["checklist_parent_commit"] == "35c129663780f0fc5651c833df0fa5f65f554082", "checklist parent")
    require({k:v for k,v in doc["baseline"].items() if k != "checklist_parent_commit"} == {k:v for k,v in previous["baseline"].items() if k != "checklist_parent_commit"}, "legacy baseline changed")
    rel = doc["current_site_release"]
    require(type(rel) is dict and set(rel) == {"version","previous_version","state","scope"}, "release shape")
    require(type(rel["version"]) is int and rel["version"] == 73 and type(rel["previous_version"]) is int and rel["previous_version"] == 72, "release version")
    state_gate({k:rel[k] for k in ("state","scope")}, states)
    src_rows=ledger["rows"]
    require(all(r["current_v71_hosted_evidence"] is None for r in src_rows), "legacy evidence mutated")
    old={r["profile"]+"/"+r["case"]:r for r in src_rows if r["kind"]=="science"}
    ctl={r["profile"]+"/"+r["case"] for r in src_rows if r["kind"]!="science"}
    rows=doc["rows"];prior={r["id"]:r for r in previous["rows"]}
    require(len(rows)==len(old)==len(prior)==38 and len(ctl)==3, "science/control counts")
    require(len({r["id"] for r in rows})==38 and {r["id"] for r in rows}==set(old)==set(prior), "science roster")
    require([r["id"] for r in rows]==[r["id"] for r in previous["rows"]], "science order")
    require(doc["controls"]==previous["controls"] and {r["id"] for r in doc["controls"]}==ctl and not (ctl&set(old)), "control roster")
    human_rows=[[c.strip() for c in line.strip().strip("|").split("|")] for line in human.splitlines() if line.startswith("| `")]
    require(len(human_rows)==38 and all(len(c)==11 for c in human_rows),"human table shape")
    require([c[0] for c in human_rows]==["`"+r["id"]+"`" for r in rows], "human roster")
    require({r["id"] for r in rows if "local_evidence" in r}==set(LOCAL_CASES), "local evidence roster")
    local_lines=[check_local_evidence(r["id"],r["local_evidence"]) for r in rows if "local_evidence" in r]
    require({r["id"] for r in rows if "historical_linux_evidence" in r}=={"science-plus/zarr"},"historical Linux reference roster")
    historical_linux_line=check_historical_linux(next(r for r in rows if r["id"]=="science-plus/zarr"))
    historical=set();admitted=[];deployed=[];blocked=[]
    for r,cells in zip(rows,human_rows):
        ident=r["id"];src=old[ident];pr=prior[ident]
        for k in ("legacy_fixture","legacy_terminal","selected_legacy_distribution_versions"):
            require(r[k]==src[k]==pr[k], "legacy case metadata changed")
        require(r["historical_formal"]==pr["historical_formal"], "historical evidence changed")
        if r["historical_formal"]:
            historical.add(ident)
            h=r["historical_formal"]
            require(h["state"]=="reported_historical_pass" and h["job_id"] is None and h["result_sha256"] is None and h["current_v72_reverified"] is False, "historical receipt")
        require(set(r["gates"])==REQUIRED, "legacy gate roster")
        for name,gate in r["gates"].items():
            if name=="durable_and_github":
                require(set(gate)==set(pr["gates"][name]),"durable gate roster")
                for field in gate.values():state_gate(field,states)
            else:state_gate(gate,states)
        for k in ("current_v72_site_execution","current_v72_same_id_independent_read"):
            require(r["gates"][k]==pr["gates"][k], "v72 evidence changed")
        require(type(r["next"]) is str and bool(r["next"].strip()) and type(r["public_evidence"]) is dict,"next/evidence")
        for att in r.get("attempt_history",[]):
            require(att["state"]=="measured_failed" and type(att["scope"]) is str and bool(att["scope"].strip()),"historical failed-attempt evidence")
        cur=r["current_site"]
        require(type(cur) is dict and set(cur)=={"version","deployment","actual_original","independent_same_id"} and type(cur["version"]) is int and cur["version"]==rel["version"],"case version/shape")
        dep=cur["deployment"];act=cur["actual_original"];read=cur["independent_same_id"]
        state_gate(dep,states);state_gate(act,states,("started","science_pass"));state_gate(read,states,("same_id_verified",))
        g=r["gates"]
        want=["`"+ident+"`",str(r["legacy_fixture"]["line"])]
        want += [STATE_LABEL[g[k]["state"]] for k in ("original_material","migration_link","local_original","independent_result")]
        want += [STATE_LABEL[g["durable_and_github"]["owner_private_material"]["state"]]]
        want += [STATE_LABEL[x["state"]] for x in (dep,act,read)]
        want += ["Reported PASS" if r["historical_formal"] else "—"]
        require(cells==want,"human table cell contradicts machine")
        require(all(tristate(x) for x in (act["started"],act["science_pass"],read["same_id_verified"])),"tri-state type")
        start=act["started"];science=act["science_pass"];same=read["same_id_verified"]
        if dep["state"] in VERIFIED:
            require(rel["state"] in VERIFIED,"case deployed without release evidence");deployed.append(ident)
        if act["state"]=="unknown":require(start is None and science is None,"unknown original inferred")
        if act["state"]=="blocked":
            require(start is not True and science is None,"blocked prestart contradiction");blocked.append(ident)
        if start is not True:require(science is None,"science without an actual start")
        if start is True:require(dep["state"] in VERIFIED,"actual start without deployed case")
        if act["state"]=="measured_failed":require(start is True and science is False,"measured failure without run")
        if science is True:require(start is True and act["state"] in VERIFIED,"science PASS without actual evidence")
        if act["state"] in VERIFIED:require(start is True and type(science) is bool,"verified original lacks terminal outcome")
        if read["state"]=="unknown":require(same is None,"unknown read inferred")
        if same is True:require(science is True and read["state"] in VERIFIED,"same-ID read without science evidence")
        if read["state"] in VERIFIED:require(type(same) is bool,"verified read lacks outcome")
        if start is True and science is True and same is True:
            require(dep["state"] in VERIFIED and act["state"] in VERIFIED and read["state"] in VERIFIED,"formal evidence incomplete")
            admitted.append(ident)
    require(historical==HISTORICAL,"historical reported case roster")
    tally=doc["formal_tally"];old_tally=previous["formal_tally"]
    require({k:v for k,v in tally.items() if k not in ("current_v73_admitted_passes","current_v73_scope")}==old_tally,"historic tally altered")
    require(tally["science_denominator"]==38 and tally["non_science_controls"]==3 and tally["historical_owner_reported_passes"]==4 and tally["current_v72_admitted_passes"]==0,"historic tally counts")
    require(type(tally["current_v73_admitted_passes"]) is int and tally["current_v73_admitted_passes"]==len(admitted),"current formal tally not computed from evidence")
    require(type(tally["current_v73_scope"]) is str and bool(tally["current_v73_scope"].strip()),"current tally scope")
    lines=human.splitlines()
    require(sum(line.startswith("- Scientific denominator: ") for line in lines)==1 and "- Scientific denominator: **38**; separate non-science controls: **3**." in lines,"human denominator summary")
    historic=[line for line in lines if line.startswith("- Historical owner-reported formal PASS: ")]
    current=[line for line in lines if line.startswith("- Current v73 admitted formal PASS: ")]
    require(len(historic)==1 and historic[0].startswith("- Historical owner-reported formal PASS: **4/38 (10.53%)**;"),"human historical summary")
    require(len(current)==1 and current[0].startswith("- Current v73 admitted formal PASS: **"+str(len(admitted))+"/38**."),"human current summary")
    require("# LX original 38-case stage checklist (v6)" in lines, "human snapshot heading")
    require([line for line in lines if line.startswith("- Local evidence `")]==local_lines, "human local evidence contradiction")
    require([line for line in lines if line.startswith("- Historical Linux reference `")]==[historical_linux_line], "human historical Linux evidence contradiction")
    encoded=json.dumps(doc,ensure_ascii=False)
    require(not any(x in encoded or x in human for x in FORBIDDEN),"private marker")
    return {"science":38,"controls":3,"historical_reported":4,"v72_admitted":0,"active_version":73,"v73_admitted":len(admitted),"deployed_cases":len(deployed),"blocked_cases":len(blocked),"admitted_ids":admitted,"scope":"document consistency only; not independent provider/guest evidence"}
def load_context(args):
    return (read_json(args.ledger, LEDGER_SHA256),read_json(args.previous, PREVIOUS_SHA256),read_json(args.checklist),read_human(args.human))
def arguments():
    p=argparse.ArgumentParser(description=__doc__)
    root=Path(__file__).resolve().parent
    p.add_argument("--ledger",default=root/"legacy_execution_ledger.json");p.add_argument("--previous",default=root/"stage-checklist.v3.json")
    p.add_argument("--checklist",default=root/"stage-checklist.json");p.add_argument("--human",default=root/"STAGE-CHECKLIST.md")
    return p.parse_args()
if __name__=="__main__":
    print(json.dumps(validate(*load_context(arguments())),sort_keys=True,separators=(",",":")))
