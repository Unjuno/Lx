import copy
import json
import unittest
from decimal import Decimal
from pathlib import Path
import runpy
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent
model = runpy.run_path(str(ROOT / "workload.py"))
oracle = runpy.run_path(str(ROOT / "verify_workload.py"))


class WorkloadTests(unittest.TestCase):
    def test_example_validates(self):
        rows = model["read_workload"]((ROOT / "example.json").read_bytes())
        self.assertEqual(len(rows), 6)
        self.assertEqual(rows[0]["b"], Decimal(12))
        self.assertEqual(rows[0]["a"], Decimal(3))

    def test_rejects_malformed_or_outside_scope(self):
        base = json.loads((ROOT / "example.json").read_bytes())
        for k, value in (("scale", 0), ("slope", 4000), ("log_weight", float("nan")), ("kind", "code")):
            doc = copy.deepcopy(base)
            doc["cases"][0][k] = value
            with self.subTest(k=k), self.assertRaises(ValueError):
                model["read_workload"](json.dumps(doc).encode())
        duplicate = copy.deepcopy(base)
        duplicate["cases"][1]["id"] = duplicate["cases"][0]["id"]
        with self.assertRaises(ValueError):
            model["read_workload"](json.dumps(duplicate).encode())
        with self.assertRaises(ValueError):
            model["read_workload"](b'{"schema":1,"schema":1,"cases":[]}')

    def test_independent_bounds_reject_tampering(self):
        case = model["read_workload"](
            b'{"schema":1,"cases":[{"id":"one","kind":"power_sum","start":1,"shift":0,"power":3,"weight":1}]}'
        )
        report = {"schema":1,"scipy":"1.18.1","outcome":"passed","cases":[
            {"id":"one","kind":"power_sum","value":Decimal("1.202056903159594"),
             "nfev":481,"status":0,"state":"ok"}]}
        checked = oracle["check_results"](case, report)
        self.assertLess(Decimal(checked["cases"][0]["relative_error_bound"]), Decimal("1e-8"))
        report["cases"][0]["value"] = Decimal("1.203")
        with self.assertRaisesRegex(ValueError, "relative budget"):
            oracle["check_results"](case, report)
        report["cases"][0]["id"] = "other"
        with self.assertRaisesRegex(ValueError, "identity"):
            oracle["check_results"](case, report)

    def test_valid_nonconvergence_cannot_certify(self):
        case = model["read_workload"](
            b'{"schema":1,"cases":[{"id":"tail","kind":"power_sum","start":64,"shift":64,"power":3,"weight":1000}]}'
        )[0]
        result = SimpleNamespace(status=-4, success=False, nfev=4641)
        row = model["result_row"](case, {"value":0.0307569280077}, result)
        self.assertEqual(row["state"], "failed")
        self.assertEqual(row["reason"], "nonconvergence")
        self.assertNotIn("value", row)
        report = {"schema":1, "scipy":"1.18.1", "outcome":"failed", "cases":[row]}
        with self.assertRaisesRegex(ValueError, "tail:nonconvergence"):
            oracle["check_results"]([case], report)


if __name__ == "__main__":
    unittest.main()
