from decimal import Decimal, localcontext
from fractions import Fraction
from pathlib import Path
import json
import subprocess
import sys
import unittest

from wasi_exact_arithmetic import dyadic_sqrt, legacy_cases


class ExactArithmetic(unittest.TestCase):
    def test_original_mathematics(self):
        r = legacy_cases()
        self.assertEqual((r["integer_bits"], r["determinant"], r["rational_sum"]), (201, 3, "1/2"))
        self.assertEqual((r["nearest_significand_bits"], r["interval_significand_bits"]), (256, 200))
        self.assertTrue(r["integer_exact"] and r["interval_square_contains_two"])
        self.assertLess(Fraction(int(r["nearest_residual_numerator"]), 1 << (r["nearest_residual_denominator_bits"] - 1)), Fraction(1, 1 << 250))

    def test_nearest_and_containment_with_independent_decimal_oracle(self):
        with localcontext() as ctx:
            ctx.prec = 250
            for n in (1, 2, 3, 4, 6, 15, 65535, 2**20):
                for bits in (1, 2, 7, 127, 199, 255, 512):
                    with self.subTest(n=n, bits=bits):
                        left, right, best = dyadic_sqrt(n, bits)
                        root = Decimal(n).sqrt()
                        real = lambda x: Decimal(x.numerator) / Decimal(x.denominator)
                        self.assertLessEqual(real(left), root)
                        self.assertGreaterEqual(real(right), root)
                        self.assertEqual(left.denominator.bit_count(), 1)
                        self.assertIn(best, (left, right))
                        self.assertLessEqual(abs(real(best) - root), Decimal(1) / Decimal(1 << (bits + 1)))
                        self.assertLessEqual(right-left, Fraction(1, 1 << bits))

    def test_invalid_inputs(self):
        for args in ((True, 8), (0, 8), (2**20+1, 8), (2.0, 8), (2, 0), (2, 513), (2, True)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                dyadic_sqrt(*args)

    def test_output_complete(self):
        got = subprocess.check_output([sys.executable, "-I", "-S", "-B", str(Path(__file__).with_name("wasi_exact_arithmetic.py"))])
        self.assertEqual(got.count(b"\n"), 1)
        self.assertEqual(json.loads(got), legacy_cases())


if __name__ == "__main__":
    unittest.main()
