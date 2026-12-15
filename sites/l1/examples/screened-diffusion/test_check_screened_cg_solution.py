"""Tests for consuming retained named diffusion artifacts, not re-solving them."""
from hashlib import sha256
from json import dumps, loads
from math import fsum, sqrt
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

CHECK = Path(__file__).with_name("check_screened_cg_solution.py")
H, W = 8, 11


def pack(values):
    return struct.pack("<" + "d" * len(values), *values)


def digest(blob):
    return sha256(blob).hexdigest()


def grid_for(rhs, h=H, w=W):
    return dumps({"schema": "lx.screened-diffusion/v1", "rows": h, "cols": w,
                  "rhs_sha256": digest(rhs)}).encode()


def boundary_fixture():
    # For each exact nonzero solution coefficient, deposit its independently
    # known column of A. Three corner/interior impulses also catch row wrapping.
    rhs, x = [0.0]*(H*W), [0.0]*(H*W)
    for k, value, neighbors in (
        (W-1, 0.5, (W-2, 2*W-1)),
        (W, -0.75, (0, W+1, 2*W)),
        (4*W+5, 0.25, (3*W+5, 4*W+4, 4*W+6, 5*W+5)),
    ):
        x[k] = value
        rhs[k] += 13*value
        for n in neighbors:
            rhs[n] -= 3*value
    return rhs, x


class DownstreamCase(unittest.TestCase):
    def execute(self, grid, rhs, solution, *, expected=None):
        with TemporaryDirectory() as base:
            command = [sys.executable, "-B", str(CHECK)]
            for name, data in (("grid", grid), ("rhs", rhs), ("solution", solution)):
                p = Path(base) / (name + ".bin")
                p.write_bytes(data)
                command.extend(("--"+name, str(p),
                                "--"+name+"-sha256", (expected or {}).get(name, digest(data))))
            return subprocess.run(command, capture_output=True, text=True, check=False, timeout=5)

    def test_exact_solution_and_independent_corner_residual(self):
        b, x = boundary_fixture()
        rhs = pack(b)
        x[W-1] += 2**-35
        u = pack(x)
        grid = grid_for(rhs)
        result = self.execute(grid, rhs, u)
        self.assertEqual(result.returncode, 0, result.stderr)
        record = loads(result.stdout)
        self.assertEqual(record["shape"], [H, W])
        self.assertEqual(record["grid_sha256"], digest(grid))
        self.assertEqual(record["rhs_sha256"], digest(rhs))
        self.assertEqual(record["solution_sha256"], digest(u))
        # Corner column has one diagonal 13 and only two neighbors of -3.
        expected = sqrt(187)*2**-35 / sqrt(fsum(v*v for v in b))
        self.assertAlmostEqual(record["relative_residual"] / expected, 1.0, delta=5e-6)
        self.assertEqual(self.execute(grid, rhs, pack(boundary_fixture()[1])).returncode, 0)

    def test_rehashed_but_wrong_solution_is_different_from_missing_receipt(self):
        b, x = boundary_fixture()
        rhs = pack(b)
        x[W-1] += 2**-15
        result = self.execute(grid_for(rhs), rhs, pack(x))
        self.assertEqual(result.returncode, 1)
        self.assertFalse(result.stdout)
        self.assertIn("residual", result.stderr)

    def test_independent_digest_guards_and_inner_rhs_binding(self):
        b, x = boundary_fixture()
        rhs, u = pack(b), pack(x)
        grid = grid_for(rhs)
        for name in ("grid", "rhs", "solution"):
            with self.subTest(name=name):
                result = self.execute(grid, rhs, u, expected={name: "f"*64})
                self.assertEqual(result.returncode, 1)
                self.assertIn(name + " SHA-256", result.stderr)
        wrong_grid = grid.replace(digest(rhs).encode(), b"0"*64)
        result = self.execute(wrong_grid, rhs, u)
        self.assertEqual(result.returncode, 1)
        self.assertIn("grid RHS SHA-256", result.stderr)

    def test_rejects_oversize_wrong_shape_nonfinite_and_truncation(self):
        b, x = boundary_fixture()
        rhs, u = pack(b), pack(x)
        good_grid = grid_for(rhs)
        for label, diagnostic, grid, rr, us in (
            ("oversize-header", "grid length", good_grid.ljust(513, b" "), rhs, u),
            ("duplicate-field", "duplicate grid field", b'{"rows":8,'+good_grid[1:], rhs, u),
            ("bool-dimension", "grid shape", grid_for(rhs, True, W), rhs, u),
            ("cell-cap", "grid shape", grid_for(rhs, 96, 97), rhs, u),
            ("truncation", "solution length", good_grid, rhs, u[:-1]),
            ("trailing-byte", "solution length", good_grid, rhs, u+b"\x00"),
            ("nan-output", "non-finite", good_grid, rhs, pack([float("nan")]+x[1:])),
            ("nonfinite-rhs", "non-finite", grid_for(pack([float("inf")]+b[1:])),
                                pack([float("inf")]+b[1:]), u),
        ):
            with self.subTest(label=label):
                result = self.execute(grid, rr, us)
                self.assertEqual(result.returncode, 1)
                self.assertFalse(result.stdout)
                self.assertIn(diagnostic, result.stderr)

    def test_zero_and_supported_scale_limits(self):
        b, x = boundary_fixture()
        zero = bytes(H*W*8)
        result = self.execute(grid_for(zero), zero, zero)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(loads(result.stdout)["relative_residual"], 0.0)
        self.assertEqual(self.execute(grid_for(zero), zero,
                                      pack([5e-324]+[0.0]*(H*W-1))).returncode, 1)
        for scale in (1e-90,1e90):
            rhs = pack([v*scale for v in b])
            result = self.execute(grid_for(rhs), rhs, pack([v*scale for v in x]))
            self.assertEqual(result.returncode, 0, result.stderr)
        for scale in (1e-105,1e105):
            rhs = pack([v*scale for v in b])
            self.assertEqual(self.execute(grid_for(rhs), rhs, pack([v*scale for v in x])).returncode, 1)


if __name__ == "__main__":
    unittest.main()
