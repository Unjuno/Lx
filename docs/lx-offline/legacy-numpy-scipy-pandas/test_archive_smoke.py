"""Corruption checks on the self-contained public capture smoke; no guest."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest

verify = runpy.run_path(str(Path(__file__).with_name("verify_archive_smoke.py")))["verify"]
MODE = "published-wasi-readback"


class SmokeReadbackTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "copy"
        shutil.copytree(CAPTURE, self.root)

    def edit(self, name, fn):
        f = self.root / name
        record = json.loads(f.read_text())
        fn(record)
        f.write_text(json.dumps(record), encoding="utf-8")

    def test_saved_round_trip(self):
        v = verify(self.root, MODE)
        self.assertEqual((v["stdout_bytes"], v["local_executions"], v["sites_calls"]), (384, 0, 0))

    def test_other_attempt(self):
        self.edit("read-2.json", lambda row: row.update(attempt_id="9" * 32))
        with self.assertRaisesRegex(ValueError, "two archive reads differ"):
            verify(self.root, MODE)

    def test_different_archive(self):
        self.edit("archive.json", lambda row: row["result"].update(stderr="unrelated"))
        with self.assertRaisesRegex(ValueError, "responses differ from"):
            verify(self.root, MODE)

    def test_truncation_even_when_consistent(self):
        for name in ("read-1.json", "read-2.json", "archive.json"):
            self.edit(name, lambda row: row["result"].update(stdout_truncated=True))
        with self.assertRaisesRegex(ValueError, "wrong terminal"):
            verify(self.root, MODE)

    def test_rehashed_wrong_scientific_value(self):
        # The archived hash alone is not the independent fixed-source pin.
        f = self.root / "read-1.json"
        out = json.loads(f.read_text())["result"]["stdout"].replace('"a": 3', '"a": 7')
        h = sha256(out.encode()).hexdigest()
        for name in ("read-1.json", "read-2.json", "archive.json"):
            self.edit(name, lambda row: row["result"].update(stdout=out, stdout_sha256=h))
        self.edit("scope.json", lambda row: row.update(producer_stdout_sha256=h))
        with self.assertRaisesRegex(ValueError, "public WASI capture changed"):
            verify(self.root, MODE)

    def test_independent_numerics_rejects_self_consistent_wrong_answer(self):
        # Model a separately prepared fresh-candidate record with wrong math.
        # This negative case runs no guest and updates every surrounding hash.
        mode = "public-v59-wasi-run"
        job = "0666e8abfd6e47612e336355d1ae6687899b5bd1c572d9a3f7ab9f1e9b1df4a2"
        def local(label):
            return sha256(f"lx/archive-ci/v1:{mode}:{job}:{label}".encode()).hexdigest()
        out = json.loads((self.root / "read-1.json").read_text())["result"]["stdout"]
        out = out.replace('"a": 3', '"a": 7')
        digest = sha256(out.encode()).hexdigest()
        def change(row):
            row.update(job_id=local("job")[:32], attempt_id=local("attempt")[:32],
                       runtime_build=local("local-build"))
            row["result"].update(stdout=out, stdout_sha256=digest, provenance="fresh-public-v59-WASI")
        for name in ("read-1.json", "read-2.json", "archive.json"):
            self.edit(name, change)
        self.edit("scope.json", lambda row: row.update(mode=mode, local_execution_count=1,
                                                      producer_stdout_sha256=digest))
        with self.assertRaisesRegex(ValueError, "groupby reference mismatch"):
            verify(self.root, mode)


if __name__ == "__main__":
    CAPTURE = Path(sys.argv.pop(1))
    unittest.main()
