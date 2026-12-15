import copy
import unittest

from workflow_plan import plan, sha

BUILD="a"*64
ORIGIN="https://example.invalid/mcp"
ART="b"*64
SPEC={"workflow_id":"test","origin":ORIGIN,"runtime_build":BUILD,"steps":[
 {"id":"first","code":"print(1)","artifact":"binary"},
 {"id":"second","code":"print(2)","needs":["first"],"dataset":{"from_step":"first"}},
 {"id":"independent","code":"print(3)"},
]}

def row(p,sid):
    return next(s for s in p["stages"] if s["id"]==sid)

def receipt(spec,sid):
    s=next(s for s in spec["steps"] if s["id"]==sid)
    q=row(plan(spec,{}),sid)
    request_id=q["request_id"]
    result={"state":"succeeded","job_id":"1"*32,"attempt_id":"2"*32,"stop_observed":True,
     "execution_manifest":{"request_fingerprint":"c"*64,"runtime_build":BUILD,"source_sha256":sha(s["code"]),
     "result_retention":"archived","limits":{"fuel":650000000},"artifact":{"mime_type":"application/octet-stream","max_bytes":65536}},
     "result":{"exit_code":0,"stdout_truncated":False,"stderr_truncated":False,
       "binary_artifact":{"dataset_id":ART,"sha256":ART,"bytes":7,"mime_type":"application/octet-stream"}}}
    r={"request_id":request_id,"request_fingerprint":"c"*64,"job_id":"1"*32,"attempt_id":"2"*32,"state":"succeeded","stop_observed":True}
    return {"origin":ORIGIN,"request_id":request_id,"receipt":r,"result":result}

class Planner(unittest.TestCase):
    def test_ready_and_blocked(self):
        p=plan(SPEC,{})
        self.assertEqual(row(p,"first")["state"],"ready")
        self.assertEqual(row(p,"independent")["state"],"ready")
        self.assertEqual(row(p,"second")["state"],"blocked")
        self.assertEqual(p["single_site_active_slots"],1)
        self.assertEqual(p["network_calls"],0)
        self.assertEqual(p,plan(copy.deepcopy(SPEC),{}))

    def test_completed_handoff(self):
        p=plan(SPEC,{"first":receipt(SPEC,"first")})
        self.assertEqual(row(p,"first")["state"],"completed")
        nxt=row(p,"second")
        self.assertEqual(nxt["state"],"ready")
        self.assertEqual(nxt["tool"],"runner_dataset_run")
        self.assertEqual(nxt["arguments"]["dataset_id"],ART)
        self.assertEqual(nxt["arguments"]["length"],7)
        self.assertTrue(nxt["arguments"]["inputs"]["retain_result"])

    def test_uncertain_receipt_only_no_replay(self):
        r=receipt(SPEC,"first");r.pop("result")
        p=plan(SPEC,{"first":r})
        self.assertEqual(row(p,"first")["tool"],"runner_request_receipt")
        self.assertEqual(row(p,"second")["state"],"blocked")
        self.assertEqual(row(p,"independent")["state"],"waiting_for_slot_evidence")

    def test_mismatch_and_truncated(self):
        for field in ("runtime_build","source_sha256","request_fingerprint"):
            r=receipt(SPEC,"first");r["result"]["execution_manifest"][field]="d"*64
            p=plan(SPEC,{"first":r});self.assertEqual(row(p,"first")["state"],"mismatched");self.assertEqual(row(p,"second")["state"],"blocked")
        r=receipt(SPEC,"first");r["result"]["result"]["stdout_truncated"]=True
        self.assertEqual(row(plan(SPEC,{"first":r}),"first")["state"],"incomplete")
        r=receipt(SPEC,"first");r["origin"]="https://other.invalid/mcp"
        self.assertEqual(row(plan(SPEC,{"first":r}),"first")["state"],"mismatched")

    def test_cycle_and_bad_source(self):
        for update in ({"needs":["second"]},{"dataset":{"from_step":"independent"}},{"code":"\0"},{"dependency_ids":["x"]}):
            s=copy.deepcopy(SPEC);s["steps"][0].update(update)
            with self.assertRaises(ValueError):plan(s,{})

    def test_directory_identity(self):
        s=copy.deepcopy(SPEC);s["steps"][0]["directory_dependency_id"]="d"*64
        p=plan(s,{});self.assertEqual(row(p,"first")["arguments"]["inputs"]["directory_dependency_id"],"d"*64)
        r=receipt(s,"first")
        self.assertEqual(row(plan(s,{"first":r}),"first")["state"],"mismatched")
        r["result"]["execution_manifest"]["directory_dependency_id"]="d"*64
        self.assertEqual(row(plan(s,{"first":r}),"first")["state"],"completed")
        s["steps"][0]["dependency_ids"]=["1"*64,"2"*64,"3"*64]
        with self.assertRaises(ValueError):plan(s,{})

    def test_multiple_named_outputs_join(self):
        s=copy.deepcopy(SPEC);s["steps"][0].pop("artifact")
        s["steps"][0]["outputs"]=[{"name":"x","max_bytes":16},{"name":"y","max_bytes":32}]
        s["steps"][1].pop("dataset");s["steps"][1]["datasets"]=[{"name":"left","from_step":"first","output":"x"},{"name":"right","from_step":"first","output":"y"}]
        r=receipt(s,"first");m=r["result"]["execution_manifest"];m.pop("artifact");m["outputs"]=[{"name":x["name"],"mime_type":"application/octet-stream","max_bytes":x["max_bytes"]} for x in s["steps"][0]["outputs"]]
        result=r["result"]["result"];item=result.pop("binary_artifact");result["binary_outputs"]=[{"name":"x",**item},{"name":"y",**item,"dataset_id":"e"*64,"sha256":"e"*64,"bytes":20}]
        q=row(plan(s,{"first":r}),"second");self.assertEqual(q["state"],"ready")
        self.assertEqual([x["dataset_id"] for x in q["arguments"]["inputs"]["datasets"]],[ART,"e"*64])
        self.assertEqual([x["length"] for x in q["arguments"]["inputs"]["datasets"]],[7,20])
        result["binary_outputs"].pop();self.assertEqual(row(plan(s,{"first":r}),"first")["state"],"incomplete")
        s["steps"][1]["datasets"][1]["output"]="missing"
        with self.assertRaises(ValueError):plan(s,{})

    def test_failed_job_never_replayed(self):
        r=receipt(SPEC,"first")
        r["receipt"]["state"]=r["result"]["state"]="failed"
        p=plan(SPEC,{"first":r})
        self.assertEqual(row(p,"first")["state"],"failed")
        self.assertNotIn("tool",row(p,"first"))
        self.assertEqual(row(p,"second")["state"],"blocked")

if __name__=="__main__":unittest.main()
