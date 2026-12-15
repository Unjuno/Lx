"""Analyze exact finite-product variance shares, independently of SALib."""
from fractions import Fraction as Q
import importlib.util
import json
from pathlib import Path
import random
import subprocess
import sys
import unittest

ENTRY = Path(__file__).with_name("wasi_sobol_product_table.py")


def centered_effect_oracle(table):
    h, w = len(table), len(table[0])
    values = [Q(x) for row in table for x in row]
    mean = sum(values) / (h * w)
    rows = [sum(map(Q, row)) / w - mean for row in table]
    cols = [sum(map(Q, col)) / h - mean for col in zip(*table)]
    errors = [Q(x) - mean - rows[i] - cols[j]
              for i, row in enumerate(table) for j, x in enumerate(row)]
    v = sum((x - mean)**2 for x in values) / (h*w)
    x = sum(a*a for a in rows) / h
    y = sum(a*a for a in cols) / w
    xy = sum(a*a for a in errors) / (h*w)
    assert x + y + xy == v
    return {"mean":mean, "variance":v, "first_order":(x/v,y/v),
            "total_order":((x+xy)/v,(y+xy)/v), "interaction":xy/v}


class SobolTableTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(ENTRY.is_file(), "finite product table candidate is not yet implemented")
        spec = importlib.util.spec_from_file_location("sobol_product_fixture", ENTRY)
        self.f = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.f)

    def test_analytic_two_factor_and_interaction(self):
        got = self.f.decompose_equal_product_table([[-1,-3],[-5,9]])
        self.assertEqual(got,{"mean":Q(0),"variance":Q(29),
            "first_order":(Q(4,29),Q(9,29)),"total_order":(Q(20,29),Q(25,29)),
            "interaction":Q(16,29)})

    def test_independent_centered_residual_oracle_on_rectangles(self):
        rng = random.Random(99451)
        for h,w in ((2,3),(3,2),(4,7),(7,4),(2,32),(32,2),(32,32)):
            for _ in range(4):
                tab = [[rng.randrange(-98,99) for _ in range(w)] for _ in range(h)]
                self.assertEqual(self.f.decompose_equal_product_table(tab),centered_effect_oracle(tab))

    def test_one_axis_only_and_pure_interaction_are_distinct(self):
        x = self.f.decompose_equal_product_table([[-2,-2,-2],[9,9,9]])
        xy = self.f.decompose_equal_product_table([[1,-1],[-1,1]])
        self.assertEqual((x["first_order"],x["total_order"],x["interaction"]),
                         ((Q(1),Q(0)),(Q(1),Q(0)),Q(0)))
        self.assertEqual((xy["first_order"],xy["total_order"],xy["interaction"]),
                         ((Q(0),Q(0)),(Q(1),Q(1)),Q(1)))

    def test_transposing_axes_swaps_the_indices(self):
        a = [[0,3,7],[-1,5,2]]
        r = self.f.decompose_equal_product_table(a)
        q = self.f.decompose_equal_product_table([list(t) for t in zip(*a)])
        self.assertEqual(q["first_order"],r["first_order"][::-1])
        self.assertEqual(q["total_order"],r["total_order"][::-1])
        self.assertEqual(q["interaction"],r["interaction"])

    def test_unsafe_or_degenerate_input_refused(self):
        for bad in (None,[],[[1,2]],[[1],[2]],[[1,2],[3]],[[0,0],[0,0]],
                    [[True,3],[5,7]],[[1.0,3],[5,7]],[[1,2],[3,10**1000]],
                    [[0,1]]*33, [list(range(33)),list(range(33))]):
            with self.subTest(table_shape=str(type(bad))), self.assertRaises(ValueError):
                self.f.decompose_equal_product_table(bad)

    def test_fixed_script_prints_small_canonical_json_without_dependencies(self):
        r = subprocess.run([sys.executable,"-I","-S","-B",str(ENTRY)],capture_output=True,check=True,timeout=5)
        self.assertEqual(r.stderr,b"")
        self.assertLessEqual(len(r.stdout),512)
        d = json.loads(r.stdout)
        self.assertEqual(d["shape"],[2,2])
        self.assertEqual(d["interaction"],[16,29])
        self.assertEqual(d["first_order"],[[4,29],[9,29]])
        self.assertEqual(d["total_order"],[[20,29],[25,29]])


if __name__ == "__main__":
    unittest.main()
