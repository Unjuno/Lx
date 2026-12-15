import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile

from prepare_hybrid import prepare

class HybridTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
    def wheel(self,name,requires=(),extra=None):
        p=self.root/f"{name}-1.0-py3-none-any.whl"
        with ZipFile(p,"w") as z:
            z.writestr(name+"/__init__.py","VALUE=42\n")
            root=name+"-1.0.dist-info/"
            z.writestr(root+"METADATA","Metadata-Version: 2.1\nName: "+name+"\nVersion: 1.0\n"+"".join("Requires-Dist: "+x+"\n" for x in requires))
            z.writestr(root+"WHEEL","Wheel-Version: 1.0\nRoot-Is-Purelib: true\nTag: py3-none-any\n")
            for path,data in (extra or {}).items():z.writestr(path,data)
        return hashlib.sha256(p.read_bytes()).hexdigest(),p
    def test_zip_first_and_repeatable(self):
        a=self.wheel("alpha",["beta>=1"]);b=self.wheel("beta")
        p=prepare(["alpha"],[a,b],self.root/"a")
        q=prepare(["alpha"],[b,a],self.root/"b")
        self.assertEqual(p,q);self.assertEqual(len(p["bundles"]),1)
        self.assertEqual(p["bundles"][0]["format"],"zip")
        self.assertEqual(set(p["inputs"]),{"dependency_ids"})
    def test_directory_forced_by_resource_type(self):
        a=self.wheel("alpha",["beta"],{"alpha/data.dat":b"42"})
        b=self.wheel("beta")
        p=prepare(["alpha"],[a,b],self.root/"a")
        self.assertEqual(set(p["inputs"]),{"directory_dependency_id","dependency_ids"})
        self.assertEqual({r["format"] for r in p["bundles"]},{"directory","zip"})
        for r in p["bundles"]:
            raw=(self.root/"a"/r["filename"]).read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(),r["dataset_id"])
            self.assertEqual(len(raw),r["bytes"])
    def test_explicit_path_requirement(self):
        a=self.wheel("alpha",extra={"alpha/data.json":b"{}"})
        p=prepare(["alpha"],[a],self.root/"a",directory_required=["ALPHA"])
        self.assertEqual(set(p["inputs"]),{"directory_dependency_id"})
        with self.assertRaisesRegex(ValueError,"not in additional closure"):
            prepare(["alpha"],[a],self.root/"bad",directory_required=["unknown"])
        self.assertFalse((self.root/"bad").exists())
    def test_joint_capacity_and_no_distribution_split(self):
        a=self.wheel("alpha",["beta"],{"alpha/data.dat":b"x"*1024*1024,"alpha/other.dat":b"y"*900000})
        b=self.wheel("beta",extra={"beta/data.json":b"z"*600000})
        p=prepare(["alpha"],[a,b],self.root/"a")
        self.assertGreater(sum(x["expanded_bytes"] for x in p["bundles"]),2*1024*1024)
        self.assertEqual({x["name"] for r in p["bundles"] for x in r["packages"]},{"alpha","beta"})
        with self.assertRaisesRegex(ValueError,"closure cannot fit"):
            prepare(["alpha"],[a,b],self.root/"bad",directory_required=["beta"])
        self.assertFalse((self.root/"bad").exists())
    def test_automatic_fallback_when_three_zip_slots_are_insufficient(self):
        names=["alpha","beta","gamma","delta"]
        wheels=[self.wheel(n,extra={f"{n}/m{i}.py":b"VALUE=1\n" for i in range(70)}) for n in names]
        p=prepare(names,wheels,self.root/"a")
        self.assertIn("directory_dependency_id",p["inputs"])
        self.assertLessEqual(len(p["bundles"]),3)
        self.assertEqual(sorted(x["name"] for r in p["bundles"] for x in r["packages"]),sorted(names))

    def test_native_and_conflict_rejection(self):
        a=self.wheel("alpha",extra={"alpha/native.so":b"x"})
        with self.assertRaisesRegex(ValueError,"unsupported package resource"):
            prepare(["alpha"],[a],self.root/"bad")
        b=self.wheel("beta",["missing"])
        with self.assertRaisesRegex(ValueError,"missing pinned dependency"):
            prepare(["beta"],[b],self.root/"bad")
    def test_existing_output_preserved(self):
        a=self.wheel("alpha")
        out=self.root/"out";out.mkdir();(out/"keep").write_bytes(b"old")
        with self.assertRaises(FileExistsError):prepare(["alpha"],[a],out)
        self.assertEqual((out/"keep").read_bytes(),b"old")
    def test_base_only(self):
        p=prepare(["numpy"],[],self.root/"a",{"numpy":"2.5.4"})
        self.assertEqual(p["inputs"],{});self.assertEqual(p["bundles"],[])
if __name__=="__main__":unittest.main()
