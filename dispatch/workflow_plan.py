"""Offline plan for a pinned single-site L1 workflow. Never submits jobs.

Receipts are supplied by the caller from the same authenticated Site.
Do not treat locally supplied JSON as proof of remote authenticity.
"""
import argparse
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

HASH = re.compile(r"[0-9a-f]{64}")
IDENT = re.compile(r"[A-Za-z0-9_-]{1,48}")
INPUT_NAME = re.compile(r"[a-z0-9][a-z0-9_-]{0,31}")
JOB = re.compile(r"[0-9a-f]{32}")
NATIVE_PROFILE = "native-local-v1"
LOCAL_ORIGIN = re.compile(r"local:[0-9a-f]{32}")
NATIVE_FUEL = 30_000_000_000


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def matches(regex, value):
    return isinstance(value, str) and regex.fullmatch(value) is not None


def integer(value, lower, upper):
    return type(value) is int and lower <= value <= upper


def validate(spec):
    if not isinstance(spec,dict) or set(spec) not in ({"workflow_id","origin","runtime_build","steps"},{"workflow_id","origin","runtime_build","steps","execution_profile"}):
        raise ValueError("invalid workflow fields")
    native=spec.get("execution_profile")==NATIVE_PROFILE
    if "execution_profile" in spec and not native:
        raise ValueError("unsupported explicit execution profile")
    if not matches(IDENT,spec["workflow_id"]) or not matches(HASH,spec["runtime_build"]):
        raise ValueError("invalid workflow ID/build")
    if not isinstance(spec["origin"],str):
        raise ValueError("invalid origin")
    if native:
        if not matches(LOCAL_ORIGIN,spec["origin"]):raise ValueError("native profile requires a local database identity")
    else:
        u=urlsplit(spec["origin"])
        if u.scheme!="https" or not u.hostname or u.username or u.password or u.port or u.path!="/mcp" or u.query or u.fragment:
            raise ValueError("origin must be an exact HTTPS MCP endpoint")
    steps=spec["steps"]
    if not isinstance(steps,list) or not 1<=len(steps)<=128:
        raise ValueError("workflow must have 1–128 stages")
    by_id={}
    dataset_max=16*1024*1024 if native else 268435456
    for s in steps:
        if not isinstance(s,dict) or set(s)-{"id","code","needs","dependency_ids","directory_dependency_id","dataset","datasets","artifact","artifact_limit","outputs","fuel","dependencies","project","scratch_bytes"}:
            raise ValueError("unknown stage field")
        sid=s.get("id"); code=s.get("code")
        if not matches(IDENT,sid) or sid in by_id:
            raise ValueError("invalid or duplicate stage ID")
        if not isinstance(code,str) or not code.strip() or "\0" in code or len(code.encode("utf-8"))>16384:
            raise ValueError("invalid source")
        needs=s.get("needs",[])
        if not isinstance(needs,list) or any(not matches(IDENT,n) for n in needs) or len(set(needs))!=len(needs):
            raise ValueError("invalid dependencies")
        deps=s.get("dependency_ids",[])
        if not isinstance(deps,list) or len(deps)>3 or any(not matches(HASH,d) for d in deps) or len(set(deps))!=len(deps):
            raise ValueError("invalid wheel IDs")
        if "directory_dependency_id" in s and (not matches(HASH,s["directory_dependency_id"]) or len(deps)>2 or s["directory_dependency_id"] in deps):
            raise ValueError("invalid directory dependency or combined slots")
        if native and ("dependency_ids" in s or "directory_dependency_id" in s or s.get("artifact")=="png"):
            raise ValueError("native local profile does not support legacy Site dependency IDs or PNG artifact mode; use native dependencies/project or binary outputs")
        if any(k in s for k in ("dependencies","project","scratch_bytes")):
            if not native:raise ValueError("native resources require the explicit local profile")
            resources=s.get("dependencies",[])
            if not isinstance(resources,list) or "dependencies" in s and not resources:
                raise ValueError("invalid native dependencies")
            resources=list(resources)+([s["project"]] if "project" in s else [])
            if len(resources)>4:raise ValueError("too many native bundles")
            resource_ids=set()
            for resource in resources:
                if not isinstance(resource,dict) or set(resource)!={"dataset_id","sha256","format"} or not matches(HASH,resource["dataset_id"]) or resource["dataset_id"]!=resource["sha256"] or resource["format"] not in ("zip","directory"):
                    raise ValueError("invalid native bundle reference")
                if resource["dataset_id"] in resource_ids:raise ValueError("duplicate native bundle reference")
                resource_ids.add(resource["dataset_id"])
            if "scratch_bytes" in s and not integer(s["scratch_bytes"],0,8*1024*1024):
                raise ValueError("invalid native scratch size")
        if s.get("artifact") not in (None,"binary","png"):
            raise ValueError("unknown artifact mode")
        if "fuel" in s and not integer(s["fuel"],1,NATIVE_FUEL if native else 650000000):
            raise ValueError("invalid fuel")
        if "artifact_limit" in s and (s.get("artifact")!="binary" or not integer(s["artifact_limit"],1,262144)):
            raise ValueError("invalid binary artifact limit")
        if "outputs" in s:
            outputs=s["outputs"]
            if "artifact" in s or "artifact_limit" in s or not isinstance(outputs,list) or not 1<=len(outputs)<=4:
                raise ValueError("invalid or conflicting outputs")
            names=set()
            for item in outputs:
                if not isinstance(item,dict) or set(item)!={"name","max_bytes"} or not matches(INPUT_NAME,item["name"]) or item["name"] in names or not integer(item["max_bytes"],1,262144):
                    raise ValueError("invalid named output")
                names.add(item["name"])
        data=s.get("dataset")
        if "datasets" in s:
            files=s["datasets"]
            if data is not None or not isinstance(files,list) or not 1<=len(files)<=4:
                raise ValueError("invalid or conflicting named inputs")
            names=set()
            for f in files:
                if not isinstance(f,dict) or not matches(INPUT_NAME,f.get("name")) or f["name"] in names:
                    raise ValueError("invalid or duplicate named input")
                names.add(f["name"])
                if set(f) in ({"name","from_step"},{"name","from_step","output"}):
                    if "output" in f and not matches(INPUT_NAME,f["output"]):
                        raise ValueError("invalid output reference")
                    if not matches(IDENT,f["from_step"]) or f["from_step"] not in needs:
                        raise ValueError("named input source must be explicit dependency")
                elif set(f)=={"name","dataset_id","offset","length","sha256"}:
                    if not matches(HASH,f["dataset_id"]) or not matches(HASH,f["sha256"]) or not integer(f["offset"],0,dataset_max) or not integer(f["length"],1,262144) or f["offset"]+f["length"]>dataset_max:
                        raise ValueError("invalid named input range")
                else:
                    raise ValueError("invalid named input reference")
        if data is not None:
            if not isinstance(data,dict):
                raise ValueError("invalid dataset")
            if set(data)=={"from_step"}:
                if data["from_step"] not in needs:
                    raise ValueError("artifact source must be an explicit dependency")
            elif set(data)=={"dataset_id","offset","length"}:
                if not matches(HASH,data["dataset_id"]) or not integer(data["offset"],0,dataset_max) or not integer(data["length"],1,262144) or native and data["offset"]+data["length"]>dataset_max:
                    raise ValueError("invalid dataset range")
            else:
                raise ValueError("invalid dataset reference")
        by_id[sid]=s
    for sid,s in by_id.items():
        for n in s.get("needs",[]):
            if n not in by_id or n==sid:
                raise ValueError("unknown or self dependency")
        sources=([s["dataset"]] if s.get("dataset") else [])+s.get("datasets",[])
        for d in sources:
            if "from_step" in d:
                parent=by_id[d["from_step"]]
                if "output" in d:
                    if d["output"] not in {x["name"] for x in parent.get("outputs",[])}:
                        raise ValueError("unknown upstream named output")
                elif parent.get("artifact")!="binary":
                    raise ValueError("upstream dataset requires binary artifact")
    # Deterministic topological ordering; ready stages are independent.
    order=[]
    while len(order)<len(by_id):
        ready=sorted(k for k,v in by_id.items() if k not in order and set(v.get("needs",[]))<=set(order))
        if not ready:
            raise ValueError("workflow contains a cycle")
        order.extend(ready)
    return by_id,order


