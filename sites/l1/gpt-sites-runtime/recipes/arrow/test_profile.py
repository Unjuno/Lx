import hashlib
import json
from pathlib import Path
import unittest
import apply_profile as ap

class ProfilePatchTests(unittest.TestCase):
    def test_exact_locked_role_scope(self):
        p=json.loads(ap.LOCK.read_text(encoding="utf-8"))
        self.assertEqual(p["schema"],"lx.arrow20.wasip1-source-profile/v1")
        self.assertEqual(len(p["roles"]),8)
        self.assertEqual(sum(len(r["operations"]) for r in p["roles"]),34)
        produced={}
        for row in p["roles"]:
            ap.rel(row["path"])
            ap.rel(row["input"])
            if row["input"].startswith("integrated/"):
                self.assertEqual(produced[row["input"]],row["old"])
            length=row["old"][0]
            for op in row["operations"]:
                self.assertGreaterEqual(op["offset"],0)
                self.assertGreaterEqual(op["oldSize"],0)
                self.assertLessEqual(op["offset"]+op["oldSize"],length)
                self.assertEqual(len(op["oldSHA256"]),64)
                length+=len(op["replacement"].encode("utf-8"))-op["oldSize"]
            self.assertEqual(length,row["new"][0])
            produced[row["path"]]=row["new"]

    def test_byte_exact_fixture(self):
        old=b"// license header\n\noriginal\n"
        new=b"// license header\n\nmodified\n"
        offset=old.index(b"original")
        row={"path":"integrated/example.cc","old":ap.pin(old),"new":ap.pin(new),
             "operations":[{"offset":offset,"oldSize":8,
                            "oldSHA256":hashlib.sha256(b"original").hexdigest(),
                            "replacement":"modified"}]}
        self.assertEqual(ap.apply_bytes(old,row),new)
        with self.assertRaises(ValueError):
            ap.apply_bytes(old+b"changed",row)
        row["operations"][0]["oldSHA256"]="0"*64
        with self.assertRaises(ValueError):
            ap.apply_bytes(old,row)

    def test_paths_and_public_attribution(self):
        for p in ("/abs","../bad","a/../b","a//b","a\\b"):
            with self.subTest(p=p),self.assertRaises(ValueError):
                ap.rel(p)
        for n,expected in ap.LICENSE_PINS.items():
            self.assertEqual(ap.pin(ap.LOCK.with_name(n).read_bytes()),expected)
        text=ap.LOCK.with_name("PROFILE_CHANGES.md").read_text(encoding="utf-8")
        self.assertIn("Modified source",text)
        self.assertIn("Apache Arrow 20.0.0",text)

if __name__=="__main__":
    unittest.main()
