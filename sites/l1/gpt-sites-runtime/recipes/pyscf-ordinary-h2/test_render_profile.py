import hashlib
import argparse
import tempfile
from pathlib import Path
import unittest
import render_profile as p

class RenderProfileTests(unittest.TestCase):
    def row(self, old, new, ops):
        return {"old":[p.pin(old),p.git_blob(old)],"new":[p.pin(new),p.git_blob(new)],
                "operations":[{"offset":a,"oldBytes":len(b),"oldSHA256":hashlib.sha256(b).hexdigest(),"replacement":c}
                              for a,b,c in ops]}
    def test_byte_offsets_utf8_and_exact_inverse(self):
        old="\u03b1abc!".encode();new="\u03b1XYZ?".encode()
        row=self.row(old,new,[(2,b"abc","XYZ"),(5,b"!","?")])
        self.assertEqual(p.apply_one(old,row),new)
    def test_wrong_segment_or_whole_pin(self):
        b=b"abc";r=self.row(b,b"axc",[(1,b"x","x")])
        with self.assertRaises(p.Hold):p.apply_one(b,r)
        r=self.row(b,b"axc",[(1,b"b","x")])
        with self.assertRaises(p.Hold):p.apply_one(b"abcd",r)
    def test_out_of_range_intermediate(self):
        b=b"abc";r=self.row(b,b"zz",[(0,b"ab","z"),(1,b"bc","z")])
        with self.assertRaises(p.Hold):p.apply_one(b,r)
    def test_sequential_variable_length_and_nonmonotonic_coordinates(self):
        b=b"abc";r=self.row(b,b"ZLONGQ",[(1,b"b","LONG"),(0,b"a","Z"),(5,b"c","Q")])
        self.assertEqual(p.apply_one(b,r),b"ZLONGQ")
    def test_safe_paths_and_roster(self):
        self.assertEqual(p.safe("pyscf/lib/config.h"),("pyscf","lib","config.h"))
        for n in ("../a","/a","a/../b","a//b"):
            with self.assertRaises(p.Hold):p.safe(n)
        x=p.load_lock()
        self.assertEqual((len(x["roles"]),sum(len(r["operations"]) for r in x["roles"])),(11,43))
        self.assertEqual(len(x["remainingPrivateSourcePrerequisites"]),6)

    def test_complete_synthetic_render_tree_and_notice_readback(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); pyscf=root/"pyscf"; cint=root/"libcint"
            pyscf.mkdir();cint.mkdir()
            old=b"abc";new=b"aXYZc";row=self.row(old,new,[(1,b"b","XYZ")])
            row.update({"sourceGroup":"pyscf","source":"one.c","privatePrerequisite":"pyscf/source/one.c","kind":"stock-derivative"})
            (pyscf/"one.c").write_bytes(old)
            notice=b"synthetic notice"
            (pyscf/"LICENSE").write_bytes(notice)
            lock={"roles":[row],"licenses":[{"sourceGroup":"pyscf","source":"LICENSE","output":"notices/license","pin":p.pin(notice),"git":p.git_blob(notice)}],
                  "remainingPrivateSourcePrerequisites":[],"externalPrerequisites":[]}
            out=root/"new"
            result=p.render(argparse.Namespace(pyscf_root=pyscf,libcint_root=cint,output=out),lock)
            self.assertEqual((out/"pyscf/source/one.c").read_bytes(),new)
            self.assertEqual((out/"notices/license").read_bytes(),notice)
            self.assertFalse(result["linked"])
            self.assertTrue((out/"CHANGES.md").is_file())
            with self.assertRaises(p.Hold):
                p.render(argparse.Namespace(pyscf_root=pyscf,libcint_root=cint,output=out),lock)

    def test_synthetic_render_source_tamper_never_creates_output(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); pyscf=root/"pyscf"; cint=root/"libcint"
            pyscf.mkdir();cint.mkdir()
            old=b"abc";new=b"axc";row=self.row(old,new,[(1,b"b","x")])
            row.update({"sourceGroup":"pyscf","source":"one.c","privatePrerequisite":"pyscf/source/one.c","kind":"stock-derivative"})
            (pyscf/"one.c").write_bytes(b"abd")
            out=root/"new";lock={"roles":[row],"licenses":[],"remainingPrivateSourcePrerequisites":[],"externalPrerequisites":[]}
            with self.assertRaises(p.Hold):
                p.render(argparse.Namespace(pyscf_root=pyscf,libcint_root=cint,output=out),lock)
            self.assertFalse(out.exists())

if __name__=="__main__":unittest.main()