def binary_metadata(result,name=None):
    execution=result.get("execution_manifest",{})
    if name is None:
        manifest=execution.get("artifact") or {}
        limit=manifest.get("max_bytes",65536)
        m=result.get("result",{}).get("binary_artifact")
    else:
        manifests=execution.get("outputs",[])
        items=result.get("result",{}).get("binary_outputs",[])
        if not isinstance(manifests,list) or not isinstance(items,list):
            raise ValueError("invalid named output records")
        ms=[x for x in manifests if isinstance(x,dict) and x.get("name")==name]
        found=[x for x in items if isinstance(x,dict) and x.get("name")==name]
        if len(ms)!=1 or len(found)!=1 or ms[0].get("mime_type")!="application/octet-stream":
            raise ValueError("missing or duplicate named output")
        limit=ms[0].get("max_bytes")
        m=found[0]
    if not integer(limit,1,262144):
        raise ValueError("invalid binary artifact manifest limit")
    if not isinstance(m,dict) or not matches(HASH,m.get("sha256")) or m.get("dataset_id")!=m["sha256"] or m.get("mime_type")!="application/octet-stream" or not integer(m.get("bytes"),1,limit):
        raise ValueError("missing or invalid binary artifact")
    return m


def job_args(stage,request_id,finished,spec=None):
    inputs={"retain_result":True}
    for k in ("dependency_ids","directory_dependency_id","artifact","artifact_limit","outputs","fuel","dependencies","project","scratch_bytes"):
        if k in stage and stage[k] is not None:
            inputs[k]=stage[k]
    args={"request_id":request_id,"code":stage["code"],"inputs":inputs}
    if "datasets" in stage:
        files=[]
        for f in stage["datasets"]:
            if "from_step" in f:
                m=binary_metadata(finished[f["from_step"]],f.get("output"))
                files.append({"name":f["name"],"dataset_id":m["dataset_id"],"offset":0,"length":m["bytes"],"sha256":m["sha256"]})
            else:
                files.append(dict(f))
        inputs["datasets"]=files
    data=stage.get("dataset")
    if data:
        if "from_step" in data:
            m=binary_metadata(finished[data["from_step"]])
            data={"dataset_id":m["dataset_id"],"offset":0,"length":m["bytes"]}
        args.update(data)
    if spec and spec.get("execution_profile")==NATIVE_PROFILE:
        args.update(execution_profile=NATIVE_PROFILE,origin=spec["origin"],runtime_build=spec["runtime_build"])
        return "native_submit",args
    return ("runner_dataset_run" if data else "runner_submit_site_wasi"),args


