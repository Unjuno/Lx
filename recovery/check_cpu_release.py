"""Check the committed CPU release evidence. Never run or deploy a job.

PASS concerns the recorded local reviewed-source acceptance, not a new live
security, performance or hosted deployment certification.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parent
REPO=ROOT.parent
sys.path.insert(0,str(REPO/"dispatch"))
from native_engine import build_id
from lx_local import BUILDS, NATIVE_BUILD

def sha(path):
    with Path(path).open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()

def require(condition,message):
    if not condition:raise ValueError(message)

def check():
    pins=json.loads((ROOT/"verification-cpu-release-manifest.json").read_text())
    require(pins["schema"]=="lx.cpu_release_evidence/v1","release schema mismatch")
    for path,expected in pins["sha256"].items():
        require(sha(REPO/path)==expected,"release file changed: "+path)
    rows=[json.loads(l) for l in (ROOT/"verification-cpu-release-analysis.jsonl").read_text().splitlines()]
    env=rows[0];summary=rows[-1]
    require(env["kind"]=="environment" and env["gpu_required"] is False,"CPU scope mismatch")
    require(build_id()==NATIVE_BUILD,"native source build changed")
    expected_builds={"wasi":NATIVE_BUILD,"base":BUILDS["base"][0],
        "science":BUILDS["science-plus"][0],"engineering":BUILDS["engineering-v1"][0],"analysis":BUILDS["analysis-v1"][0]}
    require({t["id"]:t["runtime_build"] for t in env["targets"]}==expected_builds,"runtime identity mismatch")
    expected={"wasi-summary":"succeeded","cpu-gradient":"succeeded","cpu-molecule":"succeeded",
              "cpu-fem":"succeeded","cpu-shap":"succeeded","cpu-umap-cluster":"succeeded","wasi-resume":"succeeded","expected-failure":"failed"}
    cases=[r for r in rows if r["kind"]=="case"]
    require(len(cases)==len(expected) and {r["name"]:r["result"]["state"] for r in cases}==expected,"acceptance case mismatch")
    require(all(r["pass"] is True and r["result"]["result"]["stop_observed"] is True for r in cases),"unverified stop or failed case")
    require(len({r["result"]["result"]["job_id"] for r in cases})==8,"job identity mismatch")
    require(next(r["output"] for r in cases if r["name"]=="wasi-summary")=={"sum":6},"WASI output mismatch")
    require(next(r["output"] for r in cases if r["name"]=="cpu-gradient")=={"gradient":[2,4,6]},"gradient mismatch")
    require(next(r["output"] for r in cases if r["name"]=="cpu-molecule")=={"energy_hartree":-1.11675931},"molecular output mismatch")
    require(next(r["output"] for r in cases if r["name"]=="cpu-fem")=={"dofs":289,"l2_error":0.00537749},"FEM output mismatch")
    require(next(r["output"] for r in cases if r["name"]=="cpu-shap")=={"shape":[16,3],"top_feature":0},"SHAP output mismatch")
    require(next(r["output"] for r in cases if r["name"]=="cpu-umap-cluster")=={"clusters":3,"embedding_shape":[96,2]},"UMAP/HDBSCAN output mismatch")
    direct=[json.loads(l) for l in (ROOT/"linux-cpu/verification-analysis.jsonl").read_text().splitlines()]
    require(direct[0]["runtime_build"]==BUILDS["analysis-v1"][0],"analysis runtime mismatch")
    require(direct[-1]["cases"]==3 and direct[-1]["failures"]==0 and direct[-1]["repeat_extra_jobs"]==0,"analysis probe failure")
    require(summary["kind"]=="summary" and summary["actual_jobs"]==8 and summary["repeat_extra_jobs"]==0 and
            summary["profiles_executed"]==5 and summary["hosted_calls"]==0 and summary["gpu_required"] is False and
            all(summary[k] is True for k in ("all_expected_outcomes","same_job_resume","cross_target_duplicate_rejected",
                                           "global_slot_held_during_pending","old_databases_unchanged")),
            "local acceptance incomplete")
    l1=json.loads((ROOT/"verification-cpu-release-l1.json").read_text())
    require(l1["runtime_build"]=="a9b87adf13bd40c6cfded8b5fdfd5b3a53d0f691b58d48713952fc47b1f99ffa" and
            len(l1["checks"])==7 and all(x["exit_code"]==0 for x in l1["checks"]),"local restored L1 checks incomplete")
    hosted=json.loads((ROOT/"verification-cpu-release-hosted.json").read_text())
    require(hosted["hosted_release"]=="blocked" and hosted["deployment_performed"] is False,"hosted evidence not this release")
    require(len(hosted["observations"])==10,"fleet observation incomplete")
    return {"schema":"lx.cpu_release_gate/v1","local_reviewed_cpu":"PASS_RECORDED_ACCEPTANCE",
            "local_profiles":5,"local_execution_cases":8,"analysis_direct_cases":3,"restored_l1_checks":7,"gpu_required":False,
            "hosted_l1_l10":"BLOCKED","hosted_manifest_reads":sum(x["status"]=="manifest_read" for x in hosted["observations"]),
            "hosted_missing_capabilities":[x["connector"] for x in hosted["observations"] if x["status"]!="manifest_read"],
            "hosted_promotion_authorized":False,
            "remaining_conditions":hosted["required_before_promotion"],
            "note":"Evidence check only. No execution, deployment, or current host attestation."}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--require-hosted",action="store_true");a=p.parse_args()
    out=check();print(json.dumps(out,indent=2,sort_keys=True))
    raise SystemExit(3 if a.require_hosted else 0)
