"""Coordinator contract tests. Guest execution is mocked; live acceptance is separate."""
import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from concurrent.futures import ThreadPoolExecutor

import lx_local as local
import lx_cpu_release as release
import native_jobs as nj
from native_engine import build_id
import linux_cpu as lc
from test_lx_local import FakeWasi

class CoordinatorTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.p=patch("linux_cpu.identity",return_value=(local.BUILDS["base"][0],{}))
        self.p.start();self.addCleanup(self.p.stop)
        self.cpu=lc.Ledger(self.root,self.root/"cpu.db",create=True);self.addCleanup(self.cpu.close)
        self.engine=FakeWasi()
        self.native=nj.Jobs(self.root/"native.db",self.engine,create=True);self.addCleanup(self.native.close)
        self.targets=local.registry({"schema":local.SCHEMA,"targets":[
            {"id":"cpu","profile":local.CPU,"variant":"base","origin":self.cpu.origin,"runtime_build":self.cpu.build,"db":"cpu.db"},
            {"id":"wasi","profile":local.NATIVE,"variant":"wasi","origin":self.native.origin,"runtime_build":self.native.pinned_build,"db":"native.db"}
        ]},self.root)
        self.path=self.root/"coordinator.db";self.c=release.Coordinator(self.path,self.targets,create=True);self.addCleanup(self.c.close)
        self.cp=self.spec("cpu","common")
        self.wp=self.spec("wasi","wasi-job")
    def spec(self,target,rid):
        req={"schema":"lx.portable_job/v1","request_id":rid,"code":"import numpy as np\nassert np.array([40,2]).sum()==42\nlx_emit('answer',b'42')",
             "requirements":[{"operation":"numpy.ndarray"}],"inputs":[],"outputs":[{"name":"answer","max_bytes":16}],
             "minimum_guest_memory_bytes":0,"scratch_bytes":0,"allowed_targets":[target]}
        return {"schema":release.SCHEMA,"target":target,"request":req,"datasets":[],"bundles":[],"bindings":[],"qualification_refs":[]}
    def plan(self,s):return release.compile_request(s,self.targets,self.root)
    def run_cpu(self,s=None):
        s=s or self.cp
        return self.c.run(s,self.root,self.plan(s)["approval_sha256"],self.root)
    def success(self):
        return {"exit_code":0,"stdout":"","stderr":"","stdout_truncated":False,"stderr_truncated":False,
                "call_elapsed_s":0.1,"error":None,"outputs":{"answer":b"42"}}
    def test_plan_deterministic_review_and_no_launch(self):
        a=self.plan(self.cp);self.assertEqual(a,self.plan(copy.deepcopy(self.cp)))
        with patch("linux_cpu.execute") as f:
            with self.assertRaisesRegex(ValueError,"review digest"):self.c.run(self.cp,self.root,"0"*64,self.root)
            self.assertEqual(f.call_count,0)
        self.assertIsNone(self.c.status()["slot_held"])
    def test_cpu_run_repeat_read_and_export(self):
        with patch("linux_cpu.execute",side_effect=lambda *a:self.success()) as f:
            a=self.run_cpu();b=self.run_cpu()
            self.assertEqual(a,b);self.assertEqual(a["state"],"succeeded");self.assertEqual(f.call_count,1)
        self.assertIsNone(self.c.status()["slot_held"])
        self.assertEqual(self.c.result("common"),a)
        self.c.export("common","answer",self.root/"answer")
        self.assertEqual((self.root/"answer").read_bytes(),b"42")
        with self.assertRaises(FileExistsError):self.c.export("common","answer",self.root/"answer")
    def test_native_receipt_only_resume(self):
        p=self.plan(self.wp);self.assertTrue(self.c.reserve(p))
        self.native.submit(p["action"]["arguments"])
        # Resume existing queued receipt with a fake engine; never submit again.
        with patch.object(release,"Jobs",side_effect=lambda path:nj.Jobs(path,self.engine)):
            out=self.c.resume("wasi-job")
            self.assertEqual(out["state"],"succeeded")
            self.assertEqual(self.c.resume("wasi-job"),out)
        self.assertEqual(self.engine.starts,1)
        self.assertIsNone(self.c.status()["slot_held"])
    def test_interrupted_reservation_never_replays(self):
        p=self.plan(self.wp);self.c.reserve(p)
        with patch.object(release,"Jobs") as f:
            r=self.c.resume("wasi-job");self.assertEqual(r["reason"],"receipt_not_found")
            self.assertEqual(f.call_count,0)
        with self.assertRaisesRegex(ValueError,"global coordinator slot held"):
            self.c.reserve(self.plan(self.cp))
        self.assertEqual(self.engine.starts,0)
    def test_cross_target_same_id_rejected(self):
        with patch("linux_cpu.execute",side_effect=lambda *a:self.success()):self.run_cpu()
        s=self.spec("wasi","common")
        with self.assertRaisesRegex(ValueError,"common request idempotency conflict"):self.c.reserve(self.plan(s))
        self.assertEqual(self.engine.starts,0)
    def test_concurrent_global_slot(self):
        plans=[self.plan(self.cp),self.plan(self.wp)]
        def claim(p):
            c=release.Coordinator(self.path,self.targets)
            try:
                try:return c.reserve(p)
                except ValueError:return "held"
            finally:c.close()
        with ThreadPoolExecutor(max_workers=2) as pool:result=list(pool.map(claim,plans))
        self.assertEqual(result.count(True),1);self.assertEqual(result.count("held"),1)
    def test_preexisting_backend_request_refused(self):
        p=self.plan(self.wp)
        q=self.native.submit(p["action"]["arguments"]);self.native.continue_job(q["job_id"])
        with self.assertRaisesRegex(ValueError,"backend request already exists"):self.c.reserve(p)
    def test_external_queue_prevents_reservation(self):
        p=self.plan(self.wp);self.native.submit(p["action"]["arguments"])
        with self.assertRaisesRegex(ValueError,"existing backend work"):self.c.reserve(self.plan(self.cp))
    def test_linux_uncertain_outcome_holds_all_targets(self):
        with patch("linux_cpu.execute",side_effect=RuntimeError("fixture stopped unknown")):
            r=self.run_cpu()
        self.assertEqual(r["state"],"held")
        self.assertEqual(self.c.resume("common")["reason"],"stop_not_observed")
        with self.assertRaisesRegex(ValueError,"global coordinator slot held"):self.c.reserve(self.plan(self.wp))
    def test_failed_job_releases_only_after_terminal(self):
        failure={**self.success(),"error":"fixture_failure","exit_code":1,"outputs":{}}
        with patch("linux_cpu.execute",return_value=failure) as f:
            r=self.run_cpu();self.assertEqual(r["state"],"failed")
            self.assertEqual(self.run_cpu(),r);self.assertEqual(f.call_count,1)
        self.assertTrue(self.c.reserve(self.plan(self.wp)))
    def test_registry_and_plan_integrity(self):
        with self.assertRaisesRegex(ValueError,"registry is pinned"):
            release.Coordinator(self.path,{"cpu":self.targets["cpu"]})
        p=self.plan(self.cp);p["request"]["code"]="print(0)"
        with self.assertRaisesRegex(ValueError,"digest mismatch"):self.c.reserve(p)
    def test_native_input_binding_and_source_pinned(self):
        raw=b"42";blob=self.native.put(raw)
        s=copy.deepcopy(self.wp);s["request"]["inputs"]=[{"name":"x","bytes":2,"sha256":nj.digest(raw)}]
        s["datasets"]=[{"name":"x","dataset_id":blob["dataset_id"],"offset":0,"length":2,"sha256":nj.digest(raw)}]
        p=self.plan(s);self.assertEqual(p["action"]["expected_manifest"]["datasets"][0]["sha256"],nj.digest(raw))
        s["datasets"][0]["sha256"]="0"*64
        with self.assertRaisesRegex(ValueError,"selection held"):self.plan(s)
    def test_artifact_corruption_prevents_global_release(self):
        p=self.plan(self.cp);self.c.reserve(p)
        with patch("linux_cpu.execute",side_effect=lambda *a:self.success()):
            release.linux_run(self.cpu,p["request"],p["action"]["target"],[],self.root,p["action"]["review_sha256"])
        self.cpu.db.execute("UPDATE blobs SET data=?",(b"43",));self.cpu.db.commit()
        with self.assertRaisesRegex(ValueError,"output integrity"):self.c.collect("common")
        self.assertEqual(self.c.status()["slot_held"],"common")
    def test_private_file_and_alias(self):
        self.assertEqual(self.path.stat().st_mode&0o777,0o600)
        with self.assertRaisesRegex(ValueError,"must differ"):release.Coordinator(self.root/"cpu.db",self.targets)
        with self.assertRaises(FileExistsError):release.Coordinator(self.path,self.targets,create=True)
if __name__=="__main__":unittest.main()
