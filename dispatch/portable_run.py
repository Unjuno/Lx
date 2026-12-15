"""Run or reserve a portable request on its explicitly selected local profile.

The journal is pinned before any action. Native uses the existing private Jobs
store. The L1 route is a synthetic local test handoff only. Never contacts a
Site, imports remote credentials, auto-falls back, or copies input data.
"""
import argparse
from contextlib import closing
import json
import os
import sqlite3
import stat
from pathlib import Path

from portable_plan import select, load_json, SITE_PROFILE
from workflow_plan import NATIVE_PROFILE, canonical, sha, plan
from workflow_journal import Journal
from native_jobs import Jobs
from native_workflow_step import run_workflow

def site_action(selection):
    if selection.get("profile")!=SITE_PROFILE or selection["target"]["scope"]!="local_candidate_test":
        raise ValueError("only a synthetic local candidate handoff is supported")
    action=plan(selection["workflow"],{})["stages"][0]
    if action["tool"]!="runner_submit_site_wasi":raise ValueError("unexpected local candidate action")
    # The exact input object order is part of this candidate's JS fingerprint.
    # Preserve this order on the test harness; don't sort the top-level payload.
    args=json.loads(canonical(action["arguments"]))
    payload=json.dumps({"code":args["code"],"inputs":args["inputs"],"language":"site-wasi-python"},
                       separators=(",",":"),ensure_ascii=False,allow_nan=False)
    return {"tool":action["tool"],"arguments":args,"expected_fingerprint":sha(payload)}

class Portable:
    def __init__(self,path,request,targets,qualification_refs=()):
        self.selection=select(request,targets,qualification_refs)
        if self.selection["state"]!="planned":raise ValueError("no eligible explicitly allowed target")
        # One private file per portable request. Never adopt another DB or
        # silently repin that file. An interrupted initialization is held.
        self.path=Path(path).absolute()
        try:
            fd=os.open(self.path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
        except FileExistsError:
            info=self.path.lstat()
            if not stat.S_ISREG(info.st_mode) or info.st_uid!=os.getuid() or info.st_mode & 0o077:
                raise ValueError("portable journal must be a private regular file")
            with closing(sqlite3.connect(self.path.as_uri()+"?mode=ro",uri=True)) as existing:
                try:old=existing.execute("SELECT identity FROM portable_identity WHERE id=1").fetchone()
                except sqlite3.Error as exc:raise ValueError("uninitialized or unrelated portable journal") from exc
                if old is None:raise ValueError("uninitialized portable journal")
        else:os.close(fd)
        self.journal=Journal(self.path,self.selection["workflow"])
        try:
            with self.journal.tx():
                self.journal.db.execute("CREATE TABLE IF NOT EXISTS portable_identity (id INTEGER PRIMARY KEY CHECK(id=1), identity TEXT NOT NULL)")
                identity_fields={"request":request,"target":self.selection["target"],"workflow_sha256":self.selection["workflow_sha256"]}
                chosen=next(row for row in self.selection["considered"] if row["target"]==self.selection["selected_target"])
                proofs=[{key:e[key] for key in ("probe_sha256","job_id","attempt_id")} for e in chosen["evidence"] if "probe_sha256" in e]
                if proofs:identity_fields["qualification_evidence"]=proofs
                identity=canonical(identity_fields)
                old=self.journal.db.execute("SELECT identity FROM portable_identity WHERE id=1").fetchone()
                if old is None:self.journal.db.execute("INSERT INTO portable_identity VALUES(1,?)",(identity,))
                elif old[0]!=identity:raise ValueError("portable journal is pinned")
        except BaseException:
            self.journal.close();raise
    def close(self):self.journal.close()
    def inspect(self):
        return {"selection":self.selection,"journal":self.journal.inspect()}
    def result(self):
        # Read collected metadata only. Artifact bytes are retrieved from the
        # original pinned backend, never from another target.
        with self.journal.tx():
            records=self.journal._records()
            row=plan(self.journal.spec,records)["stages"][0]
            out={"state":row["state"],"origin":self.selection["target"]["origin"],
                 "runtime_build":self.selection["target"]["runtime_build"],"profile":self.selection["profile"],
                 "request_id":row["request_id"],"execution_started":False}
            if row["state"] in ("completed","failed","incomplete"):
                record=records["job"]
                out.update(receipt=record["receipt"],result=record["result"])
            return out
    def reserve_test(self):
        action=site_action(self.selection)
        reserved=self.journal.reserve()
        if reserved["state"]=="reserved":
            if reserved["arguments"]["request_id"]!=action["arguments"]["request_id"]:
                raise ValueError("reserved request mismatch")
            return {"state":"reserved","origin":self.selection["target"]["origin"],**action}
        if reserved["state"]=="held" and reserved.get("action"):
            # The journal only suggests reads after the first durable reservation.
            lookup=reserved["action"]
            if lookup["tool"]=="runner_request_receipt":
                lookup={**lookup,"arguments":{**lookup["arguments"],"expected_fingerprint":action["expected_fingerprint"]}}
            return {**reserved,"action":lookup}
        return reserved
    def collect_test(self,origin,receipt,result):
        action=site_action(self.selection)
        if origin!=self.selection["target"]["origin"]:
            raise ValueError("wrong candidate origin")
        if receipt.get("request_fingerprint")!=action["expected_fingerprint"] or receipt.get("site")!="L1" or result.get("site")!="L1":
            raise ValueError("candidate receipt does not match compiled payload")
        self.journal.save_receipt("job",origin,receipt)
        return self.journal.save_result("job",origin,result)
    def run_native(self,path,max_actions=4):
        if self.selection["profile"]!=NATIVE_PROFILE:
            raise ValueError("the pinned target is not native; no fallback")
        if Path(path).resolve()==self.path.resolve():raise ValueError("native store and portable journal must differ")
        jobs=Jobs(path)
        try:return run_workflow(jobs,self.journal,max_actions)
        finally:jobs.close()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("request",type=Path);p.add_argument("targets",type=Path);p.add_argument("journal",type=Path)
    p.add_argument("--qualification",nargs=2,action="append",default=[],metavar=("PROBE_JSON","NATIVE_DB"))
    sub=p.add_subparsers(dest="command",required=True)
    sub.add_parser("inspect");sub.add_parser("result");sub.add_parser("reserve-test")
    a=sub.add_parser("collect-test");a.add_argument("record",type=Path)
    a=sub.add_parser("run-native");a.add_argument("native_db",type=Path);a.add_argument("--max-actions",type=int,default=4)
    args=p.parse_args()
    j=Portable(args.journal,load_json(args.request),load_json(args.targets),args.qualification)
    try:
        if args.command=="inspect":out=j.inspect()
        elif args.command=="result":out=j.result()
        elif args.command=="reserve-test":out=j.reserve_test()
        elif args.command=="collect-test":
            r=load_json(args.record);out=j.collect_test(r["origin"],r["receipt"],r["result"])
        else:out=j.run_native(args.native_db,args.max_actions)
        print(json.dumps(out,ensure_ascii=False,indent=2))
        return 0 if out.get("state") in (None,"reserved","completed") else 1 if out.get("state")=="failed" else 3
    finally:j.close()
if __name__=="__main__":raise SystemExit(main())
