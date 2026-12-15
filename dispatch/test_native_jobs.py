import base64
import copy
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from native_engine import PROFILE,FRAME,decode_outputs,build_id
from native_jobs import Jobs,Rejected,digest
from native_workflow_step import advance
from workflow_journal import Journal
from workflow_plan import plan

class Fake:
    def __init__(self):self.build=build_id();self.starts=0;self.crash=False
    def capabilities(self):return {"execution_profile":PROFILE,"runtime_build":self.build}
    def run(self,code,inputs,specs,fuel):
        self.starts+=1
        if self.crash:raise RuntimeError("uncertain host")
        return {"exit_code":0,"stdout":"ok\n","stderr":"","stdout_truncated":False,"stderr_truncated":False,
                "fuel_used":1}, {s["name"]:b"x"*min(3,s["max_bytes"]) for s in specs},None

class Native(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.path=self.root/"jobs.db"
        self.e=Fake();self.j=Jobs(self.path,self.e,create=True);self.addCleanup(self.j.close)
    def args(self,rid="a",**opts):
        return {"execution_profile":PROFILE,"origin":self.j.origin,"runtime_build":self.j.pinned_build,
                "request_id":rid,"code":"print(1)","inputs":opts}
    def test_queue_idempotency_and_fifo(self):
        a=self.args();q=self.j.submit(a);self.assertEqual(self.j.submit(a),q)
        with self.assertRaisesRegex(Rejected,"idempotency_conflict"):self.j.submit({**a,"code":"print(2)"})
        r=self.j.submit(self.args("b"))
        self.assertEqual(self.j.call("native_continue",{"job_id":r["job_id"]})["code"],"not_queue_head")
        self.assertEqual(self.j.continue_job(q["job_id"])["state"],"succeeded")
        self.assertEqual(self.j.continue_job(q["job_id"])["state"],"succeeded");self.assertEqual(self.e.starts,1)
        self.assertEqual(self.j.continue_job(r["job_id"])["state"],"succeeded");self.assertEqual(self.e.starts,2)
    def test_store_readback_and_reopen(self):
        q=self.j.submit(self.args(outputs=[{"name":"a","max_bytes":8},{"name":"b","max_bytes":2}]))
        r=self.j.continue_job(q["job_id"]);self.assertEqual(r["state"],"succeeded")
        self.assertEqual(len(r["result"]["binary_outputs"]),2)
        k=Jobs(self.path,self.e);self.addCleanup(k.close)
        self.assertEqual(k.result(q["job_id"]),r)
        self.assertEqual(k.receipt("a")["attempt_id"],r["attempt_id"])
        self.assertEqual(base64.b64decode(k.read_output(q["job_id"],0,2,"b")["base64"]),b"xx")
        self.assertEqual(self.e.starts,1)
        with self.assertRaisesRegex(Rejected,"invalid_artifact_range"):k.read_output(q["job_id"],1,3,"b")
        with self.assertRaises(FileExistsError):Jobs(self.path,self.e,create=True)
    def test_origin_build_and_input_checks(self):
        for patch_args in ({"origin":"local:"+"0"*32},{"runtime_build":"0"*64},{"execution_profile":"site-wasi"}):
            with self.assertRaisesRegex(Rejected,"runtime_or_origin_mismatch"):self.j.submit({**self.args(),**patch_args})
        data=self.j.put(b"abc");h=data["dataset_id"]
        opts={"datasets":[{"name":"x","dataset_id":h,"offset":1,"length":2,"sha256":digest(b"bc")}]}
        a=self.args(**opts);q=self.j.submit(a)
        bad=copy.deepcopy(a);bad["request_id"]="bad";bad["inputs"]["datasets"][0]["sha256"]="0"*64
        with self.assertRaisesRegex(Rejected,"dataset_range_mismatch"):self.j.submit(bad)
        self.j.db.execute("UPDATE blobs SET data=? WHERE sha=?",(b"xxx",h));self.j.db.commit()
        with self.assertRaisesRegex(Rejected,"dataset_integrity"):self.j.continue_job(q["job_id"])
        self.assertEqual(self.e.starts,0);self.assertEqual(self.j.result(q["job_id"])["state"],"queued")
    def test_host_failure_holds_slot_no_replay(self):
        a=self.j.submit(self.args());b=self.j.submit(self.args("b"));self.e.crash=True
        r=self.j.continue_job(a["job_id"]);self.assertEqual(r["code"],"host_outcome_unknown")
        self.assertFalse(r["stop_observed"]);self.assertEqual(self.e.starts,1)
        k=Jobs(self.path,self.e);self.addCleanup(k.close)
        self.assertEqual(k.continue_job(a["job_id"])["state"],"running")
        self.assertEqual(k.call("native_continue",{"job_id":b["job_id"]})["code"],"slot_held")
        self.assertEqual(self.e.starts,1)
    def test_storage_quota_rolls_back_partial_outputs(self):
        q=self.j.submit(self.args(outputs=[{"name":"a","max_bytes":3},{"name":"b","max_bytes":2}]))
        with patch("native_jobs.STORE_MAX",4):r=self.j.continue_job(q["job_id"])
        self.assertEqual(r["state"],"failed");self.assertTrue(r["stop_observed"])
        self.assertEqual(r["error"],"artifact_storage_failed")
        self.assertNotIn("binary_outputs",r["result"])
        self.assertEqual(self.j.db.execute("SELECT count(*) FROM blobs").fetchone()[0],0)
    def test_terminal_commit_failure_rolls_back_and_holds(self):
        q=self.j.submit(self.args(outputs=[{"name":"a","max_bytes":3}]))
        self.j.db.executescript("""CREATE TRIGGER fail_terminal BEFORE UPDATE ON jobs WHEN NEW.state='succeeded' BEGIN SELECT RAISE(ABORT,'local injected persistence fault'); END;""")
        r=self.j.continue_job(q["job_id"])
        self.assertEqual(r["code"],"terminal_commit_failed");self.assertFalse(r["stop_observed"])
        self.assertEqual(self.j.db.execute("SELECT count(*) FROM blobs").fetchone()[0],0)
        self.assertEqual(self.j.continue_job(q["job_id"])["state"],"running");self.assertEqual(self.e.starts,1)
    def test_concurrent_continue_single_claim(self):
        from concurrent.futures import ThreadPoolExecutor
        import threading
        q=self.j.submit(self.args());entered=threading.Event();release=threading.Event()
        old=self.e.run
        def blocked(*a):
            entered.set()
            if not release.wait(5):raise RuntimeError("test timeout")
            return old(*a)
        self.e.run=blocked
        def work():
            k=Jobs(self.path,self.e)
            try:return k.continue_job(q["job_id"])
            finally:k.close()
        with ThreadPoolExecutor(max_workers=2) as pool:
            future=pool.submit(work);self.assertTrue(entered.wait(5))
            try:self.assertEqual(pool.submit(work).result(5)["state"],"running")
            finally:release.set()
            self.assertEqual(future.result(5)["state"],"succeeded")
        self.assertEqual(self.e.starts,1)
    def test_invalid_profile_options_and_queue_bound(self):
        for opts in ({"fuel":30_000_000_001},{"dependency_ids":["a"*64]},{"artifact":"png"},
                     {"outputs":[{"name":"x","max_bytes":262145}]},{"outputs":[{"name":"x","max_bytes":1}],"artifact":"binary"}):
            self.assertIn("code",self.j.call("native_submit",self.args(**opts)))
        self.assertIn("code",self.j.call("runner_submit_site_wasi",self.args()))
        self.assertIn("code",self.j.call("native_result",{}))
        self.assertEqual(self.j.receipt("unknown")["safe_to_retry"],False)
        with patch("native_jobs.QUEUE_MAX",1):
            self.j.submit(self.args())
            self.assertEqual(self.j.call("native_submit",self.args("b"))["code"],"queue_full")
    def test_native_workflow_one_step_and_handoff(self):
        s={"workflow_id":"native-test","origin":self.j.origin,"runtime_build":self.j.pinned_build,"execution_profile":PROFILE,
           "steps":[{"id":"first","code":"print(1)","outputs":[{"name":"data","max_bytes":8}]},
                    {"id":"second","code":"print(2)","needs":["first"],"datasets":[{"name":"x","from_step":"first","output":"data"}]}]}
        journal=Journal(self.root/"workflow.db",s);self.addCleanup(journal.close)
        p=plan(s,{});self.assertEqual(p["stages"][0]["tool"],"native_submit")
        self.assertEqual(advance(self.j,journal)["state"],"submitted");self.assertEqual(self.e.starts,0)
        self.assertEqual(advance(self.j,journal)["state"],"completed");self.assertEqual(self.e.starts,1)
        self.assertEqual(advance(self.j,journal)["state"],"submitted")
        self.assertEqual(advance(self.j,journal)["state"],"completed");self.assertEqual(self.e.starts,2)
        self.assertEqual(advance(self.j,journal)["state"],"idle_or_blocked")
        invalid={**s,"origin":"https://example.invalid/mcp"}
        with self.assertRaises(ValueError):plan(invalid,{})
    def test_native_intent_pins_fingerprint(self):
        s={"workflow_id":"lost","origin":self.j.origin,"runtime_build":self.j.pinned_build,"execution_profile":PROFILE,
           "steps":[{"id":"first","code":"print(1)"}]}
        journal=Journal(self.root/"lost.db",s);self.addCleanup(journal.close)
        x=journal.reserve();a=x["arguments"]
        self.assertEqual(advance(self.j,journal)["reason"],"receipt_not_found")
        self.assertEqual(self.e.starts,0)
        q=self.j.submit({**a,"code":"print(99)"})
        with self.assertRaisesRegex(ValueError,"reserved payload"):advance(self.j,journal)
        self.assertEqual(self.j.result(q["job_id"])["state"],"queued")
    def test_output_frame_validation(self):
        s=[{"name":"a","max_bytes":3}]
        raw=b"ok\n"+FRAME+b'{"a":"eHl6"}\n'
        self.assertEqual(decode_outputs(raw,s),(b"ok\n",{"a":b"xyz"}))
        for r in (b"no footer",raw+raw,FRAME+b'{"a":"eHl6","a":"eHl6"}\n',FRAME+b'{"b":"eHl6"}\n',FRAME+b'{"a":"eHl6eA=="}\n'):
            with self.assertRaises(ValueError):decode_outputs(r,s)
if __name__=="__main__":unittest.main()
