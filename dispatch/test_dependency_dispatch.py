import asyncio
import hashlib
import tempfile
import unittest
from pathlib import Path

from fleet import Ledger, registry
from test_lx import CAP

BUILD="b"*64
D="d"*64
E="e"*64
CODE="print(42)"
MANIFEST={"source_sha256":hashlib.sha256(CODE.encode()).hexdigest(),
          "runtime_build":BUILD,"request_fingerprint":"a"*64}
LIVE={**CAP, "runtime_build":BUILD, "artifact_output":{"opt_in":{"artifact":"png"}},
      "inline_dependencies":{"tool":"runner_submit_site_wasi","input":"inputs.dependency_ids",
            "runtime":"pure_python_zipimport","count":3,"native_extensions":False}}

class Dependencies(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.ledger=Ledger(Path(tmp.name)/"jobs.db")
        self.addCleanup(self.ledger.conn.close)
        self.mcp={"url":"https://l1.example.chatgpt.site/mcp","build":BUILD,"dependency_ids":[D,E]}
        self.service={"url":"https://l2.example.chatgpt.site/api/lx/jobs/v1","build":BUILD}
        self.calls=[]
    def enqueue(self, dep=None):
        j={"id":"one","code":CODE,"png":True}
        if dep is not None:
            j["dependency_ids"]=dep
        self.ledger.enqueue([j])
    def step(self, label, entry, reply, cap=LIVE):
        async def call(tool,args):
            if tool=="runner_capabilities":
                return cap
            self.calls.append((tool,args))
            return reply
        return asyncio.run(self.ledger.step(label,entry,call))
    def test_config_fails_closed(self):
        self.assertEqual(registry({"L1":self.mcp})["L1"], self.mcp)
        for entry in ({**self.service,"dependency_ids":[D]},
                      {**self.mcp,"dependency_ids":[D,D]},
                      {**self.mcp,"dependency_ids":["fake"]}):
            with self.assertRaises(ValueError):
                registry({"L2" if entry["url"]==self.service["url"] else "L1":entry})
        for deps in ([], [D,D], ["fake"], [D,E,"f"*64,"1"*64]):
            with self.assertRaises(ValueError):
                self.enqueue(deps)
    def test_claim_only_on_registered_mcp_with_live_capability_and_keep_order(self):
        self.enqueue([E,D])
        for label,entry,cap in (("L2",self.service,LIVE),("L1",{**self.mcp,"dependency_ids":[D]},LIVE),
                               ("L1",self.mcp,{**LIVE,"inline_dependencies":None})):
            self.assertEqual(self.step(label,entry,{},cap),"no_eligible_job")
            self.assertEqual(self.calls,[])
        reply={"job_id":"remote","execution_manifest":{**MANIFEST,"dependency_ids":[E,D]}}
        self.assertEqual(self.step("L1",self.mcp,reply),"accepted")
        self.assertEqual(self.calls[0][1]["inputs"],{"artifact":"png","dependency_ids":[E,D]})
    def test_wrong_or_missing_dependency_manifest_cannot_finish(self):
        self.enqueue([D,E])
        reply={"job_id":"remote","execution_manifest":{**MANIFEST,"dependency_ids":[D,E]}}
        self.assertEqual(self.step("L1",self.mcp,reply),"accepted")
        for manifest in (MANIFEST,{**MANIFEST,"dependency_ids":[E,D]}):
            self.assertEqual(self.step("L1",self.mcp,{**reply,"execution_manifest":manifest,
                   "state":"succeeded","stop_observed":True}),"held_for_result")
        self.assertEqual(self.ledger.status()[0]["state"],"active")
        self.assertEqual(self.step("L1",self.mcp,{**reply,"state":"succeeded","stop_observed":True}),"collected")
    def test_busy_retry_rechecks_registration_without_reroute(self):
        self.enqueue([D])
        self.assertEqual(self.step("L1",self.mcp,{"code":"busy"}),"busy")
        self.calls.clear()
        self.assertEqual(self.step("L1",{**self.mcp,"dependency_ids":[]},{}),"dependency_not_available_on_assigned_site")
        self.assertEqual(self.step("L2",self.service,{}),"no_eligible_job")
        self.assertEqual(self.calls,[])