def check_result(result,receipt,stage,args,build):
    native=args.get("execution_profile")==NATIVE_PROFILE
    if not isinstance(result,dict) or not isinstance(receipt,dict):
        return "unresolved"
    cancelled_before_start=(native and result.get("state")=="failed" and result.get("error")=="cancelled" and result.get("execution_started") is False and receipt.get("execution_started") is False and result.get("attempt_id") is None and receipt.get("attempt_id") is None)
    if not matches(JOB,result.get("job_id")) or (not matches(JOB,result.get("attempt_id")) and not cancelled_before_start) or not matches(HASH,receipt.get("request_fingerprint")):
        return "unresolved"
    m=result.get("execution_manifest") or {}
    if not isinstance(m,dict) or not isinstance(m.get("limits",{}),dict):
        return "mismatched"
    if native:
        if any(x.get("execution_profile")!=NATIVE_PROFILE or x.get("origin")!=args["origin"] for x in (m,result,receipt)) or m.get("fuel_metric")!="wasmtime_instruction_fuel" or m.get("request_fingerprint")!=sha(canonical(args)):
            return "mismatched"
    elif m.get("execution_profile")==NATIVE_PROFILE or result.get("execution_profile")==NATIVE_PROFILE or receipt.get("execution_profile")==NATIVE_PROFILE:
        return "mismatched"
    if (receipt.get("request_id")!=args["request_id"] or receipt.get("job_id")!=result["job_id"] or
        receipt.get("attempt_id")!=result.get("attempt_id") or receipt["request_fingerprint"]!=m.get("request_fingerprint") or
        m.get("runtime_build")!=build or m.get("source_sha256")!=sha(stage["code"]) or
        m.get("result_retention")!="archived" or m.get("dependency_ids",[])!=stage.get("dependency_ids",[]) or
        m.get("directory_dependency_id")!=stage.get("directory_dependency_id") or
        m.get("limits",{}).get("fuel")!=stage.get("fuel",NATIVE_FUEL if native else 650000000)):
        return "mismatched"
    if native:
        dependencies=m.get("dependencies",[])
        expected_dependencies=stage.get("dependencies",[])
        if not isinstance(dependencies,list) or len(dependencies)!=len(expected_dependencies):return "mismatched"
        resources=list(zip(dependencies,expected_dependencies,["/deps/bundle-"+str(i) for i in range(len(dependencies))]))
        if "project" in stage:
            resources.append((m.get("project"),stage["project"],"/project"))
        elif m.get("project") is not None:return "mismatched"
        packed=expanded=count=0
        for item,expected,mount in resources:
            if not isinstance(item,dict) or set(item)!={"dataset_id","sha256","format","mount","bytes","expanded_bytes","file_count"} or any(item.get(k)!=v for k,v in expected.items()) or item["mount"]!=mount or not integer(item["bytes"],1,2*1024*1024) or not integer(item["expanded_bytes"],0,2*1024*1024) or not integer(item["file_count"],1,256):return "mismatched"
            packed+=item["bytes"];expanded+=item["expanded_bytes"];count+=item["file_count"]
        if packed>2*1024*1024 or expanded>2*1024*1024 or count>256:return "mismatched"
        scratch=stage.get("scratch_bytes",0)
        # Legacy native v1 manifests did not spell out a zero scratch budget.
        if m.get("limits",{}).get("scratch_bytes",0)!=scratch:return "mismatched"
        expected_scratch={"max_stored_bytes":scratch,"mount":"/scratch","fresh_per_job":True,"host_staging_bytes_max":512*1024*1024} if scratch else None
        if m.get("scratch")!=expected_scratch:return "mismatched"
    expected_data=({"dataset_id":args["dataset_id"],"offset_bytes":args["offset"],"length_bytes":args["length"]} if "dataset_id" in args else None)
    if m.get("dataset")!=expected_data:
        return "mismatched"
    expected_named=[{"name":f["name"],"dataset_id":f["dataset_id"],"offset_bytes":f["offset"],"length_bytes":f["length"],"sha256":f["sha256"]} for f in args["inputs"].get("datasets",[])]
    if m.get("datasets",[])!=expected_named:
        return "mismatched"
    expected_artifact={"mime_type": "application/octet-stream" if stage.get("artifact")=="binary" else "image/png","max_bytes":stage.get("artifact_limit",65536)} if stage.get("artifact") else None
    if m.get("artifact")!=expected_artifact:
        return "mismatched"
    expected_outputs=[{"name":x["name"],"mime_type":"application/octet-stream","max_bytes":x["max_bytes"]} for x in stage.get("outputs",[])]
    if m.get("outputs",[])!=expected_outputs:
        return "mismatched"
    if receipt.get("stop_observed") is not True or result.get("stop_observed") is not True:
        return "unresolved"
    if result.get("state")!=receipt.get("state"):
        return "mismatched"
    if result.get("state")=="failed":
        return "failed"
    r=result.get("result") or {}
    if not isinstance(r,dict):return "incomplete"
    if result.get("state")!="succeeded" or r.get("exit_code")!=0 or r.get("stdout_truncated") is not False or r.get("stderr_truncated") is not False:
        return "incomplete"
    if stage.get("artifact")=="binary":
        try: binary_metadata(result)
        except ValueError: return "incomplete"
    if "outputs" in stage:
        items=r.get("binary_outputs")
        if not isinstance(items,list) or len(items)!=len(stage["outputs"]) or any(not isinstance(x,dict) for x in items) or [x.get("name") for x in items]!=[x["name"] for x in stage["outputs"]]:
            return "incomplete"
        try:
            for x in stage["outputs"]: binary_metadata(result,x["name"])
        except ValueError: return "incomplete"
    if stage.get("artifact")=="png":
        a=r.get("artifact")
        if not isinstance(a,dict) or a.get("mime_type")!="image/png" or not matches(HASH,a.get("sha256")):
            return "incomplete"
    return "completed"


