#!/usr/bin/env python3
"""Actual V10 document smoke and synthetic mutation tests, no guest/network."""
import copy
import importlib.util
import json
import sys
from pathlib import Path
here=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("stage_validator",here/"validate_stage_checklist.py")
v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
ledger,prior,doc,human=v.load_context(v.arguments())
result=v.validate(ledger,prior,doc,human)
assert result["science"]==38 and result["controls"]==3 and result["historical_reported"]==4 and result["v73_admitted"]==6 and result["deployed_cases"]==8 and result["blocked_cases"]==2
assert result["admitted_ids"]==["base/numpy-scipy-pandas","base/sympy","science-plus/ase","engineering/poisson-fem","engineering/meshio","engineering/portable-fem"]
def row(d, ident="engineering/python-flint"):
    return next(r for r in d["rows"] if r["id"]==ident)
def c(d):return row(d)["current_site"]
def sync_table(d, text):
    rows={r["id"]:r for r in d["rows"]}
    out=[]
    for line in text.splitlines():
        if line.startswith("| `"):
            ident=line.split("`",2)[1]
            if ident in rows:
                r=rows[ident];g=r["gates"];cur=r["current_site"]
                cols=["`"+ident+"`",str(r["legacy_fixture"]["line"])]
                cols += [v.STATE_LABEL[g[k]["state"]] for k in ("original_material","migration_link","local_original","independent_result")]
                cols += [v.STATE_LABEL[g["durable_and_github"]["owner_private_material"]["state"]]]
                cols += [v.STATE_LABEL[cur[k]["state"]] for k in ("deployment","actual_original","independent_same_id")]
                cols += ["Reported PASS" if r["historical_formal"] else "—"]
                line="| "+" | ".join(cols)+" |"
        out.append(line)
    return "\n".join(out)+"\n"
def reject(name, mutate, expected):
    x=copy.deepcopy(doc);mutate(x)
    h=sync_table(x,human)
    try:v.validate(ledger,prior,x,h)
    except ValueError as e:
        assert expected in str(e),(name,str(e))
        return name
    raise AssertionError("accepted invalid "+name)
