"""Advance one explicitly selected local native workflow stage at most.

No remote URLs, network, background loop, automatic replay or implicit
execution profile selection. Existing Site workflow plans are rejected.
"""
import argparse
import json
from pathlib import Path
from native_jobs import Jobs
from native_engine import PROFILE
from workflow_journal import Journal

def advance(jobs,journal):
    spec=journal.spec
    if spec.get("execution_profile")!=PROFILE or spec["origin"]!=jobs.origin or spec["runtime_build"]!=jobs.pinned_build or jobs.build!=jobs.pinned_build:
        raise ValueError("workflow is not pinned to this exact local native database/build")
    reserved=journal.reserve()
    if reserved["state"]=="idle_or_blocked":
        return reserved
    sid=reserved["stage"]
    if reserved["state"]=="reserved":
        if reserved["tool"]!="native_submit":raise ValueError("unexpected local action")
        submitted=jobs.call("native_submit",reserved["arguments"])
        if "code" in submitted:
            return {"state":"held","stage":sid,"reason":submitted["code"],"automatically_replayed":False}
        r=jobs.receipt(reserved["arguments"]["request_id"],submitted["execution_manifest"]["request_fingerprint"])
        journal.save_receipt(sid,jobs.origin,r)
        return {"state":"submitted","stage":sid,"receipt":r}
    # A durable intent already exists. Look it up; never submit it again.
    row=next(x for x in journal.inspect()["stages"] if x["id"]==sid)
    if reserved["reason"]!="unresolved":
        return reserved
    r=jobs.receipt(row["request_id"])
    if "code" in r:
        return {"state":"held","stage":sid,"reason":r["code"],"automatically_replayed":False}
    journal.save_receipt(sid,jobs.origin,r)
    result=jobs.result(r["job_id"])
    if result["state"]=="queued":
        result=jobs.call("native_continue",{"job_id":r["job_id"]})
        if "code" in result:
            return {"state":"held","stage":sid,"reason":result["code"],"automatically_replayed":False}
    if result["state"] not in ("succeeded","failed") or result["stop_observed"] is not True:
        return {"state":"held","stage":sid,"reason":"stop_not_observed","automatically_replayed":False}
    r=jobs.receipt(row["request_id"])
    journal.save_receipt(sid,jobs.origin,r)
    final=journal.save_result(sid,jobs.origin,result)
    return {**final,"receipt":r,"result":result}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("spec",type=Path);p.add_argument("job_db",type=Path);p.add_argument("journal_db",type=Path)
    a=p.parse_args()
    spec=json.loads(a.spec.read_text())
    if spec.get("execution_profile")!=PROFILE:
        raise ValueError("explicit local native profile required")
    jobs=Jobs(a.job_db);journal=None
    try:
        journal=Journal(a.journal_db,spec)
        print(json.dumps(advance(jobs,journal),indent=2,ensure_ascii=False))
    finally:
        if journal is not None:journal.close()
        jobs.close()
if __name__=="__main__":main()
