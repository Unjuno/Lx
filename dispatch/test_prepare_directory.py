import hashlib
import json
from pathlib import Path
import struct
import tempfile
import unittest
from zipfile import ZipFile
from prepare_directory import encode_directory,prepare,MAX_CONTAINER
from resolve_wheels import prepare as prepare_zip

class DirectoryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
    def wheel(self,name,requires=(),extra=None):
        path=self.root/(name+"-1.0-py3-none-any.whl")
        with ZipFile(path,"w") as z:
            z.writestr(name+"/__init__.py","VALUE=42\n")
            root=name+"-1.0.dist-info/"
            z.writestr(root+"METADATA","Metadata-Version: 2.1\nName: "+name+"\nVersion: 1.0\n"+"".join("Requires-Dist: "+r+"\n" for r in requires))
            z.writestr(root+"WHEEL","Wheel-Version: 1.0\nRoot-Is-Purelib: true\nTag: py3-none-any\n")
            for k,v in (extra or {}).items():z.writestr(k,v)
        return hashlib.sha256(path.read_bytes()).hexdigest(),path
    def test_deterministic_order_and_contents(self):
        f={"demo/__init__.py":b"VALUE=42\n","demo/data.dat":b"abc"}
        a=encode_directory(f);b=encode_directory(dict(reversed(list(f.items()))))
        self.assertEqual(a,b);self.assertEqual(a[:8],b"LXDIR001")
        n=struct.unpack(">I",a[8:12])[0];m=json.loads(a[12:12+n])
        self.assertEqual(m["schema"],"lx.directory/v1")
        self.assertEqual(a[12+n:],b"".join(v for _,v in sorted(f.items())))
    def test_resolves_resources_and_transitive(self):
        a=self.wheel("alpha",["beta>=1"],{"alpha/sample.dat":b"data"})
        b=self.wheel("beta")
        p=prepare(["alpha"],[a,b],self.root/"x")
        self.assertEqual({x["name"] for x in p["packages"]},{"alpha","beta"})
        self.assertEqual(p["directory_dependency_id"],hashlib.sha256((self.root/"x").read_bytes()).hexdigest())
        self.assertIn("alpha/sample.dat",[x["path"] for x in p["file_hashes"]])
        with self.assertRaises(ValueError):prepare(["alpha"],[a],self.root/"missing")
        with self.assertRaises(FileExistsError):prepare(["alpha"],[a,b],self.root/"x")
    def test_rejects_unsupported_paths_and_native(self):
        for f in ({"a.so":b"x"},{"a.pth":b"x"},{"a.py":b"x","a.py/b.py":b"y"},{"../a.py":b"x"},{"a.py":b"x"*(1024*1024+1)}):
            with self.subTest(files=list(f)),self.assertRaises(ValueError):encode_directory(f)
    def test_count_and_size(self):
        with self.assertRaises(ValueError):encode_directory({f"p/x{i}.py":b"x" for i in range(257)})
        with self.assertRaises(ValueError):encode_directory({"a.dat":b"x"*(1024*1024),"b.dat":b"y"*(1024*1024)})
    def test_zip_limits_unchanged(self):
        a=self.wheel("alpha",extra={"alpha/sample.dat":b"abc"})
        with self.assertRaisesRegex(ValueError,"unsupported package resource"):prepare_zip(["alpha"],[a],self.root/"zip",profile="resources")
        with self.assertRaises(ValueError):prepare_zip(["alpha"],[a],self.root/"wrong",profile="directory")
        self.assertFalse((self.root/"wrong").exists())
if __name__=="__main__":unittest.main()
