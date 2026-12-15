import copy
from pathlib import Path
import tempfile
import unittest
from workflow_plan import plan
from workflow_journal import Journal
from test_workflow_plan import SPEC, ORIGIN, ART, receipt, row

class JournalTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path=Path(self.temp.name)/"workflow.db"
        self.spec=copy.deepcopy(SPEC)
    def open(self):
        j=Journal(self.path,self.spec);self.addCleanup(j.close);return j
    def test_reserve_survives_restart_and_never_resubmits(self):
        j=self.open();a=j.reserve()
        self.assertEqual(a["state"],"reserved")
        k=self.open();b=k.reserve()
        self.assertEqual(b["state"],"held")
        self.assertEqual(b["action"]["tool"],"runner_request_receipt")
        self.assertEqual(b["action"]["arguments"]["request_id"],a["arguments"]["request_id"])
    def test_receipt_result_identity_and_next_stage(self):
        j=self.open();a=j.reserve();sid=a["stage"]
        self.assertEqual(sid,"first")
        r=receipt(self.spec,sid)
        with self.assertRaises(ValueError):j.save_receipt(sid,"https://other.invalid/mcp",r["receipt"])
        with self.assertRaises(ValueError):j.save_receipt(sid,ORIGIN,{"code":"receipt_not_found"})
        j.save_receipt(sid,ORIGIN,r["receipt"])
        self.assertEqual(self.open().reserve()["action"]["tool"],"runner_result")
        bad=copy.deepcopy(r["result"]);bad["execution_manifest"]["runtime_build"]="d"*64
        with self.assertRaises(ValueError):j.save_result(sid,ORIGIN,bad)
        self.assertEqual(j.save_result(sid,ORIGIN,r["result"])["state"],"completed")
        p=j.inspect();self.assertEqual(row(p,"second")["arguments"]["dataset_id"],ART)
        self.assertEqual(j.reserve()["stage"],"independent")
    def test_concurrent_reserve_single_intent(self):
        from concurrent.futures import ThreadPoolExecutor
        def run(_):
            j=Journal(self.path,self.spec)
            try:return j.reserve()["state"]
            finally:j.close()
        with ThreadPoolExecutor(max_workers=4) as pool:
            results=list(pool.map(run,range(8)))
        self.assertEqual(results.count("reserved"),1)
        self.assertEqual(results.count("held"),7)

    def test_spec_pinned_and_receipt_conflict(self):
        j=self.open();sid=j.reserve()["stage"];r=receipt(self.spec,sid)
        j.save_receipt(sid,ORIGIN,r["receipt"])
        bad=copy.deepcopy(r["receipt"]);bad["job_id"]="9"*32
        with self.assertRaises(ValueError):j.save_receipt(sid,ORIGIN,bad)
        other=copy.deepcopy(self.spec);other["workflow_id"]="different"
        with self.assertRaises(ValueError):Journal(self.path,other)
    def test_named_join_and_large_limits(self):
        s=copy.deepcopy(self.spec)
        s["steps"][0]["artifact_limit"]=262144
        s["steps"][2]["artifact"]="binary"
        s["steps"][1].pop("dataset")
        s["steps"][1]["needs"]=["first","independent"]
        s["steps"][1]["datasets"]=[{"name":"left","from_step":"first"},{"name":"right","from_step":"independent"}]
        a=receipt(s,"first");a["result"]["execution_manifest"]["artifact"]["max_bytes"]=262144
        a["result"]["result"]["binary_artifact"]["bytes"]=262144
        b=receipt(s,"independent")
        p=plan(s,{"first":a,"independent":b});q=row(p,"second")
        self.assertEqual(q["state"],"ready")
        self.assertEqual(q["tool"],"runner_submit_site_wasi")
        self.assertEqual([d["length"] for d in q["arguments"]["inputs"]["datasets"]],[262144,7])
        self.assertEqual([d["name"] for d in q["arguments"]["inputs"]["datasets"]],["left","right"])
        self.assertTrue(all(d["sha256"]==ART for d in q["arguments"]["inputs"]["datasets"]))
        s["steps"][1]["datasets"][1]["name"]="left"
        with self.assertRaises(ValueError):plan(s,{})
if __name__=="__main__":unittest.main()
