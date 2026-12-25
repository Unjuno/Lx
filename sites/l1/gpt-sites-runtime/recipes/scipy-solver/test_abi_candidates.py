import copy
import tempfile
import subprocess
import sys
import unittest
from pathlib import Path
import abi_candidates as A
import reproduce as R

class AbiCandidatesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.meta=R.read_json("abi-candidates.json")
        cls.plan=R.read_json("patch-plan.json")
    def test_manifest_scope(self):
        self.assertTrue(A.validate(self.meta,self.plan))
        self.assertEqual(sum(len(r["required"]) for r in self.meta["numeric"]),17)
        self.assertEqual(sum(r["callCount"] for r in self.meta["callback"]),3)
    def test_wrong_provider_wire(self):
        bad=copy.deepcopy(self.meta)
        bad["providers"][0]["wire"]=[[],[]]
        with self.assertRaises(ValueError):A.validate(bad,self.plan)
    def test_wrong_source_fails_closed(self):
        for row in self.meta["numeric"]:
            with self.assertRaises(ValueError):A.numeric_source(b"wrong",row)
        for row in self.meta["callback"]:
            with self.assertRaises(ValueError):A.callback_source(b"wrong",row)
    def test_malformed_object(self):
        with self.assertRaises(ValueError):A.machine(b"\0asm\1\0\0\0",self.meta["callback"][0])
    def test_bounded_nofollow_read(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"input";p.write_bytes(b"exact")
            self.assertEqual(A.read_exact_regular(p,A.pin(b"exact")),b"exact")
            with self.assertRaises(ValueError):A.read_exact_regular(p,A.pin(b"wrong size"))
            with self.assertRaises(ValueError):A.read_exact_regular(p,cap=3)
            q=Path(d)/"link";q.symlink_to(p)
            with self.assertRaises(OSError):A.read_exact_regular(q,A.pin(b"exact"))
    def test_isolated_entrypoint(self):
        p=Path(A.__file__).resolve()
        result=subprocess.run([sys.executable,'-IB',str(p),'check-manifest'],capture_output=True,text=True,timeout=10)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn('seventeen numeric wires',result.stdout)
    def test_wrong_archive(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"bad.a";p.write_bytes(b"!<arch>\n")
            with self.assertRaises(ValueError):A.verify_providers(p,self.meta["providers"])
if __name__=="__main__":unittest.main()
