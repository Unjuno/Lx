import copy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from linux_cpu import Ledger,PROFILE,digest
from linux_cpu_science import ScienceLedger,VARIANT,pins
from linux_cpu_setup import pins as base_pins
from linux_cpu_portable import prepare_plan,run,SCOPE

class SciencePlusTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.identity=patch("linux_cpu_science.identity",return_value=("a"*64,{"variant":VARIANT}))
        self.identity.start();self.addCleanup(self.identity.stop)
        self.j=ScienceLedger(self.root,self.root/"jobs.db",create=True);self.addCleanup(self.j.close)
        self.t={"id":"plus","profile":PROFILE,"variant":VARIANT,"scope":SCOPE,
                "origin":self.j.origin,"runtime_build":self.j.build}
        self.req={"schema":"lx.portable_job/v1","request_id":"test","code":"from __future__ import annotations\nlx_emit('answer',b'42')",
                  "requirements":[{"operation":"custom.reviewed"}],"inputs":[],"outputs":[{"name":"answer","max_bytes":16}],
                  "minimum_guest_memory_bytes":0,"scratch_bytes":0,"allowed_targets":["plus"]}
    def mock_result(self):
        return {"exit_code":0,"stdout":"","stderr":"","stdout_truncated":False,"stderr_truncated":False,
                "call_elapsed_s":0.1,"error":None,"outputs":{"answer":b"42"}}
    def test_base_pins_unchanged(self):
        b,base=base_pins();boot,all_=pins()
        self.assertEqual(boot,b)
        self.assertEqual(len(base),51);self.assertEqual(len(all_),85)
        for r in base:self.assertIn(r,all_)
    def test_plan_deterministic_and_no_automatic_execution(self):
        p,src=prepare_plan(self.req,self.t)
        self.assertEqual((p,src),prepare_plan(copy.deepcopy(self.req),copy.deepcopy(self.t)))
        self.assertEqual(p["state"],"requires_operator_review")
        self.assertEqual(p["operation_compatibility"],"not_inferred")
        compile(src,"<syntax>","exec")
        self.assertEqual(self.j.db.execute("SELECT count(*) FROM jobs").fetchone()[0],0)
    def test_review_mismatch_no_start(self):
        p,_=prepare_plan(self.req,self.t)
        changed={**self.req,"code":"print(2)"}
        with patch("linux_cpu.execute") as f:
            with self.assertRaisesRegex(ValueError,"review digest"):run(self.j,changed,self.t,[],self.root,p["review_sha256"])
            self.assertEqual(f.call_count,0)
    def test_invalid_target_and_wasi_resources(self):
        for r,t in (({**self.req,"allowed_targets":["plus","other"]},self.t),
                    (self.req,{**self.t,"scope":"remote"}),
                    ({**self.req,"minimum_guest_memory_bytes":1},self.t),
                    ({**self.req,"scratch_bytes":1},self.t)):
            with self.assertRaises(ValueError):prepare_plan(r,t)
    def test_ledger_mismatch(self):
        other={**self.t,"origin":"local-linux:"+"0"*32}
        p,_=prepare_plan(self.req,other)
        with patch("linux_cpu.execute") as f:
            with self.assertRaisesRegex(ValueError,"target mismatch"):run(self.j,self.req,other,[],self.root,p["review_sha256"])
            self.assertEqual(f.call_count,0)
    def test_input_hash_snapshot(self):
        (self.root/"input").write_bytes(b"42")
        self.req["inputs"]=[{"name":"x","bytes":2,"sha256":digest(b"42")}]
        p,_=prepare_plan(self.req,self.t);bindings=[{"name":"x","path":"input"}]
        def checked(home,code,inputs,specs):
            self.assertEqual(inputs,{"x":b"42"});self.assertIn(p["review_sha256"],code)
            return self.mock_result()
        with patch("linux_cpu.execute",side_effect=checked) as f:
            r=run(self.j,self.req,self.t,bindings,self.root,p["review_sha256"])
            self.assertEqual(r["result"]["state"],"succeeded")
            self.assertEqual(run(self.j,self.req,self.t,bindings,self.root,p["review_sha256"]),r)
            (self.root/"input").write_bytes(b"43")
            with self.assertRaisesRegex(ValueError,"input identity"):run(self.j,self.req,self.t,bindings,self.root,p["review_sha256"])
            self.assertEqual(f.call_count,1)
    def test_review_metadata_changes_idempotency(self):
        p,_=prepare_plan(self.req,self.t)
        with patch("linux_cpu.execute",side_effect=lambda *a:self.mock_result()) as f:
            run(self.j,self.req,self.t,[],self.root,p["review_sha256"])
            changed={**self.req,"requirements":[{"operation":"another.reviewed"}]}
            q,_=prepare_plan(changed,self.t)
            with self.assertRaisesRegex(ValueError,"idempotency conflict"):run(self.j,changed,self.t,[],self.root,q["review_sha256"])
            self.assertEqual(f.call_count,1)
    def test_read_only_compatible_ledger(self):
        p,_=prepare_plan(self.req,self.t)
        with patch("linux_cpu.execute",side_effect=lambda *a:self.mock_result()):
            r=run(self.j,self.req,self.t,[],self.root,p["review_sha256"])["result"]
        reader=Ledger(None,self.root/"jobs.db",read_only=True)
        try:
            self.assertEqual(reader.result(r["job_id"]),r)
            reader.export(r["job_id"],"answer",self.root/"answer")
            self.assertEqual((self.root/"answer").read_bytes(),b"42")
        finally:reader.close()
        with patch("linux_cpu_science.identity",return_value=("b"*64,{})):
            with self.assertRaisesRegex(ValueError,"build changed"):ScienceLedger(self.root,self.root/"jobs.db")
if __name__=="__main__":unittest.main()
