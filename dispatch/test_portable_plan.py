import copy
import json
from pathlib import Path
import tempfile
import unittest

from portable_plan import select, SITE_PROFILE, SITE_BUILD, NATIVE_BUILD, NATIVE_PROFILE
from portable_run import Portable, site_action
from native_jobs import Jobs
from workflow_plan import sha

SITE={"id":"small","profile":SITE_PROFILE,"origin":"https://example.invalid/mcp","runtime_build":SITE_BUILD,"scope":"local_candidate_test","datasets":[],"bundles":[]}
NATIVE={"id":"large","profile":NATIVE_PROFILE,"origin":"local:"+"1"*32,"runtime_build":NATIVE_BUILD,"scope":"local_native","datasets":[],"bundles":[]}
REQ={"schema":"lx.portable_job/v1","request_id":"common","code":"import numpy as np\nlx_emit('summary',str(np.array([1,2,3]).sum()).encode())",
     "requirements":[{"operation":"numpy.ndarray"}],"inputs":[],"outputs":[{"name":"summary","max_bytes":32}],
     "minimum_guest_memory_bytes":0,"scratch_bytes":0,"allowed_targets":["small","large"]}

class PortableTests(unittest.TestCase):
    def setUp(self):
        self.req=copy.deepcopy(REQ);self.targets=copy.deepcopy([SITE,NATIVE])
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.path=Path(self.temp.name)
    def test_explicit_preference_and_deterministic(self):
        a=select(self.req,self.targets)
        self.assertEqual(a,select(self.req,list(reversed(self.targets))))
        self.assertEqual(a["selected_target"],"small")
        self.assertFalse(a["hosted_verified"])
        self.req["allowed_targets"].reverse()
        b=select(self.req,self.targets)
        self.assertEqual(b["selected_target"],"large")
        self.assertNotEqual(a["workflow_sha256"],b["workflow_sha256"])
    def test_scipy_memory_scratch_and_unknown(self):
        for req_update,reason in [
            ({"requirements":[{"operation":"scipy.stats.norm.cdf"}]},"operation_not_verified:scipy.stats.norm.cdf"),
            ({"minimum_guest_memory_bytes":128*1024*1024},"guest_memory_limit"),
            ({"scratch_bytes":4096},"scratch_unavailable")]:
            r={**self.req,**req_update}
            p=select(r,self.targets)
            self.assertEqual(p["selected_target"],"large")
            self.assertEqual(p["considered"][0]["reason"],reason)
        self.req["requirements"]=[{"operation":"torch.Tensor"}]
        self.assertEqual(select(self.req,self.targets)["state"],"held")
    def test_target_build_and_authorization(self):
        self.req["allowed_targets"]=["small"]
        self.targets[0]["runtime_build"]="0"*64
        self.assertEqual(select(self.req,self.targets)["considered"][0]["reason"],"unverified_build")
        self.targets[0]["origin"]="https://l1.example.chatgpt.site/mcp"
        with self.assertRaises(ValueError):select(self.req,self.targets)
    def test_data_binding_by_range_hash_and_length(self):
        self.req["inputs"]=[{"name":"x","bytes":3,"sha256":"a"*64}]
        self.targets[1]["datasets"]=[{"name":"x","dataset_id":"b"*64,"offset":4,"length":3,"sha256":"a"*64}]
        p=select(self.req,self.targets)
        self.assertEqual(p["selected_target"],"large")
        self.assertEqual(p["considered"][0]["reason"],"input_binding_mismatch")
        self.assertEqual(p["action"]["arguments"]["inputs"]["datasets"],self.targets[1]["datasets"])
        self.targets[1]["datasets"][0]["sha256"]="c"*64
        self.assertEqual(select(self.req,self.targets)["state"],"held")
    def test_bundle_evidence_is_exact(self):
        self.req["requirements"]=[{"distribution":"textdistance","version":"4.6.3","operation":"Levenshtein"}]
        self.req["allowed_targets"]=["small"]
        self.assertEqual(select(self.req,self.targets)["state"],"held")
        from library_catalog import build_catalog
        row=next(r for r in build_catalog()["entries"] if r["distribution"]=="textdistance" and r["verdict"]=="pass")
        self.targets[0]["bundles"]=[{"format":"directory","dataset_id":row["bundle_ids"][0]}]
        self.assertEqual(select(self.req,self.targets)["selected_target"],"small")
        self.targets[0]["bundles"].append({"format":"zip","dataset_id":"f"*64})
        self.assertEqual(select(self.req,self.targets)["state"],"held")
    def test_native_dependency_evidence(self):
        from portable_plan import rows
        r=next(r for r in rows("verification-native-api-gaps.jsonl",NATIVE_BUILD,NATIVE_PROFILE) if r.get("name")=="pyDOE3")
        m=r["result"]["execution_manifest"]["dependencies"][0]
        self.req["requirements"]=[{"distribution":"pyDOE3","version":"1.0.4","operation":"factorial design"}]
        self.targets[1]["bundles"]=[{"format":m["format"],"dataset_id":m["dataset_id"]}]
        p=select(self.req,self.targets)
        self.assertEqual(p["selected_target"],"large")
        self.assertEqual(p["action"]["arguments"]["inputs"]["dependencies"][0]["sha256"],m["dataset_id"])
    def test_reservation_reopened_only_lookup_and_no_repin(self):
        path=self.path/"request.db";j=Portable(path,self.req,self.targets)
        a=j.reserve_test();j.close();self.assertEqual(a["state"],"reserved")
        k=Portable(path,self.req,self.targets)
        b=k.reserve_test();self.assertEqual(b["state"],"held")
        self.assertEqual(b["action"]["tool"],"runner_request_receipt")
        self.assertEqual(b["action"]["arguments"]["expected_fingerprint"],a["expected_fingerprint"])
        with self.assertRaisesRegex(ValueError,"not native"):k.run_native(self.path/"missing.db")
        k.close()
        self.req["allowed_targets"].reverse()
        with self.assertRaises(ValueError):Portable(path,self.req,self.targets)
    def test_collect_requires_pinned_fingerprint_and_manifest(self):
        j=Portable(self.path/"request.db",self.req,self.targets);self.addCleanup(j.close)
        a=j.reserve_test();rid=a["arguments"]["request_id"];fp=a["expected_fingerprint"]
        receipt={"site":"L1","request_id":rid,"job_id":"1"*32,"attempt_id":"2"*32,"request_fingerprint":fp,"state":"succeeded","stop_observed":True}
        result={"site":"L1","job_id":"1"*32,"attempt_id":"2"*32,"state":"succeeded","stop_observed":True,
                "execution_manifest":{"runtime_build":SITE_BUILD,"source_sha256":sha(a["arguments"]["code"]),"request_fingerprint":fp,"result_retention":"archived","limits":{"fuel":650000000},"outputs":[{"name":"summary","max_bytes":32,"mime_type":"application/octet-stream"}]},
                "result":{"exit_code":0,"stdout_truncated":False,"stderr_truncated":False,"binary_outputs":[{"name":"summary","bytes":1,"dataset_id":"c"*64,"sha256":"c"*64,"mime_type":"application/octet-stream"}]}}
        with self.assertRaisesRegex(ValueError,"payload"):j.collect_test(SITE["origin"],{**receipt,"request_fingerprint":"d"*64},result)
        bad=copy.deepcopy(result);bad["execution_manifest"]["source_sha256"]="0"*64
        with self.assertRaises(ValueError):j.collect_test(SITE["origin"],receipt,bad)
        self.assertEqual(j.collect_test(SITE["origin"],receipt,result)["state"],"completed")
        self.assertEqual(j.reserve_test()["state"],"idle_or_blocked")
        self.assertEqual(j.result()["result"],result)
        self.assertFalse(j.result()["execution_started"])
    def test_private_journal_and_unrelated_database(self):
        import sqlite3
        path=self.path/"private.db";j=Portable(path,self.req,self.targets);j.close()
        self.assertEqual(path.stat().st_mode & 0o777,0o600)
        other=self.path/"other.db"
        with sqlite3.connect(other) as db:db.execute("CREATE TABLE unrelated (x)")
        other.chmod(0o600)
        raw=other.read_bytes()
        with self.assertRaisesRegex(ValueError,"unrelated"):Portable(other,self.req,self.targets)
        self.assertEqual(other.read_bytes(),raw)
    def test_common_result_view_is_read_only(self):
        j=Portable(self.path/"result.db",self.req,self.targets);self.addCleanup(j.close)
        before=j.result();self.assertEqual(before["state"],"ready");self.assertFalse(before["execution_started"])
        self.assertEqual(j.reserve_test()["state"],"reserved")
        self.assertEqual(j.result()["state"],"unresolved")
        self.assertEqual(j.reserve_test()["action"]["tool"],"runner_request_receipt")

    def test_invalid_contract(self):
        for patch in ({"allowed_targets":["small","small"]},{"outputs":[{"name":"x","max_bytes":262145}]},{"requirements":[]},{"code":"\0"},{"scratch_bytes":True}):
            with self.assertRaises(ValueError):select({**self.req,**patch},self.targets)
    def test_wrapper_future_import_and_duplicate_guard(self):
        self.req["code"]="from __future__ import annotations\nlx_emit('summary', b'42')"
        p=select(self.req,self.targets)
        action=site_action(p)
        self.assertIn("exec(compile(",action["arguments"]["code"])
        self.assertIn("_lx_seen",action["arguments"]["code"])
        compile(action["arguments"]["code"],"<syntax-check>","exec")

if __name__=="__main__":unittest.main()
