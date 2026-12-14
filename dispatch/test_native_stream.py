import copy
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from native_engine import build_id
from native_jobs import Jobs, digest
from native_stream import (CONFIG, RANGE, body_hash, compile_plan, prepare,
                           verify_inputs, publish_plan, open_journal, run,
                           status, export_checkpoint)

class EngineFixture:
    """Exercise ledger semantics only; real WASI has a separate acceptance."""
    build=build_id()
    def __init__(self):self.starts=0;self.fail_at=None
    def run(self,code,inputs,specs,fuel,**kwargs):
        self.starts+=1
        r={"exit_code":0,"termination":None,"stdout":"","stderr":"",
           "stdout_truncated":False,"stderr_truncated":False}
        if self.starts==self.fail_at:
            return {**r,"exit_code":1},{},"fixture_failure"
        old=int(inputs["/input-state.bin"])
        data=inputs.get("/input-x.bin",b"")
        return r,{"state":str(old+sum(data)).encode()},None

class StreamTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.engine=EngineFixture()
        self.db=self.root/"jobs.db";self.jobs=Jobs(self.db,self.engine,create=True);self.addCleanup(self.jobs.close)
        (self.root/"x.bin").write_bytes(bytes(range(1,11)))
        (self.root/"state.bin").write_bytes(b"0")
        self.config={"schema":CONFIG,"workflow_id":"test","total_records":10,"records_per_chunk":4,
            "sources":[{"name":"x","path":"x.bin","record_bytes":1,"sha256":digest(bytes(range(1,11)))}],
            "initial_state":{"path":"state.bin","sha256":digest(b"0")},
            "step_code":"lx_emit('state',b'fixture')","state_max_bytes":128,"extra_outputs":[],
            "dependencies":[],"scratch_bytes":0,"fuel":1_000_000_000}
    def make(self):return prepare(self.jobs,self.config,self.root)
    def test_partition_and_pinned_plan(self):
        p=self.make();self.assertEqual(p,self.make())
        s=compile_plan(p);self.assertEqual(len(s["steps"]),3)
        self.assertEqual([f["bytes"] for f in p["sources"][0]["chunks"]],[4,4,2])
        self.assertEqual(s["steps"][1]["datasets"][0],{"name":"state","from_step":"chunk-000","output":"state"})
        self.assertIn("LX_RECORD_START=8",s["steps"][-1]["code"])
        self.assertIn("LX_RECORD_COUNT=2",s["steps"][-1]["code"])
        self.assertIn("LX_IS_LAST=True",s["steps"][-1]["code"])
        self.assertEqual(verify_inputs(self.jobs,p)["input_bytes"],10)
        self.assertEqual(self.engine.starts,0)
    def test_restart_checkpoint_and_export(self):
        p=self.make();path=self.root/"stream.db"
        j=open_journal(path,p,create=True)
        a=run(self.jobs,j,p,2)
        self.assertEqual(a["stream"]["completed_records"],4)
        j.close();self.assertEqual(path.stat().st_mode&0o777,0o600)
        j=open_journal(path,p);self.addCleanup(j.close)
        self.assertEqual(status(j,p)["completed_chunks"],1)
        early=self.root/"partial.txt";export_checkpoint(self.jobs,j,p,early)
        self.assertEqual(early.read_bytes(),b"10")
        b=run(self.jobs,j,p,4);self.assertEqual(b["stream"]["state"],"completed")
        self.assertEqual(b["stream"]["completed_records"],10)
        dest=self.root/"result.txt";export_checkpoint(self.jobs,j,p,dest)
        self.assertEqual(dest.read_bytes(),b"55")
        self.assertEqual(run(self.jobs,j,p,4)["workflow"]["action_count"],0)
        self.assertEqual(self.engine.starts,3)
        with self.assertRaises(FileExistsError):export_checkpoint(self.jobs,j,p,dest)
    def test_failure_keeps_last_checkpoint_and_no_replay(self):
        p=self.make();j=open_journal(self.root/"stream.db",p,create=True);self.addCleanup(j.close)
        self.engine.fail_at=2
        out=run(self.jobs,j,p,6);self.assertEqual(out["stream"]["state"],"failed")
        self.assertEqual(out["stream"]["completed_records"],4)
        self.assertEqual(self.engine.starts,2)
        self.assertEqual(run(self.jobs,j,p,6)["workflow"]["action_count"],0)
        self.assertEqual(self.engine.starts,2)
        dest=self.root/"checkpoint";export_checkpoint(self.jobs,j,p,dest)
        self.assertEqual(dest.read_bytes(),b"10")
    def test_atomic_input_hash_mismatch(self):
        self.config["sources"][0]["sha256"]="0"*64
        with self.assertRaisesRegex(ValueError,"source SHA"):self.make()
        self.assertEqual(self.jobs.db.execute("SELECT count(*) FROM blobs").fetchone()[0],0)
        self.assertEqual(self.jobs.db.execute("SELECT count(*) FROM blob_pins").fetchone()[0],0)
    def test_length_error_rolls_back_all_sources(self):
        (self.root/"y.bin").write_bytes(b"short")
        self.config["sources"].append({"name":"y","path":"y.bin","record_bytes":1,"sha256":digest(b"short")})
        with self.assertRaisesRegex(ValueError,"source size"):self.make()
        self.assertEqual(self.jobs.db.execute("SELECT count(*) FROM blobs").fetchone()[0],0)
    def test_storage_failure_rolls_back(self):
        with patch("native_jobs.STORE_MAX",5):
            with self.assertRaisesRegex(ValueError,"storage_capacity"):self.make()
        self.assertEqual(self.jobs.db.execute("SELECT count(*) FROM blobs").fetchone()[0],0)
    def test_corrupt_snapshot_rejected_before_reservation(self):
        p=self.make();j=open_journal(self.root/"stream.db",p,create=True);self.addCleanup(j.close)
        part=p["sources"][0]["chunks"][1]
        self.jobs.db.execute("UPDATE blobs SET data=? WHERE sha=?",(b"abcd",part["dataset_id"]));self.jobs.db.commit()
        with self.assertRaisesRegex(ValueError,"dataset_integrity"):run(self.jobs,j,p,2)
        self.assertEqual(self.engine.starts,0)
        self.assertEqual(j.inspect()["stages"][0]["state"],"ready")
    def test_source_order_audit(self):
        p=self.make()
        p["sources"][0]["chunks"][:2]=list(reversed(p["sources"][0]["chunks"][:2]))
        p["plan_sha256"]=body_hash(p)
        with self.assertRaisesRegex(ValueError,"source snapshot mismatch"):verify_inputs(self.jobs,p)
    def test_checkpoint_only_iteration(self):
        self.config["sources"]=[];self.config["total_records"]=1000;self.config["records_per_chunk"]=400
        p=self.make();j=open_journal(self.root/"stream.db",p,create=True);self.addCleanup(j.close)
        self.assertEqual(run(self.jobs,j,p,6)["stream"]["completed_records"],1000)
        self.assertEqual(self.engine.starts,3)
    def test_bounds_and_unsupported_fields(self):
        for fields in ({"total_records":129,"records_per_chunk":1},{"state_max_bytes":RANGE+1},
                       {"records_per_chunk":RANGE+1,"total_records":RANGE+1},
                       {"extra_outputs":[{"name":"state","max_bytes":1}]},{"fuel":0}):
            bad={**self.config,**fields}
            with self.assertRaises(ValueError):prepare(self.jobs,bad,self.root)
        bad=copy.deepcopy(self.config);bad["sources"][0]["name"]="state"
        with self.assertRaises(ValueError):prepare(self.jobs,bad,self.root)
        self.assertEqual(self.jobs.db.execute("SELECT count(*) FROM blobs").fetchone()[0],0)
    def test_immutable_plan_and_journal(self):
        p=self.make();j=open_journal(self.root/"stream.db",p,create=True);j.close()
        q=copy.deepcopy(p);q["step_code"]="print(2)"
        with self.assertRaises(ValueError):compile_plan(q)
        q["plan_sha256"]=body_hash(q)
        with self.assertRaisesRegex(ValueError,"pinned"):open_journal(self.root/"stream.db",q)
        dest=self.root/"plan.json";publish_plan(p,dest)
        self.assertEqual(dest.stat().st_mode&0o777,0o600)
        self.assertEqual(json.loads(dest.read_text()),p)
        with self.assertRaises(FileExistsError):publish_plan(p,dest)
    def test_unresolved_intent_does_not_submit(self):
        p=self.make();j=open_journal(self.root/"stream.db",p,create=True);self.addCleanup(j.close)
        j.reserve()
        result=run(self.jobs,j,p,4)
        self.assertEqual(result["workflow"]["state"],"held")
        self.assertEqual(result["stream"]["state"],"held")
        self.assertEqual(self.engine.starts,0)

if __name__=="__main__":unittest.main()
