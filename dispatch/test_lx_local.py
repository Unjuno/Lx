import copy
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

import linux_cpu as lc
import native_jobs as nj
from native_engine import build_id
from lx_local import (CPU,NATIVE,BUILDS,SCHEMA,QUERY,registry,inventory,
                      recommend,operations,history,open_target,request_key,lookup)

class FakeWasi:
    build=build_id()
    def __init__(self):self.starts=0;self.output=b"42"
    def run(self,code,inputs,specs,fuel,**kwargs):
        self.starts+=1
        return ({"exit_code":0,"termination":None,"stdout":"","stderr":"",
                 "stdout_truncated":False,"stderr_truncated":False},{"answer":self.output},None)

class LocalTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.identity=patch("linux_cpu.identity",return_value=(BUILDS["engineering-v1"][0],{}))
        self.identity.start();self.addCleanup(self.identity.stop)
        self.cpu=lc.Ledger(self.root,self.root/"cpu.db",create=True);self.addCleanup(self.cpu.close)
        self.engine=FakeWasi()
        self.native=nj.Jobs(self.root/"native.db",self.engine,create=True);self.addCleanup(self.native.close)
        self.config={"schema":SCHEMA,"targets":[
            {"id":"engineering","profile":CPU,"variant":"engineering-v1","origin":self.cpu.origin,"runtime_build":self.cpu.build,"db":"cpu.db"},
            {"id":"wasi","profile":NATIVE,"variant":"wasi","origin":self.native.origin,"runtime_build":self.native.pinned_build,"db":"native.db"}]}
        self.targets=registry(self.config,self.root)
        self.source=self.root/"job.py";self.source.write_text("lx_emit('answer',b'42')\n")
        self.req={"execution_profile":CPU,"origin":self.cpu.origin,"runtime_build":self.cpu.build,
                  "request_id":"original","source":"job.py","source_sha256":lc.digest(self.source.read_bytes()),
                  "inputs":[],"outputs":[{"name":"answer","max_bytes":16}]}
        self.wreq={"execution_profile":NATIVE,"origin":self.native.origin,"runtime_build":self.native.pinned_build,
                   "request_id":"wasi-original","code":"lx_emit('answer',b'42')","inputs":{"retain_result":True,
                   "outputs":[{"name":"answer","max_bytes":16}]}}
        self.query={"schema":QUERY,"allowed_targets":["engineering","wasi"],"operations":["skfem.poisson"],
                    "source_bytes":100,"input_sizes":[],"output_sizes":[16],"memory":None,"scratch_bytes":0}
    def success(self,b=b"42"):
        return {"exit_code":0,"stdout":"","stderr":"","stdout_truncated":False,"stderr_truncated":False,
                "call_elapsed_s":0.1,"error":None,"outputs":{"answer":b}}
    def cpu_job(self,req=None,b=b"42"):
        with patch("linux_cpu.execute",return_value=self.success(b)):
            return self.cpu.run(req or self.req,self.root)
    def wasi_job(self,req=None):
        r=self.native.submit(req or self.wreq)
        return self.native.continue_job(r["job_id"])
    def test_inventory_and_readonly(self):
        r=inventory(self.targets);self.assertEqual(len(r["targets"]),2)
        self.assertFalse(r["execution_started"])
        for t in self.targets.values():
            with open_target(t) as reader:
                with self.assertRaises(sqlite3.Error):reader.db.execute("CREATE TABLE forbidden (x)")
        self.assertEqual(self.engine.starts,0)
    def test_registry_identity_and_duplicate(self):
        for patch_ in ({"origin":"local-linux:"+"0"*32},{"runtime_build":"0"*64}):
            with self.assertRaisesRegex(ValueError,"identity mismatch"):
                with open_target({**self.targets["engineering"],**patch_}):pass
        bad=copy.deepcopy(self.config);bad["targets"].append(dict(bad["targets"][0],id="duplicate"))
        with self.assertRaisesRegex(ValueError,"duplicate origin"):registry(bad,self.root)
    def test_recommend_no_autoroute_and_evidence(self):
        r=recommend(self.query,self.targets)
        self.assertIsNone(r["selected_target"]);self.assertFalse(r["execution_started"])
        self.assertEqual(r["candidates"][0]["status"],"requires_operator_review")
        self.assertIn("unverified_operation:skfem.poisson",r["candidates"][1]["reasons"])
        self.assertIn("skfem.poisson",operations(self.targets)["targets"][0]["operations"])
    def test_incompatible_memory_metrics_and_input_limits(self):
        self.query["memory"]={"metric":"guest_linear_memory","minimum_bytes":256*1024**2}
        self.query["input_sizes"]=[1024**2]
        r=recommend(self.query,self.targets)["candidates"]
        self.assertIn("incomparable_memory_metric",r[0]["reasons"])
        self.assertIn("input_limit",r[1]["reasons"])
    def test_held_slot(self):
        with patch("linux_cpu.execute",side_effect=RuntimeError("fixture held")):
            self.cpu.run(self.req,self.root)
        r=recommend(self.query,self.targets)["candidates"][0]
        self.assertIn("slot_held",r["reasons"])
    def test_cpu_exact_reuse_different_request_id(self):
        original=self.cpu_job()
        t=self.targets["engineering"]
        with open_target(t) as j:
            key=request_key(j,t,{**self.req,"request_id":"next"},self.root)
            with patch("linux_cpu.execute") as engine:
                r=lookup(j,t,key);self.assertEqual(engine.call_count,0)
            self.assertEqual(r["state"],"hit");self.assertEqual(r["job_id"],original["job_id"])
            changed={**self.req,"outputs":[{"name":"answer","max_bytes":32}]}
            self.assertEqual(lookup(j,t,request_key(j,t,changed,self.root))["state"],"miss")
            self.assertEqual(j.db.execute("SELECT count(*) FROM jobs").fetchone()[0],1)
    def test_native_exact_reuse_and_limit_change(self):
        r=self.wasi_job();t=self.targets["wasi"]
        with open_target(t) as j:
            key=request_key(j,t,{**self.wreq,"request_id":"next"},self.root)
            hit=lookup(j,t,key)
            self.assertEqual(hit["job_id"],r["job_id"]);self.assertEqual(hit["verified_outputs"][0]["sha256"],nj.digest(b"42"))
            changed=copy.deepcopy(self.wreq);changed["inputs"]["fuel"]=1
            self.assertEqual(lookup(j,t,request_key(j,t,changed,self.root))["state"],"miss")
        self.assertEqual(self.engine.starts,1)
    def test_conflicting_result_not_reused(self):
        self.cpu_job();self.cpu_job({**self.req,"request_id":"second"},b=b"43")
        t=self.targets["engineering"]
        with open_target(t) as j:
            r=lookup(j,t,request_key(j,t,self.req,self.root))
            self.assertEqual(r["state"],"conflicting_results");self.assertNotIn("job_id",r)
    def test_corrupted_blob_not_reused(self):
        self.cpu_job()
        self.cpu.db.execute("UPDATE blobs SET data=?",(b"43",));self.cpu.db.commit()
        t=self.targets["engineering"]
        with open_target(t) as j:
            with self.assertRaisesRegex(ValueError,"output integrity"):
                lookup(j,t,request_key(j,t,self.req,self.root))
    def test_native_purged_not_reused_and_history(self):
        r=self.wasi_job();self.native.purge(r["job_id"]);t=self.targets["wasi"]
        with open_target(t) as j:
            self.assertEqual(lookup(j,t,request_key(j,t,self.wreq,self.root))["state"],"miss")
            self.assertEqual(history(j,t)["jobs"][0]["retention"],"purged")
        self.assertEqual(self.engine.starts,1)
    def test_native_input_and_dependency_bytes_rechecked(self):
        data=self.native.put(b"42")
        req=copy.deepcopy(self.wreq);req["inputs"]["datasets"]=[{"name":"x","dataset_id":data["dataset_id"],"offset":0,"length":2,"sha256":nj.digest(b"42")}]
        self.wasi_job(req);t=self.targets["wasi"]
        with open_target(t) as j:key=request_key(j,t,req,self.root)
        self.native.db.execute("UPDATE blobs SET data=? WHERE sha=?",(b"43",data["dataset_id"]));self.native.db.commit()
        with open_target(t) as j:
            with self.assertRaisesRegex(ValueError,"dataset_integrity"):lookup(j,t,key)
    def test_history_pagination(self):
        self.cpu_job();self.cpu_job({**self.req,"request_id":"next"})
        with open_target(self.targets["engineering"]) as j:
            a=history(j,self.targets["engineering"],1)
            b=history(j,self.targets["engineering"],1,a["next_before"])
            self.assertNotEqual(a["jobs"][0]["job_id"],b["jobs"][0]["job_id"])
            self.assertIsNone(b["next_before"])
    def test_changed_origin_and_no_cross_target_reuse(self):
        self.cpu_job()
        with open_target(self.targets["engineering"]) as j:key=request_key(j,self.targets["engineering"],self.req,self.root)
        self.wasi_job()
        with open_target(self.targets["wasi"]) as j:self.assertEqual(lookup(j,self.targets["wasi"],key)["state"],"miss")

if __name__=="__main__":unittest.main()
