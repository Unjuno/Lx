"""Small offline regression checks; authorized corpus is optional for the full audit."""
import contextlib
import copy
import io
import os
from pathlib import Path
import unittest

from verify import audit, checked, decode, git_blob_id, normalize, strength, VerificationError


class Checks(unittest.TestCase):
    def test_stage_evidence_stays_distinct(self):
        fixtures = [
            ("unverified", ("lx_local_wasi", "original_api", "dask"), "lx_scoped_exact_version"),
            ("unverified", ("reference_wasi", "subset_api", "ols"), "other_wasm_runtime"),
            ("unverified", ("pyodide_wasm", "original_api", "hdf"), "other_wasm_runtime"),
            ("unverified", ("standalone_wasm", "kernel_only", "db2"), "standalone_kernel_only"),
            ("unverified", ("host_native", "original_api", "pyamg"), "native_only"),
            ("different_or_substitute", ("host_native", "original_api", "highs"), "lx_different_version_or_substitute"),
        ]
        for prior, entry, expected in fixtures:
            with self.subTest(entry=entry):
                self.assertEqual(strength(prior, [entry]), expected)
        self.assertEqual(strength("unverified", []), "unverified_under_this_audit")

    def test_case_only_version_join_uses_canonical_package(self):
        self.assertEqual(normalize("typing.extensions"), "typing-extensions")
        self.assertEqual(normalize("NetCDF4"), "netcdf4")

    def test_pin_compares_bytes_not_length(self):
        pin = {"path": "public/result.json", "git_blob_sha1": git_blob_id(b'{"x":2}')}
        self.assertEqual(checked(lambda *args: b'{"x":2}', "a" * 40, pin), b'{"x":2}')
        with self.assertRaisesRegex(VerificationError, "mismatched public Git blob"):
            checked(lambda *args: b'{"x":3}', "a" * 40, pin)

    def test_invalid_proof_path_cannot_open_file(self):
        def not_called(*args):
            self.fail("unsafe evidence path triggered an open")
        for path in ("../result.json", "docs//result.json", "/result.json"):
            with self.subTest(path=path), self.assertRaisesRegex(VerificationError, "unsafe evidence path"):
                checked(not_called, "a" * 40, {"path": path, "git_blob_sha1": "b" * 40})

    def test_duplicate_and_nonfinite_fields_fail(self):
        for raw, reason in ((b'{"x":0,"x":1}', "duplicate"), (b'{"x":NaN}', "non-finite")):
            with self.subTest(raw=raw), self.assertRaisesRegex(VerificationError, reason):
                decode(raw)


@unittest.skipUnless(os.getenv("LX_PUBLIC_BLOB_CORPUS"), "run with the public pinned corpus")
class FixedEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = decode(Path(__file__).with_name("overlay.json").read_bytes())
        cls.corpus = Path(os.environ["LX_PUBLIC_BLOB_CORPUS"])

    def read(self, ref, path, pin):
        return (self.corpus / pin).read_bytes()

    def test_full_snapshots_and_no_live_result_claim(self):
        s = audit(self.manifest, self.read)
        self.assertEqual((s["lock_rows"], s["distributions"], s["new_receipts"],
                          s["scope_exclusions"], s["receipt_fields_checked"]), (150, 114, 20, 11, 101))
        self.assertEqual(s["strongest_reviewed_evidence"], {
            "lx_scoped_exact_version": 18, "lx_different_version_or_substitute": 8,
            "other_wasm_runtime": 4, "standalone_kernel_only": 1,
            "native_only": 1, "unverified_under_this_audit": 82
        })
        self.assertEqual(s["current_v71_same_job_stored_result_claims_admitted"], 0)

    def test_hosted_and_archive_inflation_fails(self):
        for field, value in (("environment", "formal_v71"), ("storage", "actual_r2_archive")):
            bad = copy.deepcopy(self.manifest)
            bad["entries"][0][field] = value
            with self.subTest(field=field), self.assertRaisesRegex(VerificationError, "may not assert formal"):
                audit(bad, self.read)

    def test_same_terminal_cannot_prove_wrong_version_or_fixture(self):
        bad = copy.deepcopy(self.manifest)
        bad["entries"][0]["claims"][0]["version"] = "2025.5.2"
        with self.assertRaisesRegex(VerificationError, "precise version differs"):
            audit(bad, self.read)
        bad = copy.deepcopy(self.manifest)
        check = next(c for c in bad["entries"][0]["checks"] if c["at"] == "sum")
        check["equals"] += 1
        with self.assertRaisesRegex(VerificationError, "observed field differs"):
            audit(bad, self.read)


if __name__ == "__main__":
    unittest.main()
