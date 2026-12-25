import hashlib
import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest
import os
import sys

import arrow_recipe as ar

def bytes_pin(b):
    return [len(b), hashlib.sha256(b).hexdigest()]

def git_blob(b):
    return hashlib.sha1(b"blob " + str(len(b)).encode() + b"\0" + b).hexdigest()

class ArrowRecipeTests(unittest.TestCase):
    def test_exact_rosters(self):
        l = ar.LOCK
        self.assertEqual((len(l["host"]), len(l["cpython"]), len(l["numpy"])), (291, 264, 26))
        self.assertEqual((len(l["contexts"]["lib"]),len(l["contexts"]["extensions"])), (25,26))
        self.assertEqual((len(l["generatedRoles"]),len(l["helperRoles"])),(6,5))
        self.assertEqual(len(l["generated"]),8)
        self.assertNotIn("-DARROW_PYTHON_EXPORTING",l["compilerFlags"])
        self.assertIn("-fwasm-exceptions",l["compilerFlags"])

    def test_paths(self):
        self.assertEqual(ar.relative_name("pyarrow/lib.pyx").as_posix(),"pyarrow/lib.pyx")
        for x in ("/abs","../bad","good/../bad","a//b","a\\b","a:b"):
            with self.subTest(x=x), self.assertRaises(ValueError):
                ar.relative_name(x)

    def test_hash_and_reject_change(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d); (p/"x").write_bytes(b"fixed")
            self.assertEqual(ar.verify_file(p,"x",bytes_pin(b"fixed")),p/"x")
            with self.assertRaises(ValueError):
                ar.verify_file(p,"x",bytes_pin(b"wrong"))

    def test_named_file_no_symlink(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); (p/"x").write_bytes(b"x"); (p/"y").symlink_to(p/"x")
            with self.assertRaises(ValueError):
                ar.verify_file(p,"y",bytes_pin(b"x"))

    def test_fresh_output(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"out"; self.assertEqual(ar.new_root(p),p)
            with self.assertRaises(ValueError):
                ar.new_root(p)

    def test_context_uses_exact_profile(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); source=p/"base"; profile=p/"profile"
            sp=source/"python/pyarrow"; sp.mkdir(parents=True)
            pp=profile/"integrated/python/pyarrow"; pp.mkdir(parents=True)
            (sp/"x.pyx").write_bytes(b"x"); (pp/"error.pxi").write_bytes(b"y")
            out=p/"context"
            ar.stage_context(source,profile,out,[
                ["pyarrow/x.pyx",bytes_pin(b"x"),git_blob(b"x"),"restored-official"],
                ["pyarrow/error.pxi",bytes_pin(b"y"),git_blob(b"y"),"restored-profile"]])
            self.assertEqual((out/"pyarrow/error.pxi").read_bytes(),b"y")

    def test_tar_selected_and_traversal(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); tar=p/"a.tar.gz"; out=p/"selected";out.mkdir()
            with tarfile.open(tar,"w:gz") as z:
                for n,v in (("arrow/cpp/src/x.h",b"x"),("arrow/unrelated/y",b"y")):
                    i=tarfile.TarInfo(n);i.size=len(v);z.addfile(i,io.BytesIO(v))
            self.assertEqual(ar.selected_tar(tar,out),(1,1))
            self.assertEqual((out/"cpp/src/x.h").read_bytes(),b"x")
            self.assertFalse((out/"unrelated").exists())
            bad=p/"bad.tar.gz"
            with tarfile.open(bad,"w:gz") as z:
                i=tarfile.TarInfo("arrow/cpp/../../escape");i.size=1;z.addfile(i,io.BytesIO(b"x"))
            with self.assertRaises(ValueError):
                ar.selected_tar(bad,out)

    def test_dependency_roots(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); inputs=p/"in";inputs.mkdir()
            src=inputs/"x.cc";src.write_bytes(b"x")
            dep=p/"x.d";obj=p/"x.o";dep.write_text(str(obj)+": "+str(src)+"\n")
            self.assertEqual(ar.dep_roles(dep,src,obj,p,{"source":inputs}),
                             [["source","x.cc",bytes_pin(b"x")]])
            unknown=p/"foreign.h";unknown.write_bytes(b"bad")
            dep.write_text(str(obj)+": "+str(src)+" "+str(unknown)+"\n")
            with self.assertRaises(ValueError):
                ar.dep_roles(dep,src,obj,p,{"source":inputs})

    def test_archive_dependency_member(self):
        raw=io.BytesIO()
        with tarfile.open(fileobj=raw,mode="w:gz") as z:
            i=tarfile.TarInfo("arrow/cpp/src/x.h");i.size=1;z.addfile(i,io.BytesIO(b"x"))
        self.assertEqual(ar.verify_source_dependency_members(raw.getvalue(),{"cpp/src/x.h":bytes_pin(b"x")}),1)
        with self.assertRaises(ValueError):
            ar.verify_source_dependency_members(raw.getvalue(),{"cpp/src/x.h":bytes_pin(b"y")})

    @unittest.skipUnless(sys.platform.startswith("linux") and os.uname().machine=="x86_64",
                         "measured offline child profile is Linux x86_64")
    def test_offline_child_policy(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            script=("import socket,resource\n"
                    "assert resource.getrlimit(resource.RLIMIT_CPU)[0] <= 180\n"
                    "assert resource.getrlimit(resource.RLIMIT_AS)[0] <= 4*1024**3\n"
                    "try:\n socket.socket()\nexcept PermissionError:\n print('socket-denied')\n"
                    "else:\n raise AssertionError('socket allowed')\n")
            rc=ar.run_child([sys.executable,"-I","-B","-S","-c",script],p,p/"stdout",p/"stderr",5)
            self.assertEqual(rc,0)
            self.assertEqual((p/"stdout").read_text().strip(),"socket-denied")

    def test_manifest_privacy(self):
        for file in ("recipe.json","inputs.lock.json"):
            text=(ar.HERE/file).read_text()
            json.loads(text)
            def visit(value):
                if isinstance(value, dict):
                    for key, item in value.items():
                        visit(key); visit(item)
                elif isinstance(value, list):
                    for item in value: visit(item)
                elif isinstance(value, str):
                    self.assertFalse(value.startswith("/") or "\\" in value)
            visit(json.loads(text))

if __name__ == "__main__":
    unittest.main()
