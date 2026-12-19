"""No-runtime tests for stored Control scientific evidence; no third-party imports."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
import unittest

HERE = Path(__file__).resolve().parent
CHECKER = HERE/"verify_scoped_saved.py"


def verify_api():
    if not CHECKER.is_file():
        raise AssertionError("saved science verifier is not implemented")
    return runpy.run_path(str(CHECKER))


def packed(obj):
    return (json.dumps(obj, sort_keys=True, separators=(",", ":"))+"\n").encode("ascii")


class SavedChecklist(unittest.TestCase):
    def setUp(self):
        self.api = verify_api()
        self.record, self.raw, self.sources = self.api["read_saved"](HERE)

    def check(self, record=None, raw=None, sources=None):
        return self.api["verify"](self.record if record is None else record,
                                  self.raw if raw is None else raw,
                                  self.sources if sources is None else sources)

    def corrupt(self, name, body):
        raw = {**self.raw, name: body}
        record = deepcopy(self.record)
        record["retained_native_raw"]["files"][name]["bytes"] = len(body)
        record["native"][name]["stdout_sha256"] = sha256(body).hexdigest()
        return record, raw

    def test_saved_original_and_negative_gain_all_points_no_execution(self):
        report = self.check()
        self.assertEqual(report["points"], 202)
        self.assertEqual(report["scope"], "saved-native-only")
        self.assertEqual(report["scientific_cases"], ["original", "negative_gain"])
        self.assertEqual(report["new_guests"], 0)
        self.assertFalse(report["lx_runtime_attested"])
        self.assertFalse(report["archive_retention_attested"])

    def test_raw_whitespace_has_to_match_the_original_digest(self):
        with self.assertRaises(ValueError):
            self.check(raw={**self.raw, "original": self.raw["original"]+b" "})

    def test_digest_alone_cannot_pass_one_wrong_value_or_grid_point(self):
        for case, key, index, value in (
            ("original", "response", 30, 0.0),
            ("negative_gain", "response", 100, 0.3333182000234121),
            ("original", "time", 20, 1.01),
        ):
            with self.subTest(case=case, key=key):
                obj = json.loads(self.raw[case])
                obj[key][index] = value
                record, raw = self.corrupt(case, packed(obj))
                with self.assertRaisesRegex(ValueError, "analytical reference"):
                    self.check(record=record, raw=raw)

    def test_truncation_or_data_from_the_other_case_does_not_pass(self):
        obj = json.loads(self.raw["original"])
        obj["response"].pop()
        for modified in (packed(obj), self.raw["negative_gain"]):
            with self.subTest(size=len(modified)):
                record, raw = self.corrupt("original", modified)
                with self.assertRaises(ValueError):
                    self.check(record=record, raw=raw)

    def test_duplicate_nonfinite_and_bool_reject_even_if_digest_is_recomputed(self):
        original = self.raw["original"]
        for modified in (
            original.replace(b'"time":',b'"time":[],"time":',1),
            original.replace(b'"response":[0.0',b'"response":[false',1),
            original.replace(b'"response":[0.0',b'"response":[NaN',1),
        ):
            with self.subTest(case=modified[:20]):
                self.assertNotEqual(modified, original)
                record, raw = self.corrupt("original", modified)
                with self.assertRaises(ValueError):
                    self.check(record=record, raw=raw)

    def test_binds_preparation_and_native_test_source_without_executing_them(self):
        for file in ("prepare_scoped_step.py", "test_scoped_step.py"):
            with self.subTest(file=file):
                with self.assertRaises(ValueError):
                    self.check(sources={**self.sources, file: self.sources[file]+b"\n"})

    def test_cli_exits_without_scientific_libraries(self):
        check = subprocess.run([sys.executable, "-SIB", str(CHECKER)], check=False,
                               text=True, capture_output=True, timeout=5, cwd="/tmp")
        self.assertEqual(check.returncode, 0, check.stderr)
        self.assertEqual(json.loads(check.stdout)["points"], 202)


if __name__ == "__main__":
    unittest.main()
