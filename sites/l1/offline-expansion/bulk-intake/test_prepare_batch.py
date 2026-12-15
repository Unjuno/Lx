"""Synthetic wheel intake tests. Wheels are archive data, never imported."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
BASE = Path(sys.argv.pop(1)).resolve()


class BulkIntake(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.inbox = self.root / "wheels"
        self.inbox.mkdir()
        self.out = self.root / "output"
        self.manifest = self.root / "intake.json"

    def wheel(self, name, *, present=True, requires=False):
        version = "1.0"
        filename = f"{name}-{version}-py3-none-any.whl"
        value = self.inbox / filename
        dist = f"{name}-{version}.dist-info"
        with ZipFile(value, "w") as z:
            # This would fail immediately if someone runs the archive.
            z.writestr("shared.py", f"raise RuntimeError('never run wheel input: {name}')\n")
            z.writestr(dist + "/WHEEL", "Wheel-Version: 1.0\nRoot-Is-Purelib: true\nTag: py3-none-any\n")
            z.writestr(dist + "/METADATA", f"Name: {name}\nVersion: {version}\n"
                       + ("Requires-Dist: sidecar>=2\n" if requires else ""))
        data = value.read_bytes()
        if not present:
            value.unlink()
        return {"name": name, "versions": [version], "status": "pin_only", "wheels": [
            {"filename": filename, "sha256": hashlib.sha256(data).hexdigest(),
             "bytes": len(data), "version": version}]}

    def invoke(self, entries, expected_status):
        raw = entries if isinstance(entries, str) else json.dumps(
            {"schema": "lx.bulk_wheel_intake/v1", "candidates": entries})
        self.manifest.write_text(raw, encoding="ascii")
        result = subprocess.run([sys.executable, "-B", os.fspath(HERE / "prepare_batch.py"),
                                 "--repo", os.fspath(BASE), "--registry", os.fspath(self.manifest),
                                 "--wheel-dir", os.fspath(self.inbox), "--output", os.fspath(self.out)],
                                capture_output=True)
        self.assertEqual(result.returncode, expected_status, result.stderr)
        return result

    def report(self):
        return json.loads((self.out / "batch.json").read_bytes())

    def test_separates_good_missing_and_corrupt_inputs_and_keeps_dependency_claims_scoped(self):
        alpha = self.wheel("alpha")
        beta = self.wheel("beta", requires=True)
        corrupt = self.wheel("corrupt")
        missing = self.wheel("missing", present=False)
        bad = self.inbox / corrupt["wheels"][0]["filename"]
        data = bad.read_bytes()
        bad.write_bytes(bytes([data[0] ^ 1]) + data[1:])
        self.invoke([missing, corrupt, beta, alpha], 2)
        report = self.report()
        rows = {row["name"]: row for row in report["packages"]}
        self.assertEqual(report["counts"], {"not_acquired": 1, "prepared_offline": 2,
                                           "rejected": 1})
        self.assertEqual(rows["missing"]["status"], "not_acquired")
        self.assertEqual(rows["corrupt"]["reason"], "wheel_hash_or_size_mismatch")
        self.assertNotIn("archive", rows["missing"])
        self.assertNotIn("archive", rows["corrupt"])
        self.assertEqual(rows["beta"]["requires_dist"], ["sidecar>=2"])
        self.assertEqual(rows["beta"]["dependency_resolution"], "not_performed")
        self.assertEqual(report["guest_execution"], "not_performed")
        self.assertEqual(report["hosted_support"], "not_established")
        self.assertEqual(sorted(p.name for p in self.out.iterdir()), ["alpha", "batch.json", "beta"])
        for name in ("alpha", "beta"):
            archive = self.out / rows[name]["archive"]["path"]
            self.assertEqual(hashlib.sha256(archive.read_bytes()).hexdigest(),
                             rows[name]["archive"]["sha256"])
            with ZipFile(archive) as z:
                self.assertIn(name, z.read("shared.py").decode())

    def test_rejects_missing_inventory_without_an_archive(self):
        self.invoke([self.wheel("alpha", present=False)], 3)
        self.assertEqual(self.report()["counts"], {"not_acquired": 1, "prepared_offline": 0,
                                                   "rejected": 0})
        self.assertEqual([p.name for p in self.out.iterdir()], ["batch.json"])

    def test_declines_existing_output_without_modification(self):
        self.out.mkdir()
        marker = self.out / "marker"
        marker.write_bytes(b"preserve")
        self.invoke([self.wheel("alpha")], 2)
        self.assertEqual(marker.read_bytes(), b"preserve")
        self.assertFalse((self.out / "batch.json").exists())

    def test_duplicate_package_rejects_registry_before_output(self):
        item = self.wheel("alpha")
        self.invoke([item, item], 2)
        self.assertFalse(self.out.exists())

    def test_duplicate_json_keys_never_resolve_last_wins(self):
        value = json.dumps({"schema": "lx.bulk_wheel_intake/v1",
                            "candidates": [self.wheel("alpha")]})
        for key in ("schema", "version"):
            with self.subTest(key=key):
                rejected = value.replace(f'"{key}":', f'"{key}": null, "{key}":', 1)
                self.out = self.root / ("duplicate-" + key)
                result = self.invoke(rejected, 2)
                self.assertIn(b"duplicate JSON key", result.stderr)
                self.assertFalse(self.out.exists())

    def test_wrong_filename_has_no_cross_package_effects(self):
        item = self.wheel("alpha")
        item["wheels"][0]["filename"] = "../alpha-1.0-py3-none-any.whl"
        self.invoke([item], 2)
        self.assertFalse(self.out.exists())

    def test_unapproved_version_not_substituted_and_exact_bundle_repeats(self):
        a = self.wheel("alpha")
        good = self.inbox / a["wheels"][0]["filename"]
        other = self.inbox / good.name.replace("-1.0-", "-2.0-")
        good.rename(other)
        self.invoke([a], 3)
        self.assertEqual(self.report()["packages"][0]["status"], "not_acquired")
        self.out = self.root / "rep1"
        other.rename(good)
        self.invoke([a], 0)
        first = self.report()
        self.out = self.root / "rep2"
        self.invoke([a], 0)
        self.assertEqual(first, self.report())


if __name__ == "__main__":
    unittest.main()
