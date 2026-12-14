import copy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from linux_cpu import Ledger, PROFILE, digest
from linux_cpu_engineering import EngineeringLedger,VARIANT,pins
from linux_cpu_science import pins as science_pins
from linux_cpu_portable import prepare_plan,run,SCOPE

class EngineeringTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.identity=patch("linux_cpu_engineering.identity",return_value=("e"*64,{"variant":VARIANT}))
        self.identity.start();self.addCleanup(self.identity.stop)
        self.j=EngineeringLedger(self.root,self.root/"jobs.db",create=True);self.addCleanup(self.j.close)
        self.target={"id":"engineering","profile":PROFILE,"variant":VARIANT,"scope":SCOPE,
                     "origin":self.j.origin,"runtime_build":self.j.build}
        self.req={"schema":"lx.portable_job/v1","request_id":"fem","code":"lx_emit('answer',b'42')",
                  "requirements":[{"operation":"skfem.poisson"}],"inputs":[],
                  "outputs":[{"name":"answer","max_bytes":16}],"minimum_guest_memory_bytes":0,
                  "scratch_bytes":0,"allowed_targets":["engineering"]}
    def test_fixed_small_closure_and_shared_pins(self):
        boot,rows=pins();oldboot,old=science_pins()
        self.assertEqual(boot,oldboot);self.assertEqual(len(rows),45)
        self.assertLess(sum(r["bytes"] for r in rows),200*1024**2)
        original={r["name"].lower():r for r in old}
        for r in rows:
            if r["name"].lower() in original:self.assertEqual(r,original[r["name"].lower()])
        names={r["name"].lower() for r in rows}
        self.assertTrue({"scikit-fem","pyamg","meshio","gmpy2","python-flint","netcdf4","rasterio","salib","dask","statsmodels","control"}<=names)
        self.assertNotIn("torch",names);self.assertNotIn("jaxlib",names)
    def test_changed_shared_wheel_rejected(self):
        _,rows=pins();modified=copy.deepcopy(rows)
        r=next(r for r in modified if r["name"]=="numpy");r["sha256"]="0"*64
        with patch("linux_cpu_engineering.load_json",return_value=modified):
            with self.assertRaisesRegex(ValueError,"shared engineering wheel changed"):pins()
    def test_plan_and_review_digest(self):
        p,code=prepare_plan(self.req,self.target)
        self.assertEqual(p["state"],"requires_operator_review")
        self.assertEqual(p["target"]["variant"],VARIANT)
        self.assertIn(p["review_sha256"].encode(),code)
        self.assertEqual(prepare_plan(self.req,self.target),(p,code))
        with patch("linux_cpu.execute") as f:
            with self.assertRaisesRegex(ValueError,"review digest"):run(self.j,self.req,self.target,[],self.root,"0"*64)
            self.assertEqual(f.call_count,0)
    def test_run_retrieve_and_no_replay(self):
        p,_=prepare_plan(self.req,self.target)
        def result(*args):
            return {"exit_code":0,"stdout":"","stderr":"","stdout_truncated":False,"stderr_truncated":False,
                    "call_elapsed_s":0.1,"error":None,"outputs":{"answer":b"42"}}
        with patch("linux_cpu.execute",side_effect=result) as f:
            a=run(self.j,self.req,self.target,[],self.root,p["review_sha256"])
            b=run(self.j,self.req,self.target,[],self.root,p["review_sha256"])
            self.assertEqual(a,b);self.assertEqual(a["result"]["state"],"succeeded");self.assertEqual(f.call_count,1)
        j=Ledger(None,self.root/"jobs.db",read_only=True)
        try:
            self.assertEqual(j.result(a["result"]["job_id"]),a["result"])
            j.export(a["result"]["job_id"],"answer",self.root/"answer")
            self.assertEqual((self.root/"answer").read_bytes(),b"42")
        finally:j.close()
    def test_distinct_build_held(self):
        with patch("linux_cpu_engineering.identity",return_value=("a"*64,{})):
            with self.assertRaisesRegex(ValueError,"build changed"):EngineeringLedger(self.root,self.root/"jobs.db")
        with self.assertRaises(ValueError):EngineeringLedger(None,self.root/"jobs.db",create=True,read_only=True)
    def test_variant_bound_to_review(self):
        a,_=prepare_plan(self.req,self.target)
        b,_=prepare_plan(self.req,{**self.target,"variant":"science-plus"})
        self.assertNotEqual(a["review_sha256"],b["review_sha256"])
if __name__=="__main__":unittest.main()
