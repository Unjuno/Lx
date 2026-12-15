"""Independent rational and admission tests for the bounded cmaes fixture."""
from fractions import Fraction as Q
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_STORED
from io import BytesIO
import os
import shutil
import unittest

import build_cmaes_zip as bundle
import wasi_cmaes_calibration as case


def normal_oracle(rows, readings):
    # Exact independent normal equations with Gauss-Jordan elimination;
    # no NumPy, CMA updates, tolerance arithmetic or guest imports.
    a = tuple(tuple(map(Q, row)) for row in rows)
    b = tuple(map(Q, readings))
    columns = tuple(zip(*a))
    dot = lambda x, y: sum(u*v for u, v in zip(x, y, strict=True))
    aug = [[dot(c, d) for d in columns] + [dot(c, b)] for c in columns]
    for i in range(len(aug)):
        v = aug[i][i]
        if v <= 0:
            raise AssertionError("rank deficiency in independent oracle")
        aug[i] = [x/v for x in aug[i]]
        for j in range(len(aug)):
            if i != j:
                c = aug[j][i]
                aug[j] = [x-c*y for x, y in zip(aug[j], aug[i], strict=True)]
    x = tuple(row[-1] for row in aug)
    fmin = sum((dot(row, x)-z)**2 for row, z in zip(a, b, strict=True))
    return x, fmin


class Calibration(unittest.TestCase):
    def test_overdetermined_exact_oracle(self):
        x, loss = normal_oracle(case.A, case.Y)
        self.assertEqual(x, (Q(1, 2), Q(-3, 4), Q(5, 4)))
        self.assertEqual(loss, Q(12255, 16384))
        self.assertTrue(all(a < xi < b for xi, (a, b) in zip(x, case.BOUNDS)))
        self.assertEqual(case.objective(case.START), float(Q(2546655, 16384)))

    def test_exact_dependency_reproducible_candidate(self):
        out = case.calibrate()
        self.assertEqual(out, case.calibrate())
        self.assertEqual(out["cmaes"], "0.13.1")
        self.assertEqual(out["evaluations"], 1+8*out["generations"])
        self.assertTrue(1 < out["evaluations"] <= 385)
        self.assertGreaterEqual(out["gap"], -2e-12)
        self.assertLessEqual(out["gap"], 1e-5)
        independent = sum((sum(Q(x)*Q(c) for x,c in zip(out["best_x"], row)) - Q(z))**2
                          for row,z in zip(case.A, case.Y))
        self.assertAlmostEqual(out["best_loss"], float(independent), delta=1e-11)

    def test_budget_exhaustion_and_invalid_input_are_not_success(self):
        with self.assertRaises(ArithmeticError):
            case.calibrate(max_generations=1)
        for n in (0,49,48.0,True):
            with self.assertRaises(ValueError):
                case.calibrate(max_generations=n)
        for bad in ((0,0), (False,0,1), (-3,0,1), (0,float("nan"),1), (0,0,float("inf"))):
            with self.assertRaises(ValueError):
                case.objective(bad)

    def test_pins_license_order_and_corruption(self):
        root = Path(os.environ["LX_CMAES_PINNED_SOURCE"])
        raw = bundle.build(root)
        self.assertEqual(raw, bundle.build(root))
        self.assertLess(len(raw), 256*1024)
        self.assertEqual(sha256(raw).hexdigest(), bundle.PROVEN_BUNDLE_SHA256)
        with ZipFile(BytesIO(raw)) as z:
            names = z.namelist()
            self.assertEqual(names, sorted(names))
            self.assertEqual(len(names), 14)
            self.assertTrue(all(x.compress_type == ZIP_STORED for x in z.infolist()))
            self.assertIn(b"MIT License", z.read("cmaes/LICENSE.txt"))
            self.assertNotIn("cmaes/safe_cma.py", names)
        with TemporaryDirectory() as d:
            staged = Path(d)/"isolated-upstream"
            shutil.copytree(root, staged)
            p = staged/"cmaes"/"_cma.py"
            p.write_bytes(p.read_bytes()+b"\n")
            with self.assertRaisesRegex(ValueError, "immutable source mismatch"):
                bundle.build(staged)


if __name__ == "__main__":
    unittest.main()
