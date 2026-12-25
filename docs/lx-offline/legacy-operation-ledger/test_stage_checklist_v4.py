#!/usr/bin/env python3
"""Actual V5 document smoke and synthetic mutation tests, no guest/network."""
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
assert result["science"]==38 and result["controls"]==3 and result["historical_reported"]==4 and result["v73_admitted"]==0 and result["deployed_cases"]==3 and result["blocked_cases"]==2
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
 ("historic tally changed",lambda d:d["formal_tally"].__setitem__("historical_owner_reported_passes",3),"historic tally"),
 ("v72 gate mutated",lambda d:row(d)["gates"]["current_v72_site_execution"].__setitem__("scope","changed"),"v72 evidence changed"),
 ("blocked prestart but started",lambda d:c(d)["actual_original"].__setitem__("started",True),"blocked prestart contradiction"),
 ("unknown start with science",lambda d:row(d,"engineering/meshio")["current_site"]["actual_original"].__setitem__("science_pass",True),"unknown original inferred"),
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
passed.append(reject_human("human current summary contradiction",human.replace("Current v73 admitted formal PASS: **0/38**","Current v73 admitted formal PASS: **1/38**",1),"human current summary"))
passed.append(reject_human("human historical summary contradiction",human.replace("Historical owner-reported formal PASS: **4/38 (10.53%)**","Historical owner-reported formal PASS: **5/38 (13.16%)**",1),"human historical summary"))
local_line=next(l for l in human.splitlines() if l.startswith("- Local evidence `base/wavelets`"))
passed.append(reject_human("human local evidence contradiction",human.replace(local_line,local_line.replace("Original assertion PASS","Original numerical science PASS",1),1),"human local evidence contradiction"))
# Genuine synthetic future success is counted only after separate same-ID evidence;
# this is not evidence of any actual Site result.
x=copy.deepcopy(doc);cc=c(x);cc["actual_original"].update(state="reported_verified_scoped",started=True,science_pass=True);cc["independent_same_id"].update(state="reported_verified_scoped",same_id_verified=True)
x["formal_tally"]["current_v73_admitted_passes"]=1
h=sync_table(x,human).replace("Current v73 admitted formal PASS: **0/38**","Current v73 admitted formal PASS: **1/38**",1)
assert v.validate(ledger,prior,x,h)["admitted_ids"]==["engineering/python-flint"]
print(json.dumps({"positive_actual_document":result,"negative_cases":passed,"synthetic_future_formal_case":True,"tests":len(passed)+2,"scope":"document consistency and synthetic mutations only; no guest/site/network"},sort_keys=True,separators=(",",":")))
