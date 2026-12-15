"""Recovery verification tests; fixture bytes are synthetic and never executed."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

HERE = Path(__file__).resolve().parent


def pin(path, data):
    return {"path": path, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.repo = self.directory / "repo"
        self.repo.mkdir()
        self.assets = self.directory / "runtime"
        self.assets.mkdir()
        self.manifest = self.directory / "manifest.json"
        (self.repo / "example.py").write_bytes(b"print(1)\n")
        (self.assets / "runtime.bin").write_bytes(b"fixed")
        self.spec = {
            "schema": "lx.offline_recovery/v1",
            "repository": "Unjuno/Lx",
            "commit": "a" * 40,
            "source": [pin("example.py", b"print(1)\n")],
            "external": {"runtime": {"kind": "archived_runtime", "files": [pin("runtime.bin", b"fixed")]}},
        }

    def run_check(self, expected, *argv):
        self.manifest.write_text(self.spec if isinstance(self.spec, str) else json.dumps(self.spec),
                                 encoding="utf-8")
        result = subprocess.run(
            [sys.executable, "-I", "-S", "-B", str(HERE / "verify_recovery.py"), "--manifest",
             str(self.manifest), "--repo", str(self.repo), *argv], capture_output=True,
        )
        self.assertEqual(result.returncode, expected, result.stderr)
        return json.loads(result.stdout) if result.stdout else None

    def test_sources_verified_but_external_not_supplied(self):
        result = self.run_check(0)
        self.assertEqual(result["source_counts"], {"verified": 1})
        self.assertEqual(result["external"]["runtime"]["status"], "not_supplied")
        self.assertEqual(result["unverified_external_groups"], ["runtime"])
        self.assertEqual(result["execution"], "not_performed")

    def test_supplied_runtime_hash_verified_or_missing(self):
        label = "runtime=" + str(self.assets)
        result = self.run_check(0, "--assets", label)
        self.assertEqual(result["external"]["runtime"]["status"], "verified")
        (self.assets / "runtime.bin").unlink()
        result = self.run_check(1, "--assets", label)
        self.assertEqual(result["external"]["runtime"]["files"][0]["status"], "missing")

    def test_same_size_changed_repo_or_asset_refused(self):
        (self.repo / "example.py").write_bytes(b"print(2)\n")
        (self.assets / "runtime.bin").write_bytes(b"other")
        result = self.run_check(1, "--assets", "runtime=" + str(self.assets))
        self.assertEqual(result["source"][0]["status"], "sha256_mismatch")
        self.assertEqual(result["external"]["runtime"]["files"][0]["status"], "sha256_mismatch")

    def test_rejects_ambiguous_manifest_keys(self):
        self.spec = json.dumps(self.spec).replace('"source":', '"source": [], "source":', 1)
        self.assertIsNone(self.run_check(2))

    def test_never_accepts_traversal_or_symlink(self):
        (self.repo / "example.py").unlink()
        (self.repo / "example.py").symlink_to(self.assets / "runtime.bin")
        self.assertEqual(self.run_check(1)["source"][0]["status"], "non_regular_or_symlink")
        self.spec["source"][0]["path"] = "../runtime/runtime.bin"
        self.assertIsNone(self.run_check(2))


if __name__ == "__main__":
    unittest.main()
