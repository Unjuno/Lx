import copy
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from linux_cpu import Ledger,PROFILE,digest,sandbox_command,validate
from linux_cpu_setup import pins,tree_manifest,verify_pin

class LinuxCpuTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.identity=patch("linux_cpu.identity",return_value=("a"*64,{"profile":PROFILE}))
        self.identity.start();self.addCleanup(self.identity.stop)
        self.j=Ledger(self.root,self.root/"jobs.db",create=True);self.addCleanup(self.j.close)
        self.source=self.root/"job.py";self.source.write_text("print('ok')\n")
        self.req={"execution_profile":PROFILE,"origin":self.j.origin,"runtime_build":self.j.build,"request_id":"test",
                  "source":"job.py","source_sha256":digest(self.source.read_bytes()),"inputs":[],
                  "outputs":[{"name":"answer","max_bytes":8}]}
    def success(self):
        return {"exit_code":0,"stdout":"ok\n","stderr":"","stdout_truncated":False,"stderr_truncated":False,
                "call_elapsed_s":0.1,"error":None,"outputs":{"answer":b"42"}}
    def test_idempotency_export_and_independent_read(self):
        with patch("linux_cpu.execute",side_effect=lambda *args:self.success()) as f:
            r=self.j.run(self.req,self.root);self.assertEqual(r,self.j.run(self.req,self.root))
            self.assertEqual(f.call_count,1)
        k=Ledger(None,self.root/"jobs.db",read_only=True);self.addCleanup(k.close)
        self.assertEqual(k.result(r["job_id"]),r)
        p=self.root/"answer.bin";k.export(r["job_id"],"answer",p)
        self.assertEqual(p.read_bytes(),b"42")
        with self.assertRaises(FileExistsError):k.export(r["job_id"],"answer",p)
        with self.assertRaisesRegex(ValueError,"read-only"):k.run(self.req,self.root)
    def test_mismatch_rejected_before_launch(self):
        with patch("linux_cpu.execute") as f:
            for change in ({"origin":"local-linux:"+"0"*32},{"runtime_build":"0"*64},{"source_sha256":"0"*64},
                           {"outputs":[{"name":"x","max_bytes":262145}]},{"execution_profile":"native-local-v1"}):
                with self.assertRaises(ValueError):self.j.run({**self.req,**change},self.root)
            self.assertEqual(f.call_count,0)
    def test_input_hash_and_output_limits(self):
        p=self.root/"input";p.write_bytes(b"42")
        self.req["inputs"]=[{"name":"x","path":p.name,"sha256":digest(b"42")}]
        _,data,_,manifest=validate(self.req,self.root)
        self.assertEqual(data,{"x":b"42"});self.assertEqual(manifest[0]["bytes"],2)
        p.write_bytes(b"43")
        with self.assertRaisesRegex(ValueError,"input SHA"):validate(self.req,self.root)
    def test_changed_payload_conflict(self):
        with patch("linux_cpu.execute",side_effect=lambda *args:self.success()) as f:
            self.j.run(self.req,self.root)
            change=copy.deepcopy(self.req);change["outputs"][0]["max_bytes"]=9
            with self.assertRaisesRegex(ValueError,"idempotency conflict"):self.j.run(change,self.root)
            self.assertEqual(f.call_count,1)
    def test_uncertain_host_outcome_holds_slot(self):
        with patch("linux_cpu.execute",side_effect=RuntimeError("fixture unknown")) as f:
            r=self.j.run(self.req,self.root);self.assertEqual(r["code"],"host_outcome_unknown")
            self.assertFalse(r["stop_observed"]);self.assertEqual(self.j.run(self.req,self.root)["state"],"running")
            with self.assertRaisesRegex(ValueError,"slot held"):self.j.run({**self.req,"request_id":"other"},self.root)
            self.assertEqual(f.call_count,1)
    def test_terminal_commit_failure_holds_and_rolls_back(self):
        self.j.db.executescript("CREATE TRIGGER test_fail BEFORE UPDATE ON jobs BEGIN SELECT RAISE(ABORT,'fixture failure'); END;")
        with patch("linux_cpu.execute",side_effect=lambda *args:self.success()) as f:
            r=self.j.run(self.req,self.root);self.assertEqual(r["code"],"terminal_commit_failed")
            self.assertFalse(r["stop_observed"])
            self.assertEqual(self.j.db.execute("SELECT count(*) FROM blobs").fetchone()[0],0)
            self.assertEqual(self.j.run(self.req,self.root)["state"],"running")
            self.assertEqual(f.call_count,1)
    def test_corrupt_output_fails_export(self):
        with patch("linux_cpu.execute",side_effect=lambda *args:self.success()):
            r=self.j.run(self.req,self.root)
        self.j.db.execute("UPDATE blobs SET data=?",(b"43",));self.j.db.commit()
        p=self.root/"answer"
        with self.assertRaisesRegex(ValueError,"output integrity"):self.j.export(r["job_id"],"answer",p)
        self.assertFalse(p.exists())
    def test_private_ledger_no_overwrite(self):
        self.assertEqual((self.root/"jobs.db").stat().st_mode&0o777,0o600)
        with self.assertRaises(FileExistsError):Ledger(self.root,self.root/"jobs.db",create=True)
        (self.root/"jobs.db").chmod(0o644)
        with self.assertRaisesRegex(ValueError,"private"):Ledger(None,self.root/"jobs.db",read_only=True)
    def test_sandbox_command_is_bounded_and_explicit(self):
        a=sandbox_command(Path("/test-packages"),Path("/test-work"))
        for x in ("--unshare-all","--unshare-user","--disable-userns","--clearenv","--die-with-parent","--ro-bind","--tmpfs","--as=4294967296:4294967296","--cpu=60:62"):
            self.assertIn(x,a)
        self.assertNotIn("--share-net",a)
        self.assertNotIn("/home",a)
        self.assertNotIn("/workspace",a)
    def test_lock_and_tree_manifest(self):
        boot,rows=pins()
        self.assertEqual(len(rows),51);self.assertEqual(boot["name"],"pip")
        folder=self.root/"tree";folder.mkdir();p=folder/"a.whl";p.write_bytes(b"test")
        pin={"filename":"a.whl","bytes":4,"sha256":digest(b"test")}
        self.assertEqual(verify_pin(folder,pin),p.resolve())
        before=tree_manifest(folder);p.write_bytes(b"TEST")
        self.assertNotEqual(tree_manifest(folder)["tree_sha256"],before["tree_sha256"])
        with self.assertRaises(ValueError):verify_pin(folder,pin)
        (folder/"symlink").symlink_to(p)
        with self.assertRaisesRegex(ValueError,"nonregular"):tree_manifest(folder)
if __name__=="__main__":unittest.main()
