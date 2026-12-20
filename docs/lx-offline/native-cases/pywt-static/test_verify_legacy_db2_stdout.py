"""Host-only tests of the reader's one-dimensional numerical contract."""
from hashlib import sha256
from importlib import util
import json
from pathlib import Path
import subprocess
import sys
import unittest

SCRIPT = Path(__file__).with_name("verify_legacy_db2_stdout.py")
MODULES = [
    "numpy._core._multiarray_umath", "pywt._extensions._pywt",
    "pywt._extensions._dwt", "pywt._extensions._cwt", "pywt._extensions._swt",
]


def control():
    # Hand-checked decimal values; no dependency on the checker or PyWavelets.
    return {
        "schema": "lx.pywavelets-legacy-db2/v1",
        "native_modules": MODULES.copy(),
        "legacy_1d": {
            "coefficients": [
                [16.196152422706632, 5.803847577293368, 13.803847577293368, 24.196152422706632],
                [-4.928203230275509, 0, 0, 8.928203230275509],
                [-2.0705523608201655, 0, 0, 0, 0, 0, 0, 7.727406610312546],
            ],
            "reconstructed": list(range(16)),
        },
        "numpy": "2.5.4",
        "pywavelets": "1.8.0",
    }


def wire(body):
    return json.dumps(body, separators=(",", ":")).encode() + b"\n"


class SavedStdoutOracle(unittest.TestCase):
    def setUp(self):
        self.assertTrue(SCRIPT.is_file(), "independent saved stdout checker is not implemented")
        spec = util.spec_from_file_location("legacy_db2_oracle", SCRIPT)
        self.reader = util.module_from_spec(spec)
        spec.loader.exec_module(self.reader)

    def rejects(self, change):
        body = control()
        change(body)
        with self.assertRaises(self.reader.Rejected):
            self.reader.check_saved_stdout(wire(body))

    def test_all_32_values_and_exact_raw_digest(self):
        b = wire(control())
        r = self.reader.check_saved_stdout(b)
        self.assertEqual(r["checked_coefficients"], 16)
        self.assertEqual(r["checked_reconstruction_samples"], 16)
        self.assertEqual(r["stdout_sha256"], sha256(b).hexdigest())
        self.assertEqual(r["stdout_bytes"], len(b))
        self.assertEqual(r["scope"], "saved_stdout_numeric_and_claimed_module_shape_only")

    def test_phase_error_cannot_hide_behind_perfect_reconstruction(self):
        self.rejects(lambda b: b["legacy_1d"]["coefficients"][1].reverse())

    def test_wrong_coefficient_or_reconstruction_shape(self):
        self.rejects(lambda b: b["legacy_1d"]["coefficients"][2].pop())
        self.rejects(lambda b: b["legacy_1d"]["reconstructed"].pop())

    def test_absolute_tolerance_inclusive_without_relative_relaxation(self):
        b = control()
        b["legacy_1d"]["coefficients"][1][1] = 1e-10
        self.reader.check_saved_stdout(wire(b))
        self.rejects(lambda b: b["legacy_1d"]["coefficients"][1].__setitem__(1, 1.00001e-10))
        self.rejects(lambda b: b["legacy_1d"]["reconstructed"].__setitem__(15, 15.00000001))

    def test_rejects_boolean_and_nonfinite_or_large_numeric_values(self):
        for value in (True, "1", float("nan"), float("inf"), 10**600):
            with self.subTest(value_type=type(value).__name__):
                self.rejects(lambda b: b["legacy_1d"]["reconstructed"].__setitem__(1, value))
        raw = wire(control()).replace(b"5.803847577293368", b"1e999999")
        with self.assertRaises(self.reader.Rejected):
            self.reader.check_saved_stdout(raw)

    def test_2d_fields_and_replacement_schema_do_not_count(self):
        self.rejects(lambda b: b.update(new_2d={}))
        self.rejects(lambda b: b.update(schema="lx.pywavelets-original-and-dwt2/v1"))

    def test_rejects_wrong_versions_or_missing_native_module_claim(self):
        self.rejects(lambda b: b.update(pywavelets="1.9.0"))
        self.rejects(lambda b: b.update(numpy="2.3.5"))
        self.rejects(lambda b: b["native_modules"].remove("pywt._extensions._dwt"))

    def test_requires_one_exact_lf_line_valid_utf8_and_strict_cap(self):
        raw = wire(control())
        padded = raw[:-2] + b" " * (4000 - len(raw)) + b"}\n"
        assert len(padded) == 4000
        for bad in (raw[:-1], raw + b"\n", raw[:-1] + b"\r\n", raw + raw, b"{\xff}\n", padded):
            with self.subTest(n=len(bad)), self.assertRaises(self.reader.Rejected):
                self.reader.check_saved_stdout(bad)

    def test_rejects_duplicates_in_the_top_and_nested_objects(self):
        b = wire(control())
        for raw in (b.replace(b'"numpy":', b'"numpy":"2.5.4","numpy":'),
                    b.replace(b'"reconstructed":', b'"reconstructed":[],"reconstructed":')):
            self.assertNotEqual(raw, b)
            with self.assertRaises(self.reader.Rejected):
                self.reader.check_saved_stdout(raw)

    def test_cli_reads_stdin_and_returns_nonzero_with_no_certificate_for_bad_payload(self):
        p = subprocess.run([sys.executable, "-SIB", str(SCRIPT)], input=wire(control()),
                           capture_output=True, timeout=5, check=True)
        self.assertEqual(json.loads(p.stdout)["checked_coefficients"], 16)
        p = subprocess.run([sys.executable, "-SIB", str(SCRIPT)], input=b"{}\n",
                           capture_output=True, timeout=5)
        self.assertNotEqual(p.returncode, 0)
        self.assertEqual(p.stdout, b"")


if __name__ == "__main__":
    unittest.main()
