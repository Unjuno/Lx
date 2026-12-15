"""Tests against canonical source/ZIP and exact PEP 440/508 externally visible behavior."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
SOURCE = Path(sys.argv.pop(1)).resolve()
GOLDEN = (HERE / "expected-stdout.json").read_bytes()
PREFIX = (
    "import sys; sys.path.insert(0,sys.argv[1]); import packaging; "
    "assert packaging.__version__ == '26.4'; "
    "assert packaging.__file__ == sys.argv[1] + '/packaging/__init__.py'\n"
)
def invoke(src, out):
    return subprocess.run(
        [sys.executable, "-I", "-S", "-B", str(HERE / "prepare_source.py"), str(src), str(out)],
        capture_output=True,
    )


class SourceTests(unittest.TestCase):
    def test_source_build_is_byte_reproducible_and_imports_exact_zip(self):
        with TemporaryDirectory() as d:
            out, other = Path(d) / "a.zip", Path(d) / "b.zip"
            a, b = invoke(SOURCE, out), invoke(SOURCE, other)
            self.assertEqual(a.returncode, 0, a.stderr)
            self.assertEqual(b.returncode, 0, b.stderr)
            self.assertEqual(a.stdout, b.stdout)
            self.assertEqual(out.read_bytes(), other.read_bytes())
            proof = json.loads(a.stdout)
            self.assertEqual(proof["origin"], "upstream_release_source")
            self.assertEqual(proof["version"], "26.4")
            self.assertLessEqual(proof["bytes"], 256 * 1024)
            with ZipFile(out) as archive:
                self.assertIsNone(archive.testzip())
                self.assertEqual(len(archive.namelist()), 26)
                for name in ("LICENSE", "LICENSE.APACHE", "LICENSE.BSD"):
                    self.assertEqual(archive.read("licenses/packaging-26.4/" + name + ".txt"),
                                     (SOURCE / name).read_bytes())
                self.assertFalse(any(".dist-info/" in name for name in archive.namelist()))
            host = subprocess.run([sys.executable, "-I", "-S", "-B", "-c",
                PREFIX + (HERE / "canary.py").read_text(encoding="utf-8"), str(out)], capture_output=True)
            self.assertEqual(host.returncode, 0, host.stderr)
            self.assertEqual(host.stderr, b"")
            self.assertEqual(host.stdout, GOLDEN)

    def test_modified_missing_or_extra_source_is_never_emitted(self):
        for case in ("modified", "missing", "extra", "license"):
            with self.subTest(case=case), TemporaryDirectory() as d:
                copy = Path(d) / "source"
                shutil.copytree(SOURCE, copy)
                target = copy / "src/packaging/version.py"
                if case == "modified":
                    target.write_bytes(target.read_bytes() + b"\n")
                elif case == "missing":
                    target.unlink()
                elif case == "extra":
                    target.with_name("extra.py").write_text("# extra\n", encoding="utf-8")
                else:
                    (copy / "LICENSE.BSD").write_bytes(b"not the approved license\n")
                output = Path(d) / "bundle.zip"
                result = invoke(copy, output)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(b"pinned source", result.stderr)
                self.assertFalse(output.exists())

    def test_never_overwrites_existing_bundle(self):
        with TemporaryDirectory() as d:
            output = Path(d) / "bundle.zip"
            output.write_bytes(b"existing")
            result = invoke(SOURCE, output)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(output.read_bytes(), b"existing")


if __name__ == "__main__":
    unittest.main()
