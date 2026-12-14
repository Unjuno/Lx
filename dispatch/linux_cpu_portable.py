"""Explicit bridge from lx.portable_job/v1 to a reviewed local Linux CPU job.

This is not an automatic scheduler. The operator selects exactly one trusted
local target and approves the exact canonical request digest. Declared
operations are review context, not inferred or certified library capabilities.
"""
import argparse
import json
from pathlib import Path
import tempfile
from linux_cpu import Ledger, PROFILE, digest, bounded_read, match, HASH, SOURCE_MAX
from linux_cpu_science import ScienceLedger, VARIANT
from linux_cpu_engineering import EngineeringLedger, VARIANT as ENGINEERING_VARIANT
from portable_plan import validate_request, exact, load_json
from workflow_plan import canonical, IDENT

SCOPE="reviewed_local_linux"
from linux_cpu_analysis import AnalysisLedger, VARIANT as ANALYSIS_VARIANT

VARIANTS=("base",VARIANT,ENGINEERING_VARIANT,ANALYSIS_VARIANT)

def prepare_plan(req,target):
    validate_request(req)
    exact(target,{"id","profile","variant","scope","origin","runtime_build"},"Linux target")
    import re
    if (not match(IDENT,target["id"]) or target["profile"]!=PROFILE or target["variant"] not in VARIANTS
        or target["scope"]!=SCOPE or not isinstance(target["origin"],str)
        or not re.fullmatch(r"local-linux:[0-9a-f]{32}",target["origin"])
        or not match(HASH,target["runtime_build"]) or req["allowed_targets"]!=[target["id"]]):
        raise ValueError("one explicitly selected reviewed Linux target required")
    # Do not compare WASI linear-memory requirements to RLIMIT_AS or pretend
    # that fixed Linux tmpfs is a caller-configurable scratch allocation.
    if req["minimum_guest_memory_bytes"] or req["scratch_bytes"]:
        raise ValueError("WASI memory/scratch requirements are not portable to Linux")
    payload={"request":req,"target":target}
    approval=digest(canonical(payload).encode("utf-8"))
    # Bind every common-request field to the execution fingerprint without
    # changing user code semantics, future imports or source limits.
    source=("# lx-portable-review-sha256: "+approval+"\n"+req["code"]).encode("utf-8")
    if len(source)>SOURCE_MAX:raise ValueError("compiled portable source exceeds Linux limit")
    return {"schema":"lx.reviewed_linux_plan/v1","state":"requires_operator_review",
            "review_sha256":approval,"source_sha256":digest(source),"target":target,
            "requirements":req["requirements"],"operation_compatibility":"not_inferred",
            "network_calls":0,"automatic_fallback":False},source

def run(ledger,req,target,bindings,base,review_sha256):
    p,source=prepare_plan(req,target)
    if review_sha256!=p["review_sha256"]:raise ValueError("review digest mismatch")
    if (ledger.origin,ledger.build)!=(target["origin"],target["runtime_build"]):
        raise ValueError("Linux ledger target mismatch")
    if not isinstance(bindings,list) or len(bindings)!=len(req["inputs"]):
        raise ValueError("input binding count mismatch")
    by_name={}
    for b in bindings:
        exact(b,{"name","path"},"local input binding")
        if not isinstance(b["name"],str) or b["name"] in by_name or not isinstance(b["path"],str):
            raise ValueError("invalid local input binding")
        by_name[b["name"]]=b["path"]
    if set(by_name)!={f["name"] for f in req["inputs"]}:
        raise ValueError("input binding names mismatch")
    # Snapshot only explicitly named input files, each pinned by content.
    # The original Linux ledger independently verifies these bytes again.
    with tempfile.TemporaryDirectory(prefix="lx-reviewed-portable-") as tmp:
        root=Path(tmp);(root/"job.py").write_bytes(source);inputs=[]
        for f in req["inputs"]:
            raw=bounded_read(Path(base)/by_name[f["name"]],f["bytes"])
            if len(raw)!=f["bytes"] or digest(raw)!=f["sha256"]:raise ValueError("portable input identity mismatch")
            name="input-"+f["name"]+".bin";(root/name).write_bytes(raw)
            inputs.append({"name":f["name"],"path":name,"sha256":f["sha256"]})
        native={"execution_profile":PROFILE,"origin":ledger.origin,"runtime_build":ledger.build,
                "request_id":req["request_id"],"source":"job.py","source_sha256":p["source_sha256"],
                "inputs":inputs,"outputs":req["outputs"]}
        result=ledger.run(native,root)
    return {"review_sha256":p["review_sha256"],"target":target["id"],"result":result}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("request",type=Path);p.add_argument("target",type=Path)
    sub=p.add_subparsers(dest="command",required=True);sub.add_parser("plan")
    a=sub.add_parser("run");a.add_argument("--home",type=Path,required=True);a.add_argument("--db",type=Path,required=True)
    a.add_argument("--bindings",type=Path,required=True);a.add_argument("--reviewed-request-sha256",required=True)
    a=p.parse_args();req=load_json(a.request);target=load_json(a.target)
    selected,_=prepare_plan(req,target)
    if a.command=="plan":out=selected
    else:
        if a.reviewed_request_sha256!=selected["review_sha256"]:raise ValueError("review digest mismatch")
        cls={"base":Ledger,VARIANT:ScienceLedger,ENGINEERING_VARIANT:EngineeringLedger,ANALYSIS_VARIANT:AnalysisLedger}[target["variant"]]
        j=cls(a.home,a.db)
        try:out=run(j,req,target,load_json(a.bindings),a.bindings.resolve().parent,a.reviewed_request_sha256)
        finally:j.close()
    print(json.dumps(out,indent=2,sort_keys=True,ensure_ascii=False))
    state=out.get("result",{}).get("state")
    return 0 if state in (None,"succeeded") else 1 if state=="failed" else 3
if __name__=="__main__":raise SystemExit(main())
