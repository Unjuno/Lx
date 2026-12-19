"""Test the independent exact-result checker; no SymPy, LX, guest, or network."""
import json
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import unittest

HERE = Path(__file__).resolve().parent
CHECKER = HERE / "verify_integral.py"
INPUT = "lx.sympy.rational-integral/v1"
OUTPUT = "lx.sympy.rational-integral-result/v1"


def wire(obj):
    return json.dumps(obj, sort_keys=True, allow_nan=False,
                      separators=(",", ":")).encode("ascii")


def fixture(coefficients, lower, upper):
    return wire({"schema": INPUT, "coefficients": coefficients, "lower": lower, "upper": upper})


def outcome(raw, result, **overrides):
    return wire({"schema": OUTPUT, "result": result, "input_sha256": sha256(raw).hexdigest(),
                 **overrides}) + b"\n"


LEGACY = fixture([[0, 1], [0, 1], [1, 1]], [0, 1], [1, 1])
CHANGED = fixture([[1, 2], [-3, 2], [1, 3]], [-1, 2], [3, 2])


class ExactResult(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not CHECKER.is_file():
            raise AssertionError("independent exact-result verifier is missing")
        cls.verify = staticmethod(run_path(str(CHECKER))["verify"])

    def test_legacy_exact_third(self):
        got = outcome(LEGACY, [1, 3])
        result = self.verify(LEGACY, got)
        self.assertEqual(result["result"], [1, 3])
        self.assertEqual(result["output_sha256"], sha256(got).hexdigest())
        self.assertEqual(result["input_sha256"], sha256(LEGACY).hexdigest())

    def test_changed_reverse_equal_and_signed_inputs(self):
        coefficients = [[1, 2], [-3, 2], [1, 3]]
        for raw, expected in (
            (CHANGED, [-1, 9]),
            (fixture(coefficients, [3, 2], [-1, 2]), [1, 9]),
            (fixture(coefficients, [3, 2], [3, 2]), [0, 1]),
            (fixture([[-1, 3]], [-3, 1], [3, 1]), [-2, 1]),
            (fixture([[2, 6]], [0, 3], [4, 2]), [2, 3]),
            (LEGACY + b"\n", [1, 3]),
            (fixture([[0, 1], [0, 1], [0, 1], [0, 1], [7, 11]], [-1, 1], [1, 1]), [14, 55]),
        ):
            with self.subTest(input=raw):
                self.assertEqual(self.verify(raw, outcome(raw, expected))["result"], expected)

    def test_refuses_noncanonical_or_false_rationals(self):
        for result in [[2, 6], [-1, -3], [1, 0], [True, 3], [1.0, 3],
                       [1, 4], "1/3", [1, 3, 0]]:
            with self.subTest(result=result), self.assertRaises(ValueError):
                self.verify(LEGACY, outcome(LEGACY, result))

    def test_refuses_wrong_schema_duplicate_or_extra_keys_and_bad_binding(self):
        encoded = outcome(LEGACY, [1, 3])
        for raw in [
            outcome(LEGACY, [1, 3], schema=INPUT),
            outcome(LEGACY, [1, 3], extra=0),
            outcome(LEGACY, [1, 3], input_sha256="0" * 64),
            encoded.replace(b'"result":', b'"result":[1,3],"result":'),
            b"x" * 4097,
        ]:
            with self.subTest(output=raw[:100]), self.assertRaises(ValueError):
                self.verify(LEGACY, raw)
        # Same value, but this is not the exact uploaded input.
        with self.assertRaises(ValueError):
            self.verify(LEGACY + b"\n", encoded)

    def test_refuses_noncanonical_json_bytes_and_out_of_contract_terms(self):
        canonical = outcome(LEGACY, [1, 3])
        for invalid in (canonical[:-1], canonical + b"\n", canonical.replace(b'"result":[', b'"result": [')):
            with self.subTest(output=invalid), self.assertRaises(ValueError):
                self.verify(LEGACY, invalid)
        for raw, expected in (
            (fixture([[1000001, 1]], [0, 1], [1, 1]), [1000001, 1]),
            (fixture([[1, 1000001]], [0, 1], [1, 1]), [1, 1000001]),
            (fixture([[0, 1]] * 10, [0, 1], [1, 1]), [0, 1]),
        ):
            with self.subTest(input=raw), self.assertRaises(ValueError):
                self.verify(raw, outcome(raw, expected))

    def test_refuses_malformed_scientific_input(self):
        for raw in [
            fixture([], [0, 1], [1, 1]),
            fixture([[1, 0]], [0, 1], [1, 1]),
            fixture([[True, 1]], [0, 1], [1, 1]),
            fixture([[1, 1]], [0, 0], [1, 1]),
            LEGACY.replace(b'"lower":', b'"lower":[0,1],"lower":'),
        ]:
            with self.subTest(input=raw), self.assertRaises(ValueError):
                self.verify(raw, outcome(raw, [1, 3]))


if __name__ == "__main__":
    unittest.main()