cases=[
 ("wrong current version",lambda d:c(d).__setitem__("version",72),"case version/shape"),
 ("duplicate science id",lambda d:d["rows"][1].__setitem__("id",d["rows"][0]["id"]),"science roster"),
 ("fabricated current count",lambda d:d["formal_tally"].__setitem__("current_v73_admitted_passes",3),"current formal tally"),
 ("historical four as current",lambda d:d["formal_tally"].__setitem__("current_v73_admitted_passes",4),"current formal tally"),
 ("v10 actual scope fabricated",lambda d:row(d,"engineering/meshio")["current_site"]["actual_original"].__setitem__("scope","Strict legacy and full filesystem parity"),"v10 exact current evidence"),
  ("v10 read scope fabricated",lambda d:row(d,"engineering/portable-fem")["current_site"]["independent_same_id"].__setitem__("scope","Archive-only retrieval after TTL certified"),"v10 exact current evidence"),
  ("historic tally changed",lambda d:d["formal_tally"].__setitem__("historical_owner_reported_passes",3),"historic tally"),
 ("v72 gate mutated",lambda d:row(d)["gates"]["current_v72_site_execution"].__setitem__("scope","changed"),"v72 evidence changed"),
 ("blocked prestart but started",lambda d:c(d)["actual_original"].__setitem__("started",True),"blocked prestart contradiction"),
 ("unknown start with science",lambda d:row(d,"base/wavelets")["current_site"]["actual_original"].__setitem__("science_pass",True),"unknown original inferred"),
 ("science pass without start",lambda d:c(d)["actual_original"].update(state="partial",science_pass=True),"science without an actual start"),
 ("same id true without science",lambda d:c(d)["independent_same_id"].update(state="reported_verified_scoped",same_id_verified=True),"same-ID read without science"),
 ("unknown independent inferred",lambda d:c(d)["independent_same_id"].__setitem__("same_id_verified",True),"unknown read inferred"),
 ("boolean replaced by int",lambda d:c(d)["actual_original"].__setitem__("started",0),"tri-state type"),
 ("started without deployed case",lambda d:row(d,"base/wavelets")["current_site"]["actual_original"].update(state="partial",started=True),"actual start without deployed case"),
 ("wrong legacy fixture",lambda d:row(d)["legacy_fixture"].__setitem__("line",999),"legacy case metadata changed"),
 ("private marker",lambda d:row(d).__setitem__("next","/workspace/secret"),"private marker"),
 ("control removed",lambda d:d["controls"].pop(),"control roster"),
 ("release not verified",lambda d:d["current_site_release"].__setitem__("state","unknown"),"case deployed without release evidence"),
 ("provider ID marker",lambda d:row(d).__setitem__("next","appgprj_synthetic_only"),"private marker"),
    ("local classifier forged",lambda d:row(d,"base/wavelets")["local_evidence"].__setitem__("classification","original_numerical_science_pass"),"local classification"),
    ("assertion numeric result fabricated",lambda d:row(d,"base/wavelets")["local_evidence"].__setitem__("numeric_evidence_scope","same_attempt_independent_numeric"),"local numerical evidence"),
    ("semantic wrapper identity fabricated",lambda d:row(d,"engineering/gmpy2")["local_evidence"].__setitem__("historical_submitted_wrapper_identity",True),"local wrapper identity"),
    ("preflight null upgraded to measured start",lambda d:row(d,"engineering/portable-fem")["local_evidence"]["attempts"][0].__setitem__("receipt_start_observed",True),"local fixed preflight exclusion"),
    ("preflight branch proof removed",lambda d:row(d,"engineering/portable-fem")["local_evidence"]["attempts"][0].__setitem__("independent_fixed_branch_excludes_start",False),"local fixed preflight exclusion"),
    ("observer counted as guest",lambda d:row(d,"engineering/portable-fem")["local_evidence"]["attempts"][-1].__setitem__("receipt_start_observed",True),"local observer was not a guest"),
    ("prior metadata relabelled new evidence",lambda d:row(d,"engineering/statsmodels")["local_evidence"].__setitem__("origin","same_attempt_independent"),"local evidence origin"),
    ("missing local attempt history",lambda d:row(d,"base/wavelets")["local_evidence"].__setitem__("attempts",[]),"local attempt history"),
    ("missing local evidence case",lambda d:row(d,"engineering/gmpy2").pop("local_evidence"),"local evidence roster"),
    ("unscoped extra local evidence case",lambda d:row(d,"engineering/control").__setitem__("local_evidence",copy.deepcopy(row(d,"base/wavelets")["local_evidence"])),"local evidence roster"),
    ("wrong snapshot parent",lambda d:d.__setitem__("snapshot_parent_commit","0"*40),"snapshot parent"),
    ("archived reviewer invented",lambda d:row(d,"base/cvxpy-osqp")["local_evidence"].__setitem__("origin","same_attempt_independent"),"local evidence origin"),
    ("protocol history removed",lambda d:row(d,"engineering/portable-fem")["local_evidence"]["attempts"].pop(0),"local exact stage history"),
    ("highs prior archive relabelled new guest",lambda d:row(d,"base/highs")["local_evidence"].__setitem__("origin","same_attempt_independent"),"local evidence origin"),
    ("geo prior index relabelled selected archive",lambda d:row(d,"science-plus/shapely-pyproj")["local_evidence"].__setitem__("classification","prior_archived_original_pass"),"local classification"),
    ("geo unknown receipt start fabricated true",lambda d:row(d,"science-plus/shapely-pyproj")["local_evidence"]["attempts"][0].__setitem__("receipt_start_observed",True),"local prior guest evidence"),
    ("geo unknown receipt start fabricated false",lambda d:row(d,"science-plus/shapely-pyproj")["local_evidence"]["attempts"][0].__setitem__("receipt_start_observed",False),"local prior guest evidence"),
    ("scikit prior archive removed",lambda d:row(d,"base/scikit-image").pop("local_evidence"),"local evidence roster"),
    ("historical Linux source digest fabricated",lambda d:row(d,"science-plus/zarr")["historical_linux_evidence"].__setitem__("submitted_source_sha256","0"*64),"historical Linux evidence field: submitted_source_sha256"),
    ("historical Wasm source binding fabricated",lambda d:row(d,"science-plus/zarr")["historical_linux_evidence"].__setitem__("historical_wasm_submitted_source_bound",True),"historical Linux evidence field: historical_wasm_submitted_source_bound"),
    ("historical writer close fabricated",lambda d:row(d,"science-plus/zarr")["historical_linux_evidence"].__setitem__("prior_writer_explicit_close_in_source",True),"historical Linux evidence field: prior_writer_explicit_close_in_source"),
    ("current compile evidence omitted",lambda d:row(d,"science-plus/zarr")["historical_linux_evidence"].__setitem__("current_wasm_compile_measured",None),"historical Linux evidence field: current_wasm_compile_measured"),
    ("current guest evidence removed",lambda d:row(d,"science-plus/zarr")["historical_linux_evidence"].__setitem__("new_local_wasm_guest_this_snapshot",False),"historical Linux evidence field: new_local_wasm_guest_this_snapshot"),
    ("historical Linux reference removed",lambda d:row(d,"science-plus/zarr").pop("historical_linux_evidence"),"historical Linux reference roster"),
    ("historical Linux reference copied other case",lambda d:row(d,"base/scikit-image").__setitem__("historical_linux_evidence",copy.deepcopy(row(d,"science-plus/zarr")["historical_linux_evidence"])),"historical Linux reference roster"),
    ("historical Linux alone promoted to local Wasm PASS",lambda d:row(d,"science-plus/zarr").pop("local_semantic_summary"),"local semantic summary roster"),
    ("historical fixture byte count bool",lambda d:row(d,"science-plus/zarr")["historical_linux_evidence"].__setitem__("fixture_bytes",True),"historical Linux evidence field: fixture_bytes"),

    ("misplaced local semantic summary",lambda d:row(d,"base/wavelets").__setitem__("local_semantic_summary",copy.deepcopy(row(d,"science-plus/zarr")["local_semantic_summary"])),"local semantic summary roster"),
    ("local guest nonzero return forged",lambda d:row(d,"science-plus/zarr")["local_semantic_summary"].__setitem__("guest_return_code",1),"local semantic summary exact evidence"),
    ("local return bool instead of int",lambda d:row(d,"science-plus/zarr")["local_semantic_summary"].__setitem__("guest_return_code",False),"local semantic summary exact evidence"),
    ("local expected count fabricated",lambda d:row(d,"science-plus/zarr")["local_semantic_summary"].__setitem__("expected_values_agree",11),"local semantic summary exact evidence"),
    ("local reopen omitted",lambda d:row(d,"science-plus/zarr")["local_semantic_summary"].__setitem__("fresh_read_only_reopen",False),"local semantic summary exact evidence"),
    ("local same-result verification omitted",lambda d:row(d,"science-plus/zarr")["local_semantic_summary"].__setitem__("same_result_independent",False),"local semantic summary exact evidence"),
    ("local guest replay fabricated",lambda d:row(d,"science-plus/zarr")["local_semantic_summary"].__setitem__("guest_replay",True),"local semantic summary exact evidence"),
    ("local historical Wasm identity fabricated",lambda d:row(d,"science-plus/zarr")["local_semantic_summary"].__setitem__("historical_wasm_submitted_source_bound",True),"local semantic summary exact evidence"),
    ("local formal Site invented",lambda d:row(d,"science-plus/zarr")["local_semantic_summary"].__setitem__("formal_site",True),"local semantic summary exact evidence"),
    ("local private raw row field added",lambda d:row(d,"science-plus/zarr").__setitem__("private_raw","synthetic"),"local semantic row exact keys"),
    ("local private owner scope fabricated",lambda d:row(d,"science-plus/zarr")["gates"]["durable_and_github"]["owner_private_material"].__setitem__("scope","new raw archive posted"),"local semantic owner/private unchanged"),
    ("local private reference fabricated",lambda d:row(d,"science-plus/zarr")["public_evidence"].__setitem__("additional_public_reference","new private reference"),"local semantic owner/private unchanged"),
    ("local summary private trace field added",lambda d:row(d,"science-plus/zarr")["local_semantic_summary"].__setitem__("private_trace","synthetic"),"local semantic summary exact evidence"),
    ("local scoped gate altered",lambda d:row(d,"science-plus/zarr")["gates"]["local_original"].__setitem__("state","partial"),"local semantic summary gate"),
    ("local public scope raw publication",lambda d:row(d,"science-plus/zarr")["gates"]["durable_and_github"]["public_evidence"].__setitem__("scope","raw receipt published"),"local semantic public scope"),
    ("local Site current gate fabricated",lambda d:row(d,"science-plus/zarr")["current_site"]["actual_original"].update(state="reported_verified_scoped",started=True,science_pass=True),"local semantic summary not formal Site"),
    ("local next guest replay request",lambda d:row(d,"science-plus/zarr").__setitem__("next","Run guest again"),"local semantic next scope"),
    ("missing port build evidence",lambda d:row(d,"base/xgboost").pop("port_build_evidence"),"port build evidence roster"),
    ("misplaced port build evidence",lambda d:row(d,"base/sklearn").__setitem__("port_build_evidence",copy.deepcopy(row(d,"base/lightgbm")["port_build_evidence"])),"port build evidence roster"),
    ("fabricated object digest",lambda d:row(d,"base/xgboost")["port_build_evidence"]["object"].__setitem__("sha256","0"*64),"port build exact evidence"),
    ("compiled object promoted to provider link",lambda d:row(d,"base/lightgbm")["port_build_evidence"].__setitem__("provider_link",True),"port build exact evidence"),
    ("compiled object promoted to guest",lambda d:row(d,"science-plus/pyscf")["port_build_evidence"].__setitem__("guest",True),"port build exact evidence"),
    ("compiled object promoted to owner runtime",lambda d:row(d,"base/xgboost")["port_build_evidence"].__setitem__("owner_runtime",True),"port build exact evidence"),
    ("compiled object promoted to formal Site",lambda d:row(d,"base/xgboost")["port_build_evidence"].__setitem__("formal_site",True),"port build exact evidence"),
    ("independent object bool replaced by int",lambda d:row(d,"base/xgboost")["port_build_evidence"].__setitem__("independent_same_object",1),"port build exact evidence"),
    ("generated HDF5 binding fabricated",lambda d:row(d,"base/hdf5")["port_build_evidence"]["generated"][0].__setitem__("bytes",1),"port build exact evidence"),
    ("missing public math evidence",lambda d:row(d,"base/sklearn").pop("public_math_evidence"),"public retained math evidence roster"),
    ("misplaced public math evidence",lambda d:row(d,"engineering/control").__setitem__("public_math_evidence",copy.deepcopy(row(d,"analysis/hdbscan")["public_math_evidence"])),"public retained math evidence roster"),
    ("retained math promoted to new guest",lambda d:row(d,"analysis/shap-tree")["public_math_evidence"].__setitem__("new_guest",True),"public retained math exact evidence"),
    ("retained math guest count boolean",lambda d:row(d,"base/sklearn")["public_math_evidence"].__setitem__("prior_guest_count",True),"public retained math exact evidence"),
    ("retained math digest fabricated",lambda d:row(d,"analysis/hdbscan")["public_math_evidence"]["stdout"].__setitem__("sha256","0"*64),"public retained math exact evidence"),
    ("Arrow scoped definitions forged",lambda d:row(d,"base/arrow-polars-duckdb")["port_build_evidence"]["observations"].__setitem__("strong_typed_scoped_builder_definitions",4),"port build exact evidence"),
    ("Arrow object promoted to full provider",lambda d:row(d,"base/arrow-polars-duckdb")["port_build_evidence"].__setitem__("scope","Full Arrow runtime"),"port build exact evidence"),
    ("HDF5 checkout promoted to native build",lambda d:row(d,"base/hdf5")["port_build_evidence"]["source_custody"].__setitem__("build",True),"port build exact evidence"),
    ("JAX local summary removed",lambda d:row(d,"base/jax").pop("local_semantic_summary"),"local semantic summary roster"),
    ("JAX fake vector",lambda d:row(d,"base/jax")["local_semantic_summary"].__setitem__("observed",[2,5]),"JAX exact local science evidence"),
    ("JAX full Python port fabricated",lambda d:row(d,"base/jax")["local_semantic_summary"].__setitem__("full_target_python_port",True),"JAX exact local science evidence"),
    ("JAX false Site admission",lambda d:row(d,"base/jax")["local_semantic_summary"].__setitem__("formal_site",True),"JAX exact local science evidence"),
    ("JAX earlier failure removed",lambda d:row(d,"base/jax")["attempt_history"].pop(),"JAX earlier failures preserved"),
    ("JAX owner save fabricated",lambda d:row(d,"base/jax")["gates"]["durable_and_github"]["owner_private_material"].update(state="reported_verified_scoped"),"JAX owner/private unchanged"),
]
passed=[reject(*case) for case in cases]
def reject_human(name,changed,expected):
    assert changed!=human
    try:v.validate(ledger,prior,doc,changed)
    except ValueError as e:
        assert expected in str(e),(name,str(e))
        return name
    raise AssertionError("accepted invalid "+name)
