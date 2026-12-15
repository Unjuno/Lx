"""Independent acceptance for the original Statsmodels fixture and a noisy case."""
import importlib.util
from fractions import Fraction
import json
from pathlib import Path
import subprocess
import sys
import unittest

ENTRY = Path(__file__).with_name("wasi_legacy_ols.py")


def exact_reference(x, y):
    """Solve the two normal equations in rational arithmetic, without centering x."""
    x, y = list(map(Fraction, x)), list(map(Fraction, y))
    n, sx, sy = len(x), sum(x), sum(y)
    xx = sum(a*a for a in x)
    xy = sum(a*b for a, b in zip(x, y))
    det = n*xx-sx*sx
    a, b = (xx*sy-sx*xy)/det, (n*xy-sx*sy)/det
    residuals = [yi-a-b*xi for xi, yi in zip(x, y)]
    assert sum(residuals) == sum(xi*ri for xi,ri in zip(x,residuals)) == 0
    sse = sum(r*r for r in residuals)
    sst = sum(yi*yi for yi in y) - sy*sy/n
    return (a,b), 1-sse/sst, sse


class LegacyOLS(unittest.TestCase):
    def setUp(self):
        self.assertTrue(ENTRY.is_file(), "legacy OLS calculation not yet implemented")
        spec = importlib.util.spec_from_file_location("legacy_ols", ENTRY)
        self.calc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.calc)

    def assert_fit(self, got, want):
        c, r, s = want
        self.assertEqual(len(got["coefficients"]), 2)
        for value, expected in zip(got["coefficients"], c):
            self.assertLessEqual(abs(value-float(expected)), 1e-12)
        self.assertLessEqual(abs(got["r_squared"]-float(r)), 1e-12)
        self.assertLessEqual(abs(got["sse"]-float(s)), 1e-12)

    def test_exact_original_statsmodels_case(self):
        x = list(range(6))
        y = [1+2*t for t in x]
        ref = exact_reference(x,y)
        self.assertEqual(ref, ((1,2),1,0))
        self.assert_fit(self.calc.fit_ols(x,y), ref)

    def test_noisy_case_exact_independent_normal_equations(self):
        x, y = [-2,0,1,4], [-3,2,3,8]
        ref = exact_reference(x,y)
        self.assertEqual(ref, ((Fraction(29,25),Fraction(134,75)),
                               Fraction(4489,4575),Fraction(86,75)))
        got = self.calc.fit_ols(x,y)
        self.assertGreater(got["sse"], 0)
        self.assertLess(got["r_squared"], 1)
        self.assert_fit(got, ref)

    def test_constant_predictor_and_response_are_rejected(self):
        for x,y in (([7,7,7],[1,2,3]), ([1,2,3],[7,7,7])):
            with self.subTest(x=x,y=y), self.assertRaisesRegex(ValueError,"degenerate"):
                self.calc.fit_ols(x,y)

    def test_reject_bad_shapes_and_invalid_numbers(self):
        bad = (
          ([0],[3]), ([1,2],[3]), (list(range(129)),list(range(129))),
          ([0,True],[1,2]), ([0,float("nan")],[1,2]),
          ([0,1],[1,float("inf")]), ([0,10**20],[1,2]))
        for x,y in bad:
            with self.subTest(x=x,y=y), self.assertRaises(ValueError):
                self.calc.fit_ols(x,y)

    def test_cli_both_cases_without_third_party_site_packages(self):
        p = subprocess.run([sys.executable,"-I","-S","-B",str(ENTRY)],
                           check=True,capture_output=True,timeout=8)
        self.assertEqual(p.stderr,b"")
        self.assertLessEqual(len(p.stdout),4000)
        result=json.loads(p.stdout)
        self.assertIs(result["statsmodels_ran"],False)
        self.assert_fit(result["legacy"], ((1,2),1,0))
        self.assert_fit(result["nonperfect"], exact_reference([-2,0,1,4],[-3,2,3,8]))


if __name__ == "__main__":
    unittest.main()
