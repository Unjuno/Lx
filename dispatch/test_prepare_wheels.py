import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

from prepare_wheels import make_bundle


class Wheels(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def wheel(self, name="demo", extra=None, tag="py3-none-any", pure="true", requires=">=3.9"):
        p = self.root / f"{name}-1.0-{tag}.whl"
        with ZipFile(p, "w") as z:
            z.writestr(f"{name}/__init__.py", "VALUE=7\n")
            root = name + "-1.0.dist-info/"
            z.writestr(root + "METADATA", f"Metadata-Version: 2.1\nName: {name}\nVersion: 1.0\nRequires-Python: {requires}\nRequires-Dist: six>=1\n")
            z.writestr(root + "WHEEL", f"Wheel-Version: 1.0\nRoot-Is-Purelib: {pure}\nTag: {tag}\n")
            z.writestr(root + "RECORD", "old records")
            z.writestr(root + "licenses/LICENSE", "license fixture")
            for k, v in (extra or {}).items():
                z.writestr(k, v)
        return hashlib.sha256(p.read_bytes()).hexdigest(), p

    def test_deterministic_multi_wheel_v68_import(self):
        wheels = [self.wheel(), self.wheel("other")]
        a, b = self.root / "a.zip", self.root / "b.zip"
        result = make_bundle(wheels, a)
        make_bundle(list(reversed(wheels)), b)
        self.assertEqual(a.read_bytes(), b.read_bytes())
        self.assertEqual(result["dataset_id"], hashlib.sha256(a.read_bytes()).hexdigest())
        self.assertEqual(result["packages"][0]["requires_dist"], ["six>=1"])
        with ZipFile(a) as z:
            self.assertTrue(all(n.endswith((".py", ".txt")) for n in z.namelist()))
        subprocess.run([sys.executable, "-I", "-c", "import sys; sys.path.insert(0,sys.argv[1]); import demo,other; assert demo.VALUE+other.VALUE==14", str(a)], check=True)

    def test_resource_profile_keeps_metadata_and_package_data(self):
        w = self.wheel(extra={"demo/grammar.lark": "start: \"x\""})
        with self.assertRaisesRegex(ValueError, "unsupported package resource"):
            make_bundle([w], self.root / "bad.zip")
        out = self.root / "resources.zip"
        make_bundle([w], out, "resources")
        with ZipFile(out) as z:
            self.assertNotIn("demo-1.0.dist-info/RECORD", z.namelist())
        code = "import sys; sys.path.insert(0,sys.argv[1]); from importlib.resources import files; from importlib.metadata import version; assert files('demo').joinpath('grammar.lark').read_text() == 'start: \\\"x\\\"'; assert version('demo')=='1.0'"
        subprocess.run([sys.executable, "-I", "-c", code, str(out)], check=True)

    def test_native_and_incompatible_wheels_rejected(self):
        for w in [self.wheel("native", tag="cp315-cp315-linux_x86_64"), self.wheel("wrong", requires="<3.15"), self.wheel("impure", pure="false"), self.wheel("extension", extra={"extension/lib.so": "native"})]:
            with self.assertRaises(ValueError):
                make_bundle([w], self.root / "bad.zip", "resources")
        self.assertFalse((self.root / "bad.zip").exists())

    def test_invalid_hash_traversal_collision_and_limit(self):
        w = self.wheel()
        for ws in [[("0"*64, w[1])], [w,w], [self.wheel("escape", extra={"../bad.py":"x"})], [self.wheel("large", extra={f"large/x{i}.py":"x" for i in range(128)})]]:
            with self.assertRaises(ValueError):
                make_bundle(ws, self.root / "bad.zip")
        self.assertFalse((self.root / "bad.zip").exists())

    def test_resources_omit_installer_scripts_but_not_other_data(self):
        w = self.wheel(extra={"demo-1.0.data/scripts/demo-cli": "#!/bin/sh"})
        with self.assertRaisesRegex(ValueError, "installation layout"):
            make_bundle([w], self.root / "bad.zip")
        out = self.root / "resource.zip"
        result = make_bundle([w], out, "resources")
        self.assertEqual(result["packages"][0]["omitted_installer_scripts"], ["demo-1.0.data/scripts/demo-cli"])
        with ZipFile(out) as z:
            self.assertFalse(any(".data/" in n for n in z.namelist()))
        bad = self.wheel("other", extra={"other-1.0.data/purelib/extra.py": "VALUE=1"})
        with self.assertRaisesRegex(ValueError, "installation layout"):
            make_bundle([bad], self.root / "bad.zip", "resources")

    def test_existing_output_never_overwritten(self):
        out = self.root / "existing.zip"
        out.write_bytes(b"original")
        with self.assertRaises(FileExistsError):
            make_bundle([self.wheel()], out)
        self.assertEqual(out.read_bytes(), b"original")


if __name__ == "__main__":
    unittest.main()
