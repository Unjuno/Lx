"""State-machine and storage-lifecycle tests; fake computation, real SQLite/proc."""
from concurrent.futures import ThreadPoolExecutor
import io
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from native_engine import PROFILE,build_id
from native_jobs import Jobs,Rejected,canonical,digest,owner_identity
from test_native_jobs import Fake


class Resources(Fake):
    def run(self,code,inputs,specs,fuel,**kwargs):
        self.extensions=kwargs
        return super().run(code,inputs,specs,fuel)


class Lifecycle(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.path=self.root/"jobs.db"
        self.engine=Resources();self.jobs=Jobs(self.path,self.engine,create=True)
        self.addCleanup(self.jobs.close)

    def args(self,rid="a",**opts):
        return {"execution_profile":PROFILE,"origin":self.jobs.origin,
                "runtime_build":self.jobs.pinned_build,"request_id":rid,
                "code":"print(1)","inputs":opts}

    def terminal(self,rid="a",**opts):
        q=self.jobs.submit(self.args(rid,**opts))
        return self.jobs.continue_job(q["job_id"])

    def test_cancel_never_launches_and_is_idempotent(self):
        a=self.args();q=self.jobs.submit(a)
        r=self.jobs.cancel(q["job_id"])
        self.assertEqual(r["state"],"failed");self.assertEqual(r["error"],"cancelled")
        self.assertTrue(r["stop_observed"]);self.assertFalse(r["execution_started"])
        self.assertNotIn("attempt_id",r);self.assertEqual(self.engine.starts,0)
        self.assertFalse(self.jobs.receipt("a")["execution_started"])
        self.assertEqual(self.jobs.cancel(q["job_id"]),r)
        self.assertEqual(self.jobs.continue_job(q["job_id"]),r)
        self.assertEqual(self.jobs.submit(a)["job_id"],q["job_id"])
        with self.assertRaisesRegex(Rejected,"idempotency_conflict"):
            self.jobs.submit({**a,"code":"print(2)"})

    def test_live_owner_cannot_cancel_purge_or_reconcile(self):
        self.engine.crash=True
        q=self.jobs.submit(self.args());r=self.jobs.continue_job(q["job_id"])
        self.assertEqual(r["state"],"running")
        self.assertEqual(self.jobs.call("native_cancel",{"job_id":q["job_id"]})["code"],"running_job_cannot_be_cancelled")
        self.assertEqual(self.jobs.call("native_purge",{"job_id":q["job_id"]})["code"],"job_not_terminal")
        held=self.jobs.reconcile(q["job_id"])
        self.assertEqual(held["code"],"owner_process_still_present")
        self.assertFalse(held["stop_observed"]);self.assertEqual(self.engine.starts,1)

    def test_purge_keeps_request_fingerprint_and_reclaims(self):
        opts={"outputs":[{"name":"x","max_bytes":3}]}
        a=self.args(**opts);r=self.terminal(**opts);job=r["job_id"]
        self.assertEqual(self.jobs.stats()["logical_blob_bytes"],3)
        out=self.jobs.purge(job)
        self.assertEqual(out["retention"],"purged");self.assertFalse(out["result_available"])
        self.assertEqual(out["previous_result_sha256"],r["result_sha256"])
        self.assertNotIn("result",out)
        self.assertEqual(self.jobs.submit(a)["job_id"],job)
        self.assertEqual(self.jobs.continue_job(job),out)
        self.assertEqual(self.jobs.receipt("a")["state"],"succeeded")
        self.assertEqual(self.jobs.call("native_output_read",{"job_id":job,"offset":0,"length":1,"name":"x"})["code"],"artifact_unavailable")
        self.assertEqual(self.jobs.gc()["reclaimed_logical_bytes"],3)
        self.assertEqual(self.jobs.stats()["retained_jobs"],0)
        self.assertEqual(self.jobs.stats()["retired_receipts"],1)
        self.assertEqual(self.engine.starts,1)
        self.assertIsNone(self.jobs._row(job)["payload"])

    def test_pin_release_does_not_delete_retained_inputs(self):
        blob=self.jobs.put(b"fixed input")
        self.assertTrue(blob["pinned"])
        self.assertEqual(self.jobs.gc()["deleted_blobs"],0)
        a=self.args(datasets=[{"name":"x","dataset_id":blob["sha256"],"offset":0,
                             "length":blob["bytes"],"sha256":blob["sha256"]}])
        q=self.jobs.submit(a)
        self.assertTrue(self.jobs.release_blob(blob["sha256"])["pin_released"])
        self.assertEqual(self.jobs.gc()["deleted_blobs"],0)
        self.jobs.cancel(q["job_id"]);self.jobs.purge(q["job_id"])
        self.assertEqual(self.jobs.gc()["reclaimed_logical_bytes"],blob["bytes"])
        self.assertEqual(self.jobs.submit(a)["job_id"],q["job_id"])
        self.assertEqual(self.engine.starts,0)

    def test_purged_producer_outputs_protected_by_consumer(self):
        r=self.terminal(outputs=[{"name":"out","max_bytes":3}])
        blob=r["result"]["binary_outputs"][0]
        q=self.jobs.submit(self.args("consumer",datasets=[{"name":"x","dataset_id":blob["sha256"],
                            "offset":0,"length":blob["bytes"],"sha256":blob["sha256"]}]))
        self.jobs.purge(r["job_id"])
        self.assertEqual(self.jobs.gc()["deleted_blobs"],0)
        self.assertEqual(self.jobs.continue_job(q["job_id"])["state"],"succeeded")
        self.jobs.purge(q["job_id"])
        self.assertEqual(self.jobs.gc()["deleted_blobs"],1)
        self.assertEqual(self.jobs.receipt("a")["state"],"succeeded")
        self.assertEqual(self.jobs.receipt("consumer")["state"],"succeeded")

    def test_retained_capacity_reusable_receipts_not_forgotten(self):
        with patch("native_jobs.JOBS_MAX",1),patch("native_jobs.RECEIPTS_MAX",2):
            r=self.terminal()
            self.assertEqual(self.jobs.call("native_submit",self.args("b"))["code"],"request_history_full")
            self.jobs.purge(r["job_id"])
            q=self.jobs.submit(self.args("b"));self.jobs.cancel(q["job_id"]);self.jobs.purge(q["job_id"])
            self.assertEqual(self.jobs.call("native_submit",self.args("c"))["code"],"receipt_history_full")
            self.assertEqual(self.jobs.submit(self.args())["job_id"],r["job_id"])
        listing=self.jobs.list_jobs(limit=1)
        self.assertEqual(listing["jobs"][0]["seq"],2)
        next_page=self.jobs.list_jobs(limit=1,before=listing["next_before"])
        self.assertEqual(next_page["jobs"][0]["seq"],1)
        self.assertIsNone(next_page["next_before"])

    def test_exact_legacy_schema_migration_is_explicit_and_preserves_identity(self):
        path=self.root/"legacy.db"
        db=sqlite3.connect(path)
        db.executescript("""
        CREATE TABLE identity (id INTEGER PRIMARY KEY CHECK(id=1),origin TEXT NOT NULL,build TEXT NOT NULL);
        CREATE TABLE blobs (sha TEXT PRIMARY KEY,bytes INTEGER NOT NULL,data BLOB NOT NULL CHECK(length(data)=bytes));
        CREATE TABLE jobs (seq INTEGER PRIMARY KEY,job_id TEXT NOT NULL UNIQUE,request_id TEXT NOT NULL UNIQUE,
          fingerprint TEXT NOT NULL,payload TEXT NOT NULL,manifest TEXT NOT NULL,state TEXT NOT NULL,
          attempt_id TEXT,submitted_at INTEGER NOT NULL,started_at INTEGER,finished_at INTEGER,result TEXT,result_sha TEXT,
          CHECK(state IN ('queued','running','succeeded','failed')));
        CREATE UNIQUE INDEX one_running ON jobs(state) WHERE state='running';
        """)
        origin="local:"+"1"*32
        db.execute("INSERT INTO identity VALUES(1,?,?)",(origin,self.engine.build))
        db.commit();db.close()
        old=Jobs(path,self.engine);self.addCleanup(old.close)
        self.assertEqual(old.schema_version,1)
        blob=old.put(b"legacy")
        a={**self.args(),"origin":origin}
        q=old.submit(a);before=old.continue_job(q["job_id"])
        self.assertEqual(old.call("native_gc",{})["code"],"store_migration_required")
        self.assertEqual(old.db.execute("SELECT count(*) FROM sqlite_master WHERE name='native_schema'").fetchone()[0],0)
        stale=Jobs(path,self.engine);self.addCleanup(stale.close)
        self.assertEqual(stale.schema_version,1)
        migrated=old.migrate()
        self.assertTrue(migrated["changed"]);self.assertEqual(old.schema_version,2)
        self.assertEqual(old.origin,origin);self.assertEqual(old.pinned_build,self.engine.build)
        self.assertEqual(old.result(q["job_id"]),before)
        self.assertEqual(old.stats()["pinned_blob_count"],1)
        self.assertEqual(old.gc()["deleted_blobs"],0)
        old.release_blob(blob["sha256"])
        self.assertEqual(old.gc()["deleted_blobs"],1)
        self.assertFalse(old.migrate()["changed"])
        old.purge(q["job_id"])
        # A connection opened before migration must see permanent receipts.
        self.assertEqual(stale.submit(a)["retention"],"purged")
        self.assertEqual(stale.receipt("a")["job_id"],q["job_id"])
        self.assertEqual(stale.stats()["retired_receipts"],1)
        self.assertEqual(stale.db.execute("SELECT count(*) FROM jobs").fetchone()[0],0)
        with patch("native_jobs.Engine",side_effect=AssertionError("must not load runtime")):
            reopened=Jobs(path);self.addCleanup(reopened.close)
            self.assertEqual(reopened.receipt("a")["job_id"],q["job_id"])
            self.assertEqual(reopened.result(q["job_id"])["retention"],"purged")
            self.assertEqual(reopened.stats()["retired_receipts"],1)

    def test_tombstone_integrity_and_cross_database(self):
        r=self.terminal();self.jobs.purge(r["job_id"])
        other=Jobs(self.root/"other.db",self.engine,create=True);self.addCleanup(other.close)
        self.assertEqual(other.call("native_purge",{"job_id":r["job_id"]})["code"],"unknown_job")
        with self.jobs.tx():
            self.jobs.db.execute("UPDATE retired_jobs SET record=' '||record")
        self.assertEqual(self.jobs.call("native_result",{"job_id":r["job_id"]})["code"],"tombstone_integrity")

    def test_dead_owner_process_reconciles_without_retry(self):
        if owner_identity() is None:self.skipTest("Linux process identity unavailable")
        q=self.jobs.submit(self.args())
        script = """
import sys
sys.path.insert(0,sys.argv[1])
from native_jobs import Jobs
from native_engine import build_id
class Crash:
    build=build_id()
    def run(self,*args,**kwargs):raise RuntimeError('synthetic host failure')
j=Jobs(sys.argv[2],Crash())
try:
    r=j.continue_job(sys.argv[3])
    assert r['state']=='running' and r['code']=='host_outcome_unknown'
finally:j.close()
"""
        completed=subprocess.run([sys.executable,"-c",script,str(Path(__file__).resolve().parent),
                                  str(self.path),q["job_id"]],capture_output=True,text=True,timeout=10)
        self.assertEqual(completed.returncode,0,completed.stderr)
        self.assertEqual(self.jobs.result(q["job_id"])["state"],"running")
        r=self.jobs.reconcile(q["job_id"])
        self.assertEqual(r["state"],"failed");self.assertTrue(r["stop_observed"])
        self.assertEqual(r["error"],"host_process_ended")
        self.assertEqual(r["result"]["stop_evidence"]["kind"],"owner_process_absent")
        self.assertEqual(self.jobs.continue_job(q["job_id"]),r)
        self.assertEqual(self.engine.starts,0)
        nxt=self.jobs.submit(self.args("next"))
        self.assertEqual(self.jobs.continue_job(nxt["job_id"])["state"],"succeeded")
        self.assertEqual(self.engine.starts,1)

    def test_ambiguous_reconciliation_stays_held(self):
        self.engine.crash=True
        q=self.jobs.submit(self.args());self.jobs.continue_job(q["job_id"])
        owner=owner_identity()
        with patch("native_jobs.process_scope",return_value={"boot_id":"wrong","pid_namespace":owner["pid_namespace"]}):
            self.assertEqual(self.jobs.reconcile(q["job_id"])["code"],"process_scope_mismatch")
        with patch("native_jobs.process_start",side_effect=PermissionError):
            self.assertEqual(self.jobs.reconcile(q["job_id"])["code"],"stop_evidence_unavailable")
        with self.jobs.tx():self.jobs.db.execute("DELETE FROM execution_owners")
        self.assertEqual(self.jobs.reconcile(q["job_id"])["code"],"stop_evidence_unavailable")
        self.assertEqual(self.jobs.result(q["job_id"])["state"],"running")
        self.assertEqual(self.engine.starts,1)

    def test_reused_pid_start_proof_is_explicit(self):
        self.engine.crash=True
        q=self.jobs.submit(self.args());self.jobs.continue_job(q["job_id"])
        with patch("native_jobs.process_start",return_value=owner_identity()["start_ticks"]+1):
            r=self.jobs.reconcile(q["job_id"])
        self.assertEqual(r["state"],"failed")
        self.assertEqual(r["result"]["stop_evidence"]["kind"],"process_start_changed")
        self.assertEqual(self.engine.starts,1)

    def test_gc_submit_transaction_has_no_dangling_acceptance(self):
        blob=self.jobs.put(b"race input");self.jobs.release_blob(blob["sha256"])
        a=self.args(datasets=[{"name":"x","dataset_id":blob["sha256"],"offset":0,
                             "length":blob["bytes"],"sha256":blob["sha256"]}])
        barrier=threading.Barrier(2)
        def submit():
            j=Jobs(self.path,self.engine)
            try:
                barrier.wait(5)
                return j.call("native_submit",a)
            finally:j.close()
        def collect():
            j=Jobs(self.path,self.engine)
            try:
                barrier.wait(5)
                return j.gc()
            finally:j.close()
        with ThreadPoolExecutor(max_workers=2) as pool:
            f=pool.submit(submit);g=pool.submit(collect)
            r=f.result(10);g.result(10)
        if "job_id" in r:
            self.assertEqual(self.jobs._blob(blob["sha256"]),b"race input")
        else:self.assertEqual(r["code"],"dataset_not_found")
        self.assertEqual(self.engine.starts,0)

    def test_bundles_manifest_pinned_before_acceptance_and_execution(self):
        buff=io.BytesIO()
        with ZipFile(buff,"w") as archive:archive.writestr("helper.py","value=7\n")
        blob=self.jobs.put(buff.getvalue())
        spec={"dataset_id":blob["sha256"],"sha256":blob["sha256"],"format":"zip"}
        a=self.args(dependencies=[spec],scratch_bytes=4096)
        q=self.jobs.submit(a)
        manifest=q["execution_manifest"]
        self.assertEqual(manifest["dependencies"][0]["sha256"],blob["sha256"])
        self.assertEqual(manifest["dependencies"][0]["mount"],"/deps/bundle-0")
        self.assertEqual(manifest["scratch"]["max_stored_bytes"],4096)
        self.assertEqual(manifest["limits"]["scratch_bytes"],4096)
        r=self.jobs.continue_job(q["job_id"])
        self.assertEqual(r["state"],"succeeded")
        self.assertEqual(self.engine.extensions["scratch_bytes"],4096)
        self.assertEqual(self.engine.extensions["bundles"][0]["files"]["helper.py"],b"value=7\n")
        self.jobs.release_blob(blob["sha256"])
        self.assertEqual(self.jobs.gc()["deleted_blobs"],0)
        bad=self.args("bad",dependencies=[{**spec,"sha256":"0"*64}])
        self.assertEqual(self.jobs.call("native_submit",bad)["code"],"invalid_native_bundle")
        q2=self.jobs.submit(self.args("corrupt",dependencies=[spec]))
        with self.jobs.tx():self.jobs.db.execute("UPDATE blobs SET data=? WHERE sha=?",(b"x"*blob["bytes"],blob["sha256"]))
        self.assertEqual(self.jobs.call("native_continue",{"job_id":q2["job_id"]})["code"],"dataset_integrity")
        self.assertEqual(self.jobs.result(q2["job_id"])["state"],"queued")
        self.assertEqual(self.engine.starts,1)


if __name__=="__main__":unittest.main()
