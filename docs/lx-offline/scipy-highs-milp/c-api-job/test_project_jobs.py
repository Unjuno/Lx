"""Offline project protocol tests. The injected dispatcher never starts a guest."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import threading
import unittest
from unittest.mock import patch

import project_jobs as p

HERE=Path(__file__).resolve().parent

class ProjectTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.fake=self.root/"not-a-wasm"
        self.fake.write_bytes(b"dispatcher test only; not executable")
        self.runtime=patch.object(p,"RUNTIME",hashlib.sha256(self.fake.read_bytes()).hexdigest())
        self.runtime.start(); self.addCleanup(self.runtime.stop)
        self.lp=HERE.parent/"lx-job/freight-lp.json"
        self.cert=HERE.parent/"lx-job/freight-lp.certificate.json"

    def stage(self,r="req-1"):
        return p.stage(self.root,r,self.lp,self.cert)

    def archive(self,path,_,mode="pass"):
        guest=path/"guest";guest.mkdir()
        start=json.loads((HERE/"lp-started.json").read_text())
        start["artifact"]=p.RUNTIME
        before=p.encoded(start)
        p.write(guest/"started.json",before)
        terminal=json.loads((HERE/"lp-terminal.json").read_text())
        terminal["started_sha256"]=p.digest(before)
        terminal["state"]=mode
        p.write(guest/"stdout.jsonl",(HERE/"lp-stdout.jsonl").read_bytes())
        p.write(guest/"stderr.log",b"")
        p.write(guest/"terminal.json",p.encoded(terminal))

    def test_hash_bound_idempotent_stage_and_conflict(self):
        self.assertEqual(self.stage(),self.stage())
        x=HERE.parent/"lx-job/freight-milp.json"
        with self.assertRaises(ValueError):p.stage(self.root,"req-1",x)
        with self.assertRaises(ValueError):self.stage("../escape")
        self.assertEqual(p.status(self.root,"unknown")["state"],"not_found")
        self.assertEqual(p.status(self.root,"req-1")["state"],"queued")

    def test_claim_prevents_concurrent_or_repeated_dispatch(self):
        self.stage()
        started=threading.Event();release=threading.Event()
        invoked=[]
        def dispatch(path,artifact):
            invoked.append(artifact)
            started.set()
            if not release.wait(5):raise AssertionError("test timeout")
            self.archive(path,artifact)
        with ThreadPoolExecutor(max_workers=2) as pool:
            first=pool.submit(p.execute,self.root,"req-1",self.fake,dispatch=dispatch)
            try:
                self.assertTrue(started.wait(5))
                self.assertEqual(p.execute(self.root,"req-1",self.fake,dispatch=dispatch)["state"],"unknown")
            finally:release.set()
            self.assertEqual(first.result()["state"],"optimal_certified")
        self.assertEqual(p.execute(self.root,"req-1",self.fake,dispatch=dispatch)["state"],"optimal_certified")
        self.assertEqual(len(invoked),1)
        result=p.status(self.root,"req-1",include=True)
        self.assertEqual(result["verified"]["certified_lower_bound"],"18457/21")
        self.assertEqual(result["stdout_json"],(HERE/"lp-stdout.jsonl").read_text())

    def test_missing_terminal_unknown_never_replayed(self):
        self.stage()
        count=[]
        def die(*_):
            count.append(1)
            raise OSError("simulated transport loss")
        self.assertEqual(p.execute(self.root,"req-1",self.fake,dispatch=die)["state"],"unknown")
        self.assertEqual(p.execute(self.root,"req-1",self.fake,dispatch=die)["state"],"unknown")
        self.assertEqual(len(count),1)

    def test_terminal_classification_and_corruption(self):
        self.stage()
        failed=p.execute(self.root,"req-1",self.fake,dispatch=lambda a,b:self.archive(a,b,mode="failed"))
        self.assertEqual(failed["state"],"failed")
        self.stage("req-2")
        self.assertEqual(p.execute(self.root,"req-2",self.fake,dispatch=self.archive)["state"],"optimal_certified")
        (p.context(self.root,"req-2")/"guest"/"stdout.jsonl").write_bytes(b"{}")
        self.assertEqual(p.status(self.root,"req-2",include=True)["state"],"unknown")

    def test_artifact_mismatch_does_not_claim(self):
        self.stage()
        self.fake.write_bytes(b"different artifact")
        with self.assertRaises(ValueError):
            p.execute(self.root,"req-1",self.fake,dispatch=lambda *_:self.fail("dispatcher started"))
        self.assertEqual(p.status(self.root,"req-1")["state"],"queued")

if __name__=="__main__":
    unittest.main()