def plan(spec,records):
    by_id,order=validate(spec)
    if not isinstance(records,dict) or set(records)-set(by_id):
        raise ValueError("unexpected stage records")
    workflow_sha=sha(canonical(spec))
    states={}; finished={}; rows=[]
    for sid in order:
        s=by_id[sid]; rid="wf-"+sha(workflow_sha+"\n"+sid)
        row={"id":sid,"request_id":rid}
        if not all(states[n]=="completed" for n in s.get("needs",[])):
            state="blocked"
        else:
            tool,args=job_args(s,rid,finished,spec)
            if sid not in records:
                state="ready"; row.update({"tool":tool,"arguments":args})
            else:
                record=records[sid]
                if not isinstance(record,dict) or record.get("origin")!=spec["origin"] or record.get("request_id")!=rid:
                    state="mismatched"
                else:
                    state=check_result(record.get("result"),record.get("receipt"),s,args,spec["runtime_build"])
                    if state=="completed":
                        finished[sid]=record["result"]
                    elif state=="unresolved":
                        # Receipt-only lookup, never automatic resubmission.
                        row.update({"tool":"native_receipt" if spec.get("execution_profile")==NATIVE_PROFILE else "runner_request_receipt","arguments":{"request_id":rid}})
        states[sid]=state; rows.append({**row,"state":state})
    # An ambiguous existing request may still own the only Site slot.
    # Do not offer new submissions until the operator reconciles it.
    if any(row["id"] in records and row["state"] in ("unresolved", "mismatched", "blocked") for row in rows):
        for row in rows:
            if row["state"] == "ready":
                row["state"] = "waiting_for_slot_evidence"
                row.pop("tool", None); row.pop("arguments", None)
    return {"schema":"lx.workflow_plan/v1","workflow_sha256":workflow_sha,"origin":spec["origin"],
            "runtime_build":spec["runtime_build"],"stages":rows,
            **({"execution_profile":NATIVE_PROFILE,"single_local_active_slots":1} if spec.get("execution_profile")==NATIVE_PROFILE else {"single_site_active_slots":1}),"network_calls":0,
            "note":"Advisory only; persist sending intent before any submit; verify origin/build and actual receipts."}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("spec",type=Path);p.add_argument("--records",type=Path)
    a=p.parse_args()
    print(json.dumps(plan(json.loads(a.spec.read_text()),json.loads(a.records.read_text()) if a.records else {}),indent=2,ensure_ascii=False))
