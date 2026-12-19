import hashlib
import json
import unittest
from unittest import mock

from importlib.util import spec_from_file_location, module_from_spec
from pathlib import Path

spec = spec_from_file_location('lx_sympy_integral', Path(__file__).with_name('lx_sympy_integral.py'))
project = module_from_spec(spec)
spec.loader.exec_module(project)


def req(coefficients=None, lower=None, upper=None):
    return {
        "schema": "lx.sympy.rational-integral/v1",
        "coefficients": [[0, 1], [0, 1], [1, 1]] if coefficients is None else coefficients,
        "lower": [0, 1] if lower is None else lower,
        "upper": [1, 1] if upper is None else upper,
    }


def encode(value):
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


class TestInput(unittest.TestCase):
    def test_wrapper_and_exact_byte_cap(self):
        raw = encode(req())
        self.assertEqual(project.validate(raw), req())
        padded = raw + b" " * (4096 - len(raw))
        self.assertEqual(project.validate(padded), req())
        with self.assertRaises(ValueError):
            project.validate(padded + b" ")

    def test_refuses_malformed_and_ambiguous_inputs(self):
        raw = encode(req())
        bad = [b"", b"\xff" + raw, b"\xef\xbb\xbf" + raw, raw + b"x",
               raw[:-1] + b',"lower":[0,1]}',
               raw.replace(b"[0,1]", b"[1e0,1]", 1),
               raw.replace(b"[0,1]", b"[NaN,1]", 1),
               raw.replace(b"[0,1]", b"[Infinity,1]", 1),
               b"[" * 2000 + b"0" + b"]" * 2000]
        objects = [None, [], {}, dict(req(), expression="x"),
                   dict(req(), schema="wrong"), req([]), req([[0, 1]] * 10),
                   req([[False, 1]]), req([[0, True]]), req([[0, 1.0]]),
                   req([[0, 0]]), req([[0, -1]]), req([[1000001, 1]]),
                   req([[0, 1000001]]), req([[0, 1, 2]]),
                   req(lower=["1", 2]), req(upper=[-1000001, 1])]
        for x in bad + list(map(encode, objects)):
            with self.subTest(raw=x[:75]):
                with self.assertRaises(ValueError):
                    project.validate(x)
        with self.assertRaises(TypeError):
            project.validate(raw.decode("utf-8"))

    def test_degree_and_integer_bounds_inclusive(self):
        data = req([[1000000, 1000000]] * 9, [-1000000, 1], [1000000, 1])
        self.assertEqual(project.validate(encode(data)), data)
        # Accept non-reduced inputs; the result, not the raw document, is reduced.
        self.assertEqual(project.validate(encode(req([[0, 4]], [-2, 4], [0, 9]))),
                         req([[0, 4]], [-2, 4], [0, 9]))


class TestCalculation(unittest.TestCase):
    def test_genuine_sympy_and_exact_values(self):
        coeff = [[1, 2], [-3, 2], [1, 3]]
        for data, pair in (
            (req(), [1, 3]),
            (req(coeff, [-1, 2], [3, 2]), [-1, 9]),
            (req(coeff, [3, 2], [-1, 2]), [1, 9]),
            (req(coeff, [3, 2], [6, 4]), [0, 1]),
            (req([[0, 1]] * 8 + [[1, 1]], [0, 1], [1, 1000000]), [1, 9 * 10**54]),
        ):
            with self.subTest(pair=pair):
                raw = encode(data) + b"\n"
                self.assertEqual(project.compute(raw), {
                    "schema": "lx.sympy.rational-integral-result/v1",
                    "result": pair,
                    "input_sha256": hashlib.sha256(raw).hexdigest(),
                })


class TestNamedIO(unittest.TestCase):
    def test_fixed_input_and_single_descriptor(self):
        raw = encode(req()) + b"\n"
        expected = {"schema": "lx.sympy.rational-integral-result/v1",
                    "result": [1, 3], "input_sha256": hashlib.sha256(raw).hexdigest()}
        written = bytearray()

        def short_write(fd, data):
            self.assertEqual(fd, 6)
            take = min(len(data), 7)
            written.extend(data[:take])
            return take

        opened = mock.mock_open(read_data=raw)
        with mock.patch.dict(project.os.environ, {"L1_OUTPUT_FDS": '{"integral-result":6}'}, clear=True), \
             mock.patch("builtins.open", opened), mock.patch.object(project, "compute", return_value=expected) as compute, \
             mock.patch.object(project.os, "write", side_effect=short_write):
            project.main()
        opened.assert_called_once_with("/work/input-integral.bin", "rb")
        opened().read.assert_called_once_with(4097)
        compute.assert_called_once_with(raw)
        self.assertEqual(written, (json.dumps(expected, sort_keys=True, separators=(",", ":")) + "\n").encode())

    def test_outside_named_descriptor_never_writes(self):
        for value in ("not JSON", '{"other":6}', '{"integral-result":2}',
                      '{"integral-result":true}', '{"integral-result":6,"other":7}'):
            with self.subTest(value=value):
                with mock.patch.dict(project.os.environ, {"L1_OUTPUT_FDS": value}, clear=True), \
                     mock.patch("builtins.open") as opened, mock.patch.object(project.os, "write") as writer:
                    with self.assertRaises(RuntimeError):
                        project.main()
                    opened.assert_not_called()
                    writer.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)

