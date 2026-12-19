"""Synthetic verifier tests: no WASI/SciPy started."""
from copy import deepcopy
import json
from pathlib import Path
import runpy
import sys
import unittest

CHECKER = Path(__file__).with_name("verify_control_scipy_probe.py")
ROWS = {
    "tf2ss": {
        "origins": {"tf2ss": "scipy.signal._lti_conversion"}, "calls": {},
        "values": [-1, 1, 1, 0],
    },
    "fitpack": {
        "origins": {"splprep": "scipy.interpolate._fitpack_py",
                    "splev": "scipy.interpolate._fitpack_py"},
        "calls": {"parcur": 1, "splev": 2}, "values": [0.5, 1.5, 1, 3],
    },
    "dierckx": {
        "origins": {"make_interp_spline": "scipy.interpolate._bsplines"},
        "calls": {"evaluate_spline": 1}, "values": [1.875, 0.125, 1.375],
    },
    "expm": {
        "origins": {"expm": "scipy.linalg._matfuncs"}, "calls": {"matrix_exponential": 1},
        "values": [0.5403023058681398, 0.8414709848078965, -0.8414709848078965, 0.5403023058681398],
    },
}


def capture():
    return {
        "schema": "lx.control-scipy-dependency-probe/v1", "platform": "wasi",
        "numpy": "2.5.4", "scipy": "1.18.1",
        "checks": {name: {"status": "measured", "missing_control_symbols": [], **deepcopy(row)}
                   for name, row in ROWS.items()},
    }


def check(record):
    if not CHECKER.is_file():
        raise AssertionError("independent dependency verifier is not present")
    raw = record if type(record) is bytes else (json.dumps(record) + "\n").encode()
    return runpy.run_path(str(CHECKER))["verify"](raw)


class ControlProbe(unittest.TestCase):
    def test_measured_dependencies_are_not_a_control_case(self):
        result = check(capture())
        self.assertTrue(result["all_dependencies_verified"])
        self.assertFalse(result["control_case_passed"])
        self.assertEqual(result["legacy_scientific_cases_added"], 0)
        self.assertEqual(set(result["checks"]), set(ROWS))

    def test_actual_import_and_execution_error_stages_are_retained(self):
        raw = capture()
        for name, status, phase, missing in (
            ("tf2ss", "import_error", "public_import", "scipy.fft"),
            ("fitpack", "execution_error", "call", None),
        ):
            raw["checks"][name] = {"status": status, "phase": phase,
                                   "detail": "Bounded original exception", "missing_module": missing}
        result = check(raw)
        self.assertFalse(result["all_dependencies_verified"])
        self.assertEqual(result["checks"]["tf2ss"]["missing_module"], "scipy.fft")
        self.assertEqual(result["checks"]["fitpack"]["phase"], "call")

    def test_nontrivial_independent_references_detect_wrong_values(self):
        for name in ROWS:
            with self.subTest(case=name):
                raw = capture()
                raw["checks"][name]["values"][0] = 0
                result = check(raw)
                self.assertFalse(result["all_dependencies_verified"])
                self.assertEqual(result["checks"][name]["status"], "numeric_mismatch")

    def test_missing_eager_symbol_does_not_erase_measured_tf2ss(self):
        raw = capture()
        raw["checks"]["tf2ss"]["missing_control_symbols"] = ["StateSpace"]
        result = check(raw)
        self.assertFalse(result["all_dependencies_verified"])
        self.assertEqual(result["checks"]["tf2ss"]["status"], "verified")
        self.assertEqual(result["checks"]["tf2ss"]["missing_control_symbols"], ["StateSpace"])

    def test_native_calls_and_exact_origins_are_required(self):
        for name, key, wrong in (("tf2ss", "origins", {"tf2ss": "replacement"}),
                                 ("fitpack", "calls", {"parcur": 0, "splev": 1}),
                                 ("dierckx", "calls", {"evaluate_spline": True}),
                                 ("expm", "calls", {})):
            with self.subTest(case=name):
                raw = capture()
                raw["checks"][name][key] = wrong
                with self.assertRaises(ValueError):
                    check(raw)

    def test_failure_cannot_masquerade_as_a_measured_row(self):
        raw = capture()
        raw["checks"]["expm"] = {"status": "import_error", "phase": "call",
                                 "detail": "different phase", "missing_module": None}
        with self.assertRaises(ValueError):
            check(raw)
        raw = capture()
        raw["checks"]["fitpack"]["values"] = [True, 1.5, 1, 3]
        with self.assertRaises(ValueError):
            check(raw)

    def test_guest_diagnostic_classifies_real_stdlib_calls_without_scipy(self):
        # Exercise origin checks, C profiling, phase reporting and cleanup in
        # ordinary CPython. This is not a substitute for any WASI observation.
        guest = runpy.run_path(str(CHECKER.with_name("control_scipy_probe_guest.py")))
        probe = guest["probe"]
        before = sys.getprofile()
        measured = probe("math", {"sqrt": "math"}, ("math", ("sqrt",)), (), lambda sqrt: [sqrt(4)])
        self.assertEqual((measured["status"], measured["calls"]), ("measured", {"sqrt": 1}))
        bad = probe("math", {"sqrt": "math"}, ("math", ("sqrt",)), (), lambda sqrt: [sqrt(-1)])
        self.assertEqual((bad["status"], bad["phase"]), ("execution_error", "call"))
        missing = probe("lx_missing_dependency_test_module", {"fake": "never"}, None, (), lambda: [])
        self.assertEqual((missing["status"], missing["phase"]), ("import_error", "public_import"))
        self.assertEqual(missing["missing_module"], "lx_missing_dependency_test_module")
        self.assertIs(sys.getprofile(), before)

    def test_wrong_runtime_and_duplicate_json_keys_rejected(self):
        raw = capture()
        raw["platform"] = "linux"
        with self.assertRaises(ValueError):
            check(raw)
        raw = capture()
        raw["scipy"] = "1.17.0"
        with self.assertRaises(ValueError):
            check(raw)
        encoded = json.dumps(capture()).encode().replace(b'"platform":', b'"platform":"wasi","platform":', 1)
        with self.assertRaises(ValueError):
            check(encoded)


if __name__ == "__main__":
    unittest.main()
