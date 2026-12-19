"""The field checker is tested without scikit-fem, NumPy, jobs, or a Site."""
from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import unittest

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "verify_poisson_heat.py"


def encode(obj):
    return (json.dumps(obj, allow_nan=False, sort_keys=True, separators=(",", ":")) + "\n").encode("ascii")


def problem(qs, boundary=(7, 2, -3)):
    return encode({"schema": "lx.poisson-heat/v1", "heat": qs, "boundary": list(boundary)})


def result(key, field):
    return {"schema": "lx.poisson-heat-result/v1", "input_sha256": sha256(key).hexdigest(),
            "scikit_fem": "11.0.0", "grid_cells": 8, "temperature": field}


def manufactured():
    # K(U) = h²*[2x(1-x)+2y(1-y)] at the nodes. Averaging the per-cell
    # quadratics of the four incident cells cancels the added h² term.
    h = Q(1, 8)
    centers = [(Q(i) + Q(1, 2)) * h for i in range(8)]
    qs = [[float(2*x*(1-x) + 2*y*(1-y) + h*h) for x in centers] for y in centers]
    axis = [i * h for i in range(9)]
    u = [[float(7 + 2*x - 3*y + x*(1-x)*y*(1-y)) for x in axis] for y in axis]
    return problem(qs), u


class TestIndependentHeat(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not SOURCE.is_file():
            raise AssertionError("independent heat-field verifier is missing")
        checker = run_path(str(SOURCE))
        cls.verify = staticmethod(checker["verify"])
        cls.cell_loads = staticmethod(checker["cell_loads"])

    def test_affine_lift_with_zero_source(self):
        data = problem([[0] * 8 for _ in range(8)])
        field = [[7 + 2*i/8 - 3*j/8 for i in range(9)] for j in range(9)]
        summary = self.verify(data, encode(result(data, field)))
        self.assertEqual(summary["expected_center"], "13/2")
        self.assertEqual(summary["integrated_source"], "0")
        self.assertEqual(summary["verified_nodes"], 81)

    def test_manufactured_nonzero_exact_field(self):
        data, field = manufactured()
        summary = self.verify(data, encode(result(data, field)))
        self.assertEqual(summary["expected_center"], "105/16")
        self.assertEqual(summary["max_node_error"], 0.0)
        self.assertEqual(summary["max_free_residual"], 0.0)
        self.assertEqual(summary["verified_boundary_nodes"], 32)
        self.assertEqual(summary["verified_interior_nodes"], 49)

    def test_load_orientation_and_distinct_equal_total_fixtures(self):
        for label, column in (("left", 1), ("right", 6)):
            raw = (HERE / "fixtures" / f"heat-{label}.json").read_bytes()
            load = self.cell_loads(json.loads(raw)["heat"])
            nonzero = {(i, j): load[j][i] for j in range(9) for i in range(9) if load[j][i]}
            self.assertEqual(nonzero, {(column, 2): Q(1, 32), (column+1, 2): Q(1, 16),
                                       (column, 3): Q(1, 16), (column+1, 3): Q(1, 32)})
            self.assertEqual(sum(nonzero.values()), Q(3, 16))

    def test_rejects_wrong_axis_changed_value_and_receipt_identity(self):
        data, field = manufactured()
        bad_point = [row[:] for row in field]
        bad_point[4][4] += 1e-5
        bad_edge = [row[:] for row in field]
        bad_edge[0][0] -= 1e-5
        for bad in (
            {**result(data, field), "temperature": list(map(list, zip(*field)))},
            result(data, bad_point), result(data, bad_edge),
            {**result(data, field), "scikit_fem": "11.0.1"},
            {**result(data, field), "grid_cells": 7},
            {**result(data, field), "input_sha256": "0" * 64},
            {**result(data, field), "temperature": field[:8]},
        ):
            with self.subTest(keys=bad.keys()), self.assertRaises(ValueError):
                self.verify(data, encode(bad))
        good = encode(result(data, field))
        for bad in (good[:-1], good.replace(b'"grid_cells":8',b'"grid_cells":8,"grid_cells":8')):
            with self.subTest(bad=bad[-90:]), self.assertRaises(ValueError):
                self.verify(data, bad)

    def test_bad_input_gate(self):
        qs = [[0] * 8 for _ in range(8)]
        data, field = manufactured()
        bogus = (problem(qs[:7]), problem(qs, (7, True, -3)),
                 problem(qs, (7, 10001, -3)), data + b" " * 4096,
                 data.replace(b'"schema":',b'"schema":"fake","schema":',1))
        for bad in bogus:
            with self.subTest(input=bad[:60]), self.assertRaises(ValueError):
                self.verify(bad, encode(result(bad, field)))


if __name__ == "__main__":
    unittest.main()
