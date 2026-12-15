"""Small deterministic packaging regressions. No Worker execution or network."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import stage


class LocalStage(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.dist = self.root / "dist"
        for parent in [self.root, self.dist]:
            (parent / ".openai").mkdir(parents=True)
            (parent / ".openai/hosting.json").write_bytes(stage.HOSTING)
        self.entry = self.dist / "server/index.js"
        self.entry.parent.mkdir()
        data = b"export default {};\n"
        row = json.dumps(["index.js", hashlib.sha256(data).hexdigest()], separators=(",", ":"))
        digest = hashlib.sha256((row + "\n").encode()).hexdigest()
        self.entry.write_bytes(f'const l1BuildRuntimeDigest = "{digest}";\n'.encode() + data)

    def test_deterministic(self):
        item = stage.distribution(self.root)
        self.assertEqual(item["files"], 2)
        self.entry.chmod(0o600)
        self.assertEqual(stage.distribution(self.root), item)

    def test_self_consistency_is_not_release_identity(self):
        with self.assertRaisesRegex(ValueError, "unrecognized"):
            stage.inspect(self.root, "held-named")

    def test_stale_stamp(self):
        self.entry.write_bytes(self.entry.read_bytes() + b"// changed")
        with self.assertRaisesRegex(ValueError, "differ from stamp"):
            stage.distribution(self.root)

    def test_manifest(self):
        file = self.dist / ".openai/hosting.json"
        file.write_bytes(stage.HOSTING.replace(b"PROBE_LOG", b"OTHER"))
        with self.assertRaisesRegex(ValueError, "manifest"):
            stage.distribution(self.root)
        file.unlink()
        with self.assertRaisesRegex(ValueError, "metadata"):
            stage.distribution(self.root)

    def test_extra_file(self):
        (self.dist / "unauthorized").write_bytes(b"not packaged")
        with self.assertRaisesRegex(ValueError, "unexpected distribution path"):
            stage.distribution(self.root)

    def test_symlink(self):
        (self.dist / "server/other").symlink_to(self.entry)
        with self.assertRaisesRegex(ValueError, "link"):
            stage.distribution(self.root)

    def test_missing_or_corrupt_external_store(self):
        with self.assertRaisesRegex(ValueError, "missing"):
            stage.assets(self.root)
        p = self.root / stage.ASSETS[0]
        p.parent.mkdir(parents=True)
        p.write_bytes(b"broken")
        with self.assertRaisesRegex(ValueError, "mismatch"):
            stage.assets(self.root)

    def test_lightweight_storage_is_independently_required(self):
        expected = ("recovered/v45/cpython-stdlib.bin", "recovered/v45/numpy-wheel.bin")
        self.assertEqual(set(stage.ASSETS), set(stage.LOCK["assets"]))
        self.assertTrue(set(expected).issubset(stage.ASSETS))
        with patch.object(stage, "ASSETS", expected):
            with self.assertRaisesRegex(ValueError, "missing.*cpython-stdlib"):
                stage.assets(self.root)
            first = self.root / expected[0]
            first.parent.mkdir(parents=True)
            first.write_bytes(b"synthetic")
            with patch.dict(stage.LOCK["assets"], {expected[0]: [9, stage.sha(b"synthetic")]}):
                with self.assertRaisesRegex(ValueError, "missing.*numpy-wheel"):
                    stage.assets(self.root)
                (self.root / expected[1]).write_bytes(b"corrupt")
                with self.assertRaisesRegex(ValueError, "mismatch.*numpy-wheel"):
                    stage.assets(self.root)

    def test_refuse_existing_destination(self):
        with patch.object(stage, "clean"), self.assertRaises(FileExistsError):
            stage.build(self.root, "0" * 40)

    def test_refuse_checkout_output(self):
        with patch.object(stage, "clean"), self.assertRaisesRegex(ValueError, "external"):
            stage.build(stage.ROOT / "staging", "0" * 40)

    def test_refuse_sparse_checkout(self):
        with patch.object(stage.subprocess, "run", return_value=Mock(returncode=0, stdout=b"true\n")):
            with self.assertRaisesRegex(ValueError, "sparse checkout"):
                stage.clean("0" * 40)

    def test_refuse_partial_clone(self):
        replies = [Mock(returncode=1, stdout=b""),
                   Mock(returncode=0, stdout=b"remote.origin.promisor\n")]
        with patch.object(stage.subprocess, "run", side_effect=replies):
            with self.assertRaisesRegex(ValueError, "partial clone"):
                stage.clean("0" * 40)

    def test_evidence_is_specific_to_each_build(self):
        lock = stage.LOCK
        current = lock["builds"]["final-named"]["runtime"]
        older = lock["builds"]["held-named"]["runtime"]
        def proof(build):
            return [{"kind": "environment", "scope": "local_worker_memory_storage_real_wasi",
                     "runtime_build": build, "wasm_sha256": lock["wasm_sha256"],
                     "python_zip_sha256": lock["python_zip_sha256"]},
                    *({"kind": "case", "manifest": {"runtime_build": build},
                       "job_id": n, "guest_starts": 1} for n in range(6)),
                    {"kind": "full_readback", "pass": True, "bytes": 1048576, "chunks": 128,
                     "hashes": [hashlib.sha256(bytes([n]) * 262144).hexdigest() for n in range(1, 5)]},
                    lock["summary"].copy()]
        stage.verify_named(proof(current), current)
        with self.assertRaisesRegex(ValueError, "environment"):
            stage.verify_named(proof(older), current)
        rows = proof(current)
        rows[3]["manifest"]["runtime_build"] = older
        with self.assertRaisesRegex(ValueError, "wrong or repeated"):
            stage.verify_named(rows, current)
        rows = proof(current)
        rows[-2]["hashes"].reverse()
        with self.assertRaisesRegex(ValueError, "evidence differs"):
            stage.verify_named(rows, current)

    def test_wrong_sha(self):
        with self.assertRaisesRegex(ValueError, "full checked-out"):
            stage.clean("abc123")


if __name__ == "__main__":
    unittest.main()
