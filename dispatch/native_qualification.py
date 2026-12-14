"""Explicit operator-reviewed behavior probes for the independent native profile.

No remote calls, auto-install, implicit qualification or executable host code.
The existing native Jobs ledger is the evidence source; a JSON assertion of
PASS is never accepted on its own. Evidence is operation-scoped and local.
"""
import argparse
import base64
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import stat

from native_jobs import Jobs
from native_engine import build_id, PROFILE
from portable_plan import validate_request, validate_target, compile_stage, load_json, exact
from workflow_plan import canonical, sha, plan, check_result, binary_metadata, HASH
from workflow_journal import Journal
from native_workflow_step import run_workflow

SCHEMA="lx.native_qualification/v1"
MAX_PROBES=16

def compile_probe(probe):
    exact(probe,{"schema","request","target","expected"},"qualification")
    if probe["schema"]!=SCHEMA:raise ValueError("unsupported qualification schema")
    req,t,expected=probe["request"],probe["target"],probe["expected"]
    validate_request(req);validate_target(t)
    if t["profile"]!=PROFILE or req["allowed_targets"]!=[t["id"]] or t["runtime_build"]!=build_id():
        raise ValueError("qualification requires one explicitly selected current native build")
    wanted=sorted((x["name"],x["sha256"],x["bytes"]) for x in req["inputs"])
    bound=sorted((x["name"],x["sha256"],x["length"]) for x in t["datasets"])
    if wanted!=bound:raise ValueError("qualification input binding mismatch")
    exact(expected,{"stdout","outputs"},"expected result")
    stdout=expected["stdout"]
    if not isinstance(stdout,str) or len(stdout.encode("utf-8"))>4000:
        raise ValueError("invalid expected stdout")
    outputs=expected["outputs"]
    if not isinstance(outputs,list) or not outputs or len(outputs)!=len(req["outputs"]):
        raise ValueError("qualification requires exact expected nonempty outputs")
    for declared,item in zip(req["outputs"],outputs):
        exact(item,{"name","sha256","bytes"},"expected output")
        if item["name"]!=declared["name"] or not isinstance(item["sha256"],str) or not HASH.fullmatch(item["sha256"]) or type(item["bytes"]) is not int or not 1<=item["bytes"]<=declared["max_bytes"]:
            raise ValueError("invalid expected output")
    spec=compile_stage(req,t)
    # Changing the oracle or probe source cannot reuse another probe request.
    probe_sha=sha(canonical(probe))
    spec["workflow_id"]="qualify-"+probe_sha[:32]
    return spec,probe_sha

def verify_result(jobs,probe):
    spec,probe_sha=compile_probe(probe)
    if jobs.origin!=spec["origin"] or jobs.pinned_build!=spec["runtime_build"] or jobs.build!=jobs.pinned_build:
        raise ValueError("wrong qualification database or build")
    action=plan(spec,{})["stages"][0]
    args=action["arguments"];fp=sha(canonical(args))
    receipt=jobs.receipt(args["request_id"],fp)
    if "code" in receipt:return {"state":"held","reason":receipt["code"],"probe_sha256":probe_sha}
    if receipt.get("state") not in ("succeeded","failed") or receipt.get("stop_observed") is not True:
        return {"state":"held","reason":"stop_not_observed","probe_sha256":probe_sha}
    result=jobs.result(receipt["job_id"])
    verdict=check_result(result,receipt,spec["steps"][0],args,spec["runtime_build"])
    base={"probe_sha256":probe_sha,"request_id":args["request_id"],"request_fingerprint":fp,
          "job_id":result["job_id"],"attempt_id":result.get("attempt_id"),
          "origin":jobs.origin,"runtime_build":jobs.pinned_build,"execution_profile":PROFILE}
    if verdict!="completed":return {**base,"state":"fail","reason":"probe_"+verdict}
    actual=result["result"]
    if actual.get("stdout")!=probe["expected"]["stdout"] or actual.get("stderr")!="":
        return {**base,"state":"fail","reason":"log_oracle_mismatch"}
    verified=[]
    for expected in probe["expected"]["outputs"]:
        name=expected["name"];m=binary_metadata(result,name)
        if any(m[k]!=expected[k] for k in ("bytes","sha256")):
            return {**base,"state":"fail","reason":"output_oracle_mismatch"}
        h=hashlib.sha256()
        for offset in range(0,m["bytes"],8192):
            length=min(8192,m["bytes"]-offset)
            chunk=jobs.read_output(result["job_id"],offset,length,name)
            if (chunk.get("job_id"),chunk.get("attempt_id"),chunk.get("origin"),chunk.get("name"),chunk.get("offset"),chunk.get("length"))!=(result["job_id"],result["attempt_id"],jobs.origin,name,offset,length):
                raise ValueError("qualification chunk identity mismatch")
            if any(chunk.get(k)!=m[k] for k in ("dataset_id","sha256","bytes","mime_type")):
                raise ValueError("qualification chunk metadata mismatch")
            encoded=chunk["base64"];raw=base64.b64decode(encoded,validate=True)
            if len(raw)!=length or hashlib.sha256(raw).hexdigest()!=chunk["chunk_sha256"] or base64.b64encode(raw).decode("ascii")!=encoded:
                raise ValueError("qualification chunk integrity mismatch")
            h.update(raw)
        if h.hexdigest()!=m["sha256"]:raise ValueError("qualification full output mismatch")
        verified.append(dict(expected))
    # No executable data in the evidence record. The reviewed probe defines
    # what the result demonstrates; it is not an automatic proof of APIs.
    return {**base,"state":"pass","scope":"operator_reviewed_local_behavior",
            "requirements":probe["request"]["requirements"],"bundles":probe["target"]["bundles"],
            "scratch_bytes":probe["request"]["scratch_bytes"],"source_sha256":sha(spec["steps"][0]["code"]),
            "verified_outputs":verified,"execution_started":False}

