"""Host-only regression checks of the same scoring code; needs NumPy."""
import hashlib
import json
import math
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from lx_trees import score_export


def case(name):
    return json.loads((HERE / (name + ".json")).read_bytes())


class TestScores(unittest.TestCase):
    def test_kernel_pin(self):
        self.assertEqual(hashlib.sha256((HERE / "tree_shap.py").read_bytes()).hexdigest(),
                         "84c3e0382a459bed44474308c6d9f6acb224903b5d23a240fb99d03b8aaadc53")

    def test_exports(self):
        for name in ("xgb-legacy", "xgb-interaction", "lgb-legacy", "lgb-interaction"):
            with self.subTest(name=name):
                c = case(name)
                ref = c.pop("reference")
                r = score_export(**c)
                tol = 1e-6 if c["kind"] == "xgb" else 1e-12
                for v, expected, phi, native in zip(r["score"], ref["score"], r["contributions"],
                                                    ref["contributions"], strict=True):
                    self.assertAlmostEqual(v, expected, delta=tol)
                    self.assertAlmostEqual(sum(phi), expected, delta=tol)
                    for a, b in zip(phi, native, strict=True):
                        self.assertAlmostEqual(a, b, delta=tol)

    def test_threshold_ties(self):
        for name in ("lgb", "xgb"):
            c = case(name + "-legacy")
            m = c["model"]
            if name == "lgb":
                t = m["tree_info"][0]["tree_structure"]["threshold"]
                rows, idx = [[t], [math.nextafter(t, math.inf)]], [0, -1]
            else:
                # Two doubles falling in a single binary32 bin take the same route.
                rows, idx = [[2.0], [math.nextafter(2., 0)], [1.9999]], [-1, -1, 0]
            r = score_export(name, m, rows)
            for j, k in enumerate(idx):
                self.assertEqual(r["score"][j], c["reference"]["score"][k])
                self.assertAlmostEqual(sum(r["contributions"][j]), r["score"][j], delta=1e-6)

    def test_unaccepted_rows(self):
        for name in ("lgb", "xgb"):
            m = case(name + "-legacy")["model"]
            for bad in ([], [[1]] * 129, [[1, 2]], [["4"]], [[math.inf]], [[math.nan]], [[True]]):
                with self.assertRaises(ValueError):
                    score_export(name, m, bad)
        with self.assertRaises(ValueError):
            score_export("lgb", case("lgb-legacy")["model"], [[None]])

    def test_unsupported_boosters(self):
        m = case("xgb-legacy")["model"]
        m["learner"]["objective"]["name"] = "binary:logistic"
        with self.assertRaises(ValueError):
            score_export("xgb", m, [[0.]])
        for k, v in (("missing_type", "Zero"), ("decision_type", "==")):
            m = case("lgb-legacy")["model"]
            m["tree_info"][0]["tree_structure"][k] = v
            with self.assertRaises(ValueError):
                score_export("lgb", m, [[0.]])

    def test_invalid_structure(self):
        for field, v in (("left_children", 0), ("right_children", 1), ("split_type", 1),
                         ("split_indices", 9), ("sum_hessian", 0), ("sum_hessian", 5)):
            m = case("xgb-legacy")["model"]
            m["learner"]["gradient_booster"]["model"]["trees"][0][field][0] = v
            with self.assertRaises(ValueError):
                score_export("xgb", m, [[0.]])


if __name__ == "__main__":
    unittest.main()
