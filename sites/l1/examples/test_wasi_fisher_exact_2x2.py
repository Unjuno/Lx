"""Offline oracles for the bounded fixed-margin Fisher fixture."""
from collections import Counter
from fractions import Fraction
import importlib.util
from itertools import combinations, product
import json
from math import comb
from pathlib import Path
import subprocess
import sys
import unittest

ENTRY = Path(__file__).with_name("wasi_fisher_exact_2x2.py")


def enumerate_permutations(table):
    """Choose every success placement, not hypergeometric binomial weights."""
    (a, b), (c, d) = table
    top = a + b
    x = Counter(sum(i < top for i in spots)
                for spots in combinations(range(a + b + c + d), a + c))
    total = sum(x.values())
    return {
        "less": Fraction(sum(v for k, v in x.items() if k <= a), total),
        "greater": Fraction(sum(v for k, v in x.items() if k >= a), total),
        "two_sided": Fraction(sum(v for v in x.values() if v <= x[a]), total),
    }


class FisherTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(ENTRY.is_file(), "bounded Fisher candidate is not implemented")
        spec = importlib.util.spec_from_file_location("wasi_fisher_exact_2x2", ENTRY)
        self.entry = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.entry)

    def test_probability_ordering_is_not_doubled_smaller_tail(self):
        self.assertEqual(self.entry.fisher_exact_2x2(((0, 1), (3, 1))),
                         {"less": Fraction(2, 5), "greater": Fraction(1),
                          "two_sided": Fraction(2, 5)})

    def test_ties_are_included_in_two_sided_probability(self):
        got = self.entry.fisher_exact_2x2(((2, 0), (0, 2)))
        self.assertEqual(got, {"less": Fraction(1), "greater": Fraction(1, 6),
                               "two_sided": Fraction(1, 3)})

    def test_permutation_oracle_on_all_non_empty_small_tables(self):
        for a, b, c, d in product(range(3), repeat=4):
            if not (a or b or c or d):
                continue
            table = [[a,b],[c,d]]
            with self.subTest(table=table):
                self.assertEqual(self.entry.fisher_exact_2x2(table),
                                 enumerate_permutations(table))

    def test_degenerate_valid_margin_has_unit_probabilities(self):
        got = self.entry.fisher_exact_2x2(((0, 3), (0, 2)))
        self.assertEqual(got, dict.fromkeys(("less", "greater", "two_sided"), Fraction(1)))

    def test_exact_arithmetic_at_hard_limit_preserves_tiny_tails(self):
        got = self.entry.fisher_exact_2x2(((256, 0), (0, 256)))
        self.assertEqual(got["greater"], Fraction(1, comb(512, 256)))
        self.assertEqual(got["two_sided"], Fraction(2, comb(512, 256)))

    def test_invalid_counts_and_input_shapes_are_refused(self):
        for bad in (None, "1234", [[1,2,3],[4,5,6]], [[1,2],[3]],
                    [[True,1],[2,3]], [[1.0,1],[2,3]], [[-1,1],[2,3]],
                    [[0,0],[0,0]], [[257,0],[0,256]], [[10**1000,0],[0,1]]):
            with self.subTest(type=type(bad).__name__):
                with self.assertRaises(ValueError):
                    self.entry.fisher_exact_2x2(bad)

    def test_script_emits_exact_integer_ratios_in_small_json(self):
        p = subprocess.run([sys.executable, "-I", "-S", "-B", str(ENTRY)],
                           check=True, capture_output=True, timeout=5)
        self.assertEqual(p.stderr, b"")
        self.assertLessEqual(len(p.stdout), 4000)
        result = json.loads(p.stdout)
        self.assertEqual(result["table"], [[1, 9], [11, 3]])
        self.assertEqual(result["p_exact"]["two_sided"], [41, 14858])
        self.assertEqual(result["p_exact"]["less"], [41, 29716])


if __name__ == "__main__":
    unittest.main()