line=next(l for l in human.splitlines() if l.startswith("| `engineering/python-flint`"))
parts=line.split("|");assert parts[9].strip()=="Blocked";parts[9]=" Reported verified "
passed.append(reject_human("human actual cell contradiction",human.replace(line,"|".join(parts),1),"human table cell contradicts machine"))
passed.append(reject_human("human fixture line contradiction",human.replace(line,line.replace("| 70 |","| 71 |",1),1),"human table cell contradicts machine"))
passed.append(reject_human("human current summary contradiction",human.replace("Current v73 admitted formal PASS: **6/38**","Current v73 admitted formal PASS: **7/38**",1),"human current summary"))
passed.append(reject_human("human historical summary contradiction",human.replace("Historical owner-reported formal PASS: **4/38 (10.53%)**","Historical owner-reported formal PASS: **5/38 (13.16%)**",1),"human historical summary"))
local_line=next(l for l in human.splitlines() if l.startswith("- Local evidence `base/wavelets`"))
passed.append(reject_human("human local evidence contradiction",human.replace(local_line,local_line.replace("Original assertion PASS","Original numerical science PASS",1),1),"human local evidence contradiction"))
historical_linux=next(l for l in human.splitlines() if l.startswith("- Historical Linux reference `science-plus/zarr`"))
passed.append(reject_human("human historical Linux evidence contradiction",human.replace(historical_linux,historical_linux.replace("Exact submitted source","New Wasm execution",1),1),"human historical Linux evidence contradiction"))
build_line=next(l for l in human.splitlines() if l.startswith("- Port build evidence `base/xgboost`"))
passed.append(reject_human("human compiled evidence contradiction",human.replace(build_line,build_line.replace("compile_only_relocatable_wasm32_wasip1","linked_provider",1),1),"human port build evidence contradiction"))
math_line=next(l for l in human.splitlines() if l.startswith("- Public retained math `base/sklearn`"))
passed.append(reject_human("human retained math omitted",human.replace(math_line+"\n","",1),"human public math evidence contradiction"))
summary_line=next(l for l in human.splitlines() if l.startswith("- Local semantic summary `science-plus/zarr`"))
passed.append(reject_human("human local semantic summary contradiction",human.replace(summary_line,summary_line.replace("Local science PASS","Formal Site PASS",1),1),"human local semantic summary contradiction"))
passed.append(reject_human("human local semantic summary omitted",human.replace(summary_line+"\n","",1),"human local semantic summary contradiction"))
# Fabricated extra admission must be rejected for this fixed snapshot, even if the table and tally are made internally consistent.
x=copy.deepcopy(doc);cc=c(x);cc["actual_original"].update(state="reported_verified_scoped",started=True,science_pass=True);cc["independent_same_id"].update(state="reported_verified_scoped",same_id_verified=True)
x["formal_tally"]["current_v73_admitted_passes"]=7
h=sync_table(x,human).replace("Current v73 admitted formal PASS: **6/38**","Current v73 admitted formal PASS: **7/38**",1)
try:v.validate(ledger,prior,x,h)
except ValueError as e:assert "v10 exact admission roster" in str(e),str(e)
else:raise AssertionError("fabricated seventh admission accepted")
print(json.dumps({"positive_actual_document":result,"negative_cases":passed,"synthetic_extra_admission_rejected":True,"tests":len(passed)+2,"scope":"document consistency and synthetic mutations only; no guest/site/network"},sort_keys=True,separators=(",",":")))
