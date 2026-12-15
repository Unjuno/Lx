import contextlib
from fractions import Fraction as F
import importlib
import importlib.util
import io
import json
import math
import unittest

NAME = "wasi_boosted_regression"


class BoundedBoostedRegressionTest(unittest.TestCase):
    def module(self):
        self.assertIsNotNone(importlib.util.find_spec(NAME), "bounded booster not yet implemented")
        return importlib.import_module(NAME)

    def test_original_four_rows_match_closed_form_and_order(self):
        fit = self.module().train([0, 1, 2, 3], [0, 0, 1, 1], rounds=5)
        want = (F(1, 486), F(1, 486), F(485, 486), F(485, 486))
        got = fit.predict([0, 1, 2, 3])
        self.assertEqual(got, want)
        self.assertTrue(all(math.isfinite(v) for v in got))
        self.assertLess(got[0], got[-1])
        self.assertEqual(fit.predict([3, -100, 2, 1, 100]), (want[3], want[0], want[2], want[1], want[3]))

    def test_second_round_refits_remaining_error(self):
        fit = self.module()
        self.assertEqual(fit.train([0, 1, 2, 3], [0, 0, 1, 0], rounds=1).predict([0, 1, 2, 3]),
                         (F(1, 12), F(1, 12), F(5, 12), F(5, 12)))
        self.assertEqual(fit.train([0, 1, 2, 3], [0, 0, 1, 0], rounds=2).predict([0, 1, 2, 3]),
                         (F(3, 16), F(3, 16), F(25, 48), F(5, 24)))

    def test_tie_is_deterministic_with_unsorted_input(self):
        fit = self.module().train([2, 0, 1], [0, 0, 1], rounds=1)
        self.assertEqual(fit.predict([0, 1, 2]), (F(1, 6), F(4, 9), F(4, 9)))

    def test_identical_features_are_not_split_across_equal_rows(self):
        fit = self.module().train([1, 1, 1, 1], [0, 0, 1, 1], rounds=5)
        self.assertEqual(fit.predict([0, 1, 2]), (F(1, 2),) * 3)

    def test_bad_or_unbounded_requests_fail(self):
        mod = self.module()
        invalid = [
            ([], [], 1), ([0, 1], [1], 1), ([0, 1], [0, 1], 0), ([0, 1], [0, 1], 9),
            ([0, 1], [0, 1], True), ([0, False], [0, 1], 1), ([0, 1], [0, float("nan")], 1),
            ([0, 1_000_001], [0, 1], 1), ("12", [0, 1], 1), ([0]*65, [0]*65, 1),
        ]
        for x, y, rounds in invalid:
            with self.subTest(x=x, y=y, rounds=rounds), self.assertRaises(ValueError):
                mod.train(x, y, rounds=rounds)
        fit = mod.train([0, 1], [0, 1])
        for x in ([0] * 129, [True], [float("inf")], (v for v in [0])):
            with self.assertRaises(ValueError):
                fit.predict(x)

    def test_canary_schema_labels_substitute_and_exact_values(self):
        mod = self.module()
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            mod.main()
        data = json.loads(buf.getvalue())
        self.assertEqual(data["method"], "regularized-residual-stumps")
        self.assertEqual(data["exact"], ["1/486", "1/486", "485/486", "485/486"])
        self.assertEqual(data["prediction"], [1/486, 1/486, 485/486, 485/486])
        self.assertTrue(data["finite_ordered"])


if __name__ == "__main__":
    unittest.main()
