"""Stdlib-only oracle tests; no runtime, credentials or recorded user job required."""
import json
import math
import unittest

from check_fem_p1 import validate


def samples():
    return [dict(n=n, nnz=3*n-5, peak=0.25, nodal=0.0, residual=0.0,
                 l2=math.sqrt(1/(30*n**4)), energy=math.sqrt(1/(3*n**2)))
            for n in (8, 16)]


def raw(data):
    return json.dumps(data).encode()


class TestFEM(unittest.TestCase):
    def test_analytic_reference(self):
        validate(raw(samples()))

    def test_corrupt_values(self):
        for key, value in [("n", 16), ("nnz", 19.0), ("nnz", 20), ("peak", 0.25001),
                           ("peak", math.nan), ("l2", math.inf), ("energy", 0.0),
                           ("nodal", -1e-16), ("residual", False), ("residual", 1e-6),
                           ("l2", samples()[0]["l2"] + 1e-14), ("extra", 0.0)]:
            rows = samples()
            rows[0][key] = value
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                validate(raw(rows))

    def test_bad_envelopes(self):
        good = raw(samples())
        for bad in [b"", b" "*4001, b"\xff", good[:-2], good+good, b"null",
                    raw(samples()[:1]), raw(samples()[::-1]), raw([[], []]),
                    good.replace(b'"n": 8', b'"n": 1, "n": 8')]:
            with self.subTest(data=bad[:24]), self.assertRaises(ValueError):
                validate(bad)


if __name__ == "__main__":
    unittest.main()
