import copy
import json
from pathlib import Path
import tempfile
import unittest

from native_jobs import Jobs,digest,Rejected
from native_engine import build_id
from native_qualification import SCHEMA,compile_probe,verify_result,load_verified,run_probe
from portable_plan import select,NATIVE_PROFILE
from portable_run import Portable

class FixtureEngine:
    """Test double for ledger/selector contracts only; not scientific evidence."""
    build=build_id()
    def __init__(self):self.starts=0
    def run(self,code,inputs,specs,fuel,**kwargs):
        self.starts+=1
        return ({"exit_code":0,"termination":None,"stdout":"oracle ok\n","stderr":"",
                 "stdout_truncated":False,"stderr_truncated":False},
                {"answer":b"42"},None)

class QualificationTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.db=self.root/"jobs.db";self.path=self.root/"probe.json"
        self.engine=FixtureEngine();self.jobs=Jobs(self.db,self.engine,create=True);self.addCleanup(self.jobs.close)
        self.target={"id":"native","profile":NATIVE_PROFILE,"origin":self.jobs.origin,"runtime_build":build_id(),
                     "scope":"local_native","datasets":[],"bundles":[]}
        self.req={"schema":"lx.portable_job/v1","request_id":"test-new-operation","code":"lx_emit('answer',b'42')\nprint('oracle ok')",
                  "requirements":[{"operation":"custom.example"}],"inputs":[],"outputs":[{"name":"answer","max_bytes":16}],
                  "minimum_guest_memory_bytes":0,"scratch_bytes":0,"allowed_targets":["native"]}
        self.probe={"schema":SCHEMA,"request":self.req,"target":self.target,
                    "expected":{"stdout":"oracle ok\n","outputs":[{"name":"answer","sha256":digest(b"42"),"bytes":2}]}}
    def save(self):self.path.write_text(json.dumps(self.probe))
    def complete(self):
        spec,_=compile_probe(self.probe)
        from workflow_plan import plan
        args=plan(spec,{})["stages"][0]["arguments"]
        q=self.jobs.submit(args);self.jobs.continue_job(q["job_id"])
        self.save()
        return q["job_id"]
    def test_only_verified_record_unlocks_unknown_operation(self):
        self.assertEqual(select(self.req,[self.target])["state"],"held")
        self.save()
        with self.assertRaisesRegex(ValueError,"not passed"):select(self.req,[self.target],[(self.path,self.db)])
        self.complete()
        out=select(self.req,[self.target],[(self.path,self.db)])
        self.assertEqual(out["state"],"planned")
        self.assertEqual(out["considered"][0]["evidence"][0]["scope"],"operator_reviewed_local_behavior")
        self.assertEqual(self.engine.starts,1)
        # New source/data are not claimed to be the tested scientific result.
        req={**self.req,"request_id":"next","code":"lx_emit('answer',b'other')"}
        self.assertEqual(select(req,[self.target],[(self.path,self.db)])["state"],"planned")
        self.assertEqual(self.engine.starts,1)
    def test_scope_exact_origin_operations_bundles_scratch(self):
        self.complete();refs=[(self.path,self.db)]
        for req in ({**self.req,"requirements":[{"operation":"custom.other"}]},
                    {**self.req,"requirements":[*self.req["requirements"],{"operation":"numpy.ndarray"}]},
                    {**self.req,"scratch_bytes":1}):
            self.assertEqual(select(req,[self.target],refs)["state"],"held")
        for target in ({**self.target,"origin":"local:"+"a"*32},
                       {**self.target,"bundles":[{"format":"zip","dataset_id":"1"*64}]}):
            self.assertEqual(select(self.req,[target],refs)["state"],"held")
    def test_oracle_change_is_new_identity(self):
        self.complete()
        old=compile_probe(self.probe)[1]
        changed=copy.deepcopy(self.probe);changed["expected"]["outputs"][0]["sha256"]="0"*64
        self.assertNotEqual(old,compile_probe(changed)[1])
        self.assertEqual(verify_result(self.jobs,changed)["state"],"held")
    def test_failed_oracle_does_not_qualify(self):
        self.probe["expected"]["outputs"][0]["sha256"]="0"*64
        self.complete()
        self.assertEqual(verify_result(self.jobs,self.probe)["reason"],"output_oracle_mismatch")
        with self.assertRaisesRegex(ValueError,"not passed"):load_verified([(self.path,self.db)])
    def test_blob_integrity(self):
        self.complete()
        self.jobs.db.execute("UPDATE blobs SET data=? WHERE sha=?",(b"43",digest(b"42")));self.jobs.db.commit()
        with self.assertRaises((ValueError,Rejected)):verify_result(self.jobs,self.probe)
        self.assertEqual(self.engine.starts,1)
    def test_purged_probe_cannot_supply_evidence(self):
        job_id=self.complete()
        self.jobs.purge(job_id)
        with self.assertRaises((ValueError,Rejected)):load_verified([(self.path,self.db)])
        self.assertEqual(self.engine.starts,1)
    def test_selected_probe_is_pinned_in_portable_journal(self):
        self.complete();refs=[(self.path,self.db)]
        j=Portable(self.root/"portable.db",self.req,[self.target],refs)
        try:
            identity=json.loads(j.journal.db.execute("SELECT identity FROM portable_identity WHERE id=1").fetchone()[0])
            self.assertEqual(identity["qualification_evidence"][0]["probe_sha256"],compile_probe(self.probe)[1])
        finally:j.close()
        p2=copy.deepcopy(self.probe);p2["request"]["request_id"]="new-probe"
        self.probe=p2;self.path=self.root/"second-probe.json";self.complete()
        with self.assertRaisesRegex(ValueError,"pinned"):Portable(self.root/"portable.db",self.req,[self.target],[(self.path,self.db)])

    def test_changed_build_and_db_rejected(self):
        self.complete()
        other=Jobs(self.root/"other.db",self.engine,create=True)
        try:
            with self.assertRaisesRegex(ValueError,"wrong qualification database"):verify_result(other,self.probe)
        finally:other.close()
        x=copy.deepcopy(self.probe);x["target"]["runtime_build"]="0"*64
        with self.assertRaisesRegex(ValueError,"current native build"):compile_probe(x)
    def test_invalid_probe_contract(self):
        for patch in ({"outputs":[]},{"stdout":"x"*4001,"outputs":self.probe["expected"]["outputs"]}):
            bad={**self.probe,"expected":{**self.probe["expected"],**patch}}
            with self.assertRaises(ValueError):compile_probe(bad)
        bad=copy.deepcopy(self.probe);bad["target"]["scope"]="local_candidate_test"
        with self.assertRaises(ValueError):compile_probe(bad)
    def test_private_qualification_journal(self):
        from native_qualification import private_journal
        spec,hash_=compile_probe(self.probe)
        path=self.root/"qual.db"
        j=private_journal(path,spec,hash_);j.close()
        self.assertEqual(path.stat().st_mode&0o777,0o600)
        j=private_journal(path,spec,hash_);j.close()
        with self.assertRaisesRegex(ValueError,"pinned"):private_journal(path,spec,"0"*64)
    def test_portable_reuses_proof_and_pins_request(self):
        self.complete();refs=[(self.path,self.db)]
        p=Portable(self.root/"portable.db",self.req,[self.target],refs)
        try:self.assertEqual(p.result()["state"],"ready")
        finally:p.close()
        self.assertEqual(self.engine.starts,1)
        with self.assertRaisesRegex(ValueError,"no eligible"):Portable(self.root/"portable.db",self.req,[self.target])
    def test_fake_pass_json_is_not_a_reference(self):
        self.path.write_text(json.dumps({"state":"pass","requirements":self.req["requirements"]}))
        with self.assertRaises(ValueError):load_verified([(self.path,self.db)])

if __name__=="__main__":unittest.main()