def private_journal(path,spec,probe_sha):
    path=Path(path).absolute()
    try:fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    except FileExistsError:
        info=path.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_uid!=os.getuid() or info.st_mode&0o077:
            raise ValueError("qualification journal must be a private regular file")
        with closing(sqlite3.connect(path.as_uri()+"?mode=ro",uri=True)) as db:
            try:old=db.execute("SELECT probe_sha FROM qualification_identity WHERE id=1").fetchone()
            except sqlite3.Error as e:raise ValueError("unrelated or uninitialized qualification journal") from e
            if old!=(probe_sha,):raise ValueError("qualification journal is pinned")
    else:os.close(fd)
    j=Journal(path,spec)
    try:
        with j.tx():
            j.db.execute("CREATE TABLE IF NOT EXISTS qualification_identity (id INTEGER PRIMARY KEY CHECK(id=1), probe_sha TEXT NOT NULL)")
            j.db.execute("INSERT OR IGNORE INTO qualification_identity VALUES(1,?)",(probe_sha,))
            if j.db.execute("SELECT probe_sha FROM qualification_identity WHERE id=1").fetchone()!=(probe_sha,):
                raise ValueError("qualification journal identity changed")
    except BaseException:j.close();raise
    return j

def run_probe(probe,db_path,journal_path,max_actions=4):
    spec,probe_sha=compile_probe(probe)
    if Path(db_path).resolve()==Path(journal_path).resolve():raise ValueError("job database and probe journal must differ")
    jobs=Jobs(db_path)
    try:
        if jobs.origin!=spec["origin"] or jobs.pinned_build!=spec["runtime_build"] or jobs.build!=jobs.pinned_build:
            raise ValueError("wrong qualification database or build")
        j=private_journal(journal_path,spec,probe_sha)
        try:out=run_workflow(jobs,j,max_actions)
        finally:j.close()
        if out["state"] in ("completed","failed"):
            return {"workflow":out,"evidence":verify_result(jobs,probe)}
        return {"workflow":out,"evidence":{"state":"held","probe_sha256":probe_sha}}
    finally:jobs.close()

def load_verified(pairs):
    """Re-derive evidence from explicitly supplied probe JSON and trusted Jobs DB.

    Read/revalidate existing results; never launch a guest. No evidence from
    another build, origin, changed oracle, or missing/purged output is accepted.
    """
    if len(pairs)>MAX_PROBES:raise ValueError("too many qualification references")
    out=[]
    for probe_path,db_path in pairs:
        probe=load_json(probe_path)
        jobs=Jobs(db_path)
        try:record=verify_result(jobs,probe)
        finally:jobs.close()
        if record["state"]!="pass":raise ValueError("qualification not passed: "+record.get("reason","held"))
        out.append(record)
    return out

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("probe",type=Path);p.add_argument("jobs_db",type=Path)
    sub=p.add_subparsers(dest="command",required=True)
    a=sub.add_parser("run");a.add_argument("journal",type=Path);a.add_argument("--max-actions",type=int,default=4)
    sub.add_parser("verify")
    args=p.parse_args();probe=load_json(args.probe)
    if args.command=="run":out=run_probe(probe,args.jobs_db,args.journal,args.max_actions);state=out["evidence"]["state"]
    else:
        j=Jobs(args.jobs_db)
        try:out=verify_result(j,probe)
        finally:j.close()
        state=out["state"]
    print(json.dumps(out,indent=2,ensure_ascii=False,sort_keys=True))
    return 0 if state=="pass" else 1 if state=="fail" else 3
if __name__=="__main__":raise SystemExit(main())
