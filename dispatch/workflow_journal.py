"""Durable local single-workflow journal; no network calls or execution.

Reserve persists intent before returning a submit request. Reopening an
unresolved journal produces receipt/result lookups, never another submit.
Remote receipts must come through the authenticated pinned Site. Native local
receipts must come from the explicitly pinned trusted local Jobs database.
"""
import argparse
from contextlib import contextmanager
import json
import sqlite3
from pathlib import Path
from workflow_plan import canonical, matches, HASH, JOB, plan, validate, sha, NATIVE_PROFILE

class Journal:
    def __init__(self,path,spec):
        validate(spec)
        self.spec=spec
        self.db=sqlite3.connect(path,timeout=10)
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS workflow_meta (id INTEGER PRIMARY KEY CHECK(id=1), spec TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS workflow_records (stage TEXT PRIMARY KEY, record TEXT NOT NULL);
        """)
        try:
            with self.tx():
                old=self.db.execute("SELECT spec FROM workflow_meta WHERE id=1").fetchone()
                value=canonical(spec)
                if old is None:self.db.execute("INSERT INTO workflow_meta VALUES(1,?)",(value,))
                elif old[0]!=value:raise ValueError("journal already pinned to another workflow")
        except BaseException:
            self.db.close()
            raise
    def close(self):
        self.db.close()
    @contextmanager
    def tx(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise
    def _records(self):
        return {k:json.loads(v) for k,v in self.db.execute("SELECT stage,record FROM workflow_records")}
    def _save(self,sid,record):
        self.db.execute("INSERT INTO workflow_records VALUES(?,?) ON CONFLICT(stage) DO UPDATE SET record=excluded.record",(sid,canonical(record)))
    def inspect(self):
        with self.tx():return plan(self.spec,self._records())
    def reserve(self):
        """Explicit local claim of one ready stage; concurrent callers cannot both reserve."""
        with self.tx():
            records=self._records();p=plan(self.spec,records)
            for row in p["stages"]:
                if row["id"] in records and row["state"] not in ("completed","failed","incomplete"):
                    return {"state":"held","reason":row["state"],"stage":row["id"],"action":self._lookup(row,records[row["id"]])}
            for row in p["stages"]:
                if row["state"]!="ready":continue
                record={"origin":self.spec["origin"],"request_id":row["request_id"]}
                if self.spec.get("execution_profile")==NATIVE_PROFILE:
                    record["expected_fingerprint"]=sha(canonical(row["arguments"]))
                self._save(row["id"],record)
                return {"state":"reserved","stage":row["id"],"origin":self.spec["origin"],"runtime_build":self.spec["runtime_build"],"tool":row["tool"],"arguments":row["arguments"]}
            return {"state":"idle_or_blocked"}
    def _lookup(self,row,record):
        # Only read operations are suggested for an existing intent.
        if row["state"]!="unresolved":return None
        receipt=record.get("receipt") or {}
        if matches(JOB,receipt.get("job_id")):
            return {"tool":"native_result" if self.spec.get("execution_profile")==NATIVE_PROFILE else "runner_result","arguments":{"job_id":receipt["job_id"]}}
        return {"tool":"native_receipt" if self.spec.get("execution_profile")==NATIVE_PROFILE else "runner_request_receipt","arguments":{"request_id":record["request_id"],**({"expected_fingerprint":record["expected_fingerprint"]} if "expected_fingerprint" in record else {})}}
    def save_receipt(self,sid,origin,receipt):
        with self.tx():
            records=self._records();r=records.get(sid)
            if r is None or origin!=self.spec["origin"] or not isinstance(receipt,dict):
                raise ValueError("unreserved stage or wrong origin")
            if receipt.get("request_id")!=r["request_id"] or not matches(JOB,receipt.get("job_id")) or not matches(HASH,receipt.get("request_fingerprint")):
                raise ValueError("missing or mismatched receipt; original intent retained")
            if self.spec.get("execution_profile")==NATIVE_PROFILE and (receipt.get("origin")!=origin or receipt.get("execution_profile")!=NATIVE_PROFILE or receipt["request_fingerprint"]!=r.get("expected_fingerprint")):
                raise ValueError("native receipt does not match reserved payload")
            if receipt.get("attempt_id") is not None and not matches(JOB,receipt["attempt_id"]):
                raise ValueError("invalid attempt")
            old=r.get("receipt") or {}
            for key in ("job_id","request_fingerprint","attempt_id"):
                if key in old and old[key] is not None and old[key]!=receipt.get(key):
                    raise ValueError("receipt identity changed")
            if old.get("stop_observed") is True and (receipt.get("stop_observed") is not True or old.get("state")!=receipt.get("state")):
                raise ValueError("terminal receipt regressed")
            if r.get("result") is not None and old!=receipt:
                raise ValueError("cannot replace receipt of collected result")
            r["receipt"]=receipt;self._save(sid,r)
            return {"state":"receipt_saved","stage":sid}
    def save_result(self,sid,origin,result):
        with self.tx():
            records=self._records();r=records.get(sid)
            if r is None or origin!=self.spec["origin"] or not r.get("receipt") or not isinstance(result,dict):
                raise ValueError("missing reserved stage or authenticated receipt")
            if result.get("state") not in ("succeeded","failed") or result.get("stop_observed") is not True:
                raise ValueError("not a terminal stopped result")
            if r.get("result") is not None and r["result"]!=result:
                raise ValueError("cannot replace collected result")
            r["result"]=result
            verdict=next(x["state"] for x in plan(self.spec,records)["stages"] if x["id"]==sid)
            if verdict not in ("completed","failed","incomplete"):
                raise ValueError("result does not match reserved stage, terminal receipt or pinned build")
            self._save(sid,r)
            return {"state":verdict,"stage":sid}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("spec",type=Path);p.add_argument("db",type=Path)
    sub=p.add_subparsers(dest="action",required=True)
    sub.add_parser("inspect");sub.add_parser("reserve")
    for action in ("receipt","result"):
        a=sub.add_parser(action);a.add_argument("stage");a.add_argument("origin");a.add_argument("json_file",type=Path)
    a=p.parse_args();j=Journal(a.db,json.loads(a.spec.read_text()))
    try:
        if a.action=="inspect":r=j.inspect()
        elif a.action=="reserve":r=j.reserve()
        else:r=(j.save_receipt if a.action=="receipt" else j.save_result)(a.stage,a.origin,json.loads(a.json_file.read_text()))
        print(json.dumps(r,indent=2,ensure_ascii=False))
    finally:j.close()
if __name__=="__main__":main()
