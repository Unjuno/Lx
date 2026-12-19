import hashlib
import json
import unittest
from unittest import mock

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

spec = spec_from_file_location('lx_poisson_heat', Path(__file__).with_name('lx_poisson_heat.py'))
p = module_from_spec(spec)
spec.loader.exec_module(p)


def req(*, at=None, q=12, boundary=(7, 2, -3)):
    heat = [[0 for _ in range(8)] for _ in range(8)]
    if at is not None:
        y, x = at
        heat[y][x] = q
    return {"schema": "lx.poisson-heat/v1", "heat": heat, "boundary": list(boundary)}


def raw(value):
    return json.dumps(value, separators=(",", ":")).encode("utf-8")


class TestPoissonProject(unittest.TestCase):
    def test_limiting_input_and_shape(self):
        data = req(at=(0, 7), q=-1e4, boundary=(1e4, -1e4, 0))
        source = raw(data)
        self.assertEqual(p.validate(source), data)
        cap = source + b" " * (4096 - len(source))
        self.assertEqual(p.validate(cap), data)
        with self.assertRaises(ValueError):
            p.validate(cap + b" ")

    def test_invalid_input_and_duplicate_json(self):
        data = req()
        for bad in (
            b"", b"\xff", raw(data) + b"x", raw(data)[:-1] + b',"heat":[]}',
            b"[" * 1800 + b"0" + b"]" * 1800,
            raw([]), raw(dict(data, mesh=[], boundary=[0, 0, 0])),
            raw(dict(data, schema="not right")),
            raw(dict(data, heat=[[0] * 8] * 7)),
            raw(dict(data, heat=data["heat"][:-1] + [[0] * 7])),
            raw(dict(data, heat=[[False] + [0] * 7] + data["heat"][1:])),
            raw(req(at=(2, 4), q=10000.1)), raw(req(at=(2, 4), q=float("inf"))),
            raw(dict(data, boundary={"c": 0, "a": 0, "b": 0})),
            raw(req(boundary=(0, 0, float("nan")))), raw(req(boundary=(0, False, 0))),
        ):
            with self.subTest(raw=bad[:48]):
                with self.assertRaises(ValueError):
                    p.validate(bad)
        with self.assertRaises(TypeError):
            p.validate(raw(data).decode("utf-8"))

    def test_zero_source_returns_affine_harmonic_field(self):
        source = raw(req()) + b"\n"
        r = p.compute(source)
        self.assertEqual(set(r), {"schema", "input_sha256", "scikit_fem", "grid_cells", "temperature"})
        self.assertEqual(r["schema"], "lx.poisson-heat-result/v1")
        self.assertEqual(r["grid_cells"], 8)
        self.assertEqual(r["scikit_fem"], "11.0.0")
        self.assertEqual(r["input_sha256"], hashlib.sha256(source).hexdigest())
        self.assertEqual([len(row) for row in r["temperature"]], [9] * 9)
        for y, row in enumerate(r["temperature"]):
            for x, v in enumerate(row):
                self.assertAlmostEqual(v, 7 + (2*x - 3*y)/8, delta=1e-11)

    def test_same_total_different_local_temperature(self):
        left = p.compute(raw(req(at=(2, 1))))
        right = p.compute(raw(req(at=(2, 6))))
        a, b = left["temperature"], right["temperature"]
        self.assertGreater(a[3][2] - b[3][2], 1e-3)
        self.assertGreater(b[3][6] - a[3][6], 1e-3)
        self.assertNotEqual(left["input_sha256"], right["input_sha256"])
        for j in range(9):
            for i in range(9):
                if i in (0, 8) or j in (0, 8):
                    self.assertEqual(a[j][i], b[j][i])
                    self.assertEqual(a[j][i], 7 + (2*i - 3*j)/8)

    def test_named_output_and_fixed_mount(self):
        doc = raw(req())
        expected = {"schema": "lx.poisson-heat-result/v1", "grid_cells": 8}
        opened = mock.mock_open(read_data=doc)
        recorded = bytearray()
        def short_write(fd, data):
            self.assertEqual(fd, 4)
            n = min(9, len(data))
            recorded.extend(data[:n])
            return n
        with mock.patch.dict(p.os.environ, {"L1_OUTPUT_FDS": '{"heat-field":4}'}, clear=True), \
             mock.patch("builtins.open", opened), mock.patch.object(p, "compute", return_value=expected) as c, \
             mock.patch.object(p.os, "write", side_effect=short_write):
            p.main()
        c.assert_called_once_with(doc)
        opened.assert_called_once_with("/work/input-heat.bin", "rb")
        opened().read.assert_called_once_with(4097)
        self.assertEqual(recorded, (json.dumps(expected, sort_keys=True, separators=(",", ":")) + "\n").encode())

    def test_wrong_output_fd_never_reads_input(self):
        for value in ('{}', 'bad', '{"heat-field":1}', '{"heat-field":true}',
                      '{"heat-field":4,"other":5}', '{"heat-field":4,"heat-field":5}'):
            with self.subTest(value=value):
                with mock.patch.dict(p.os.environ, {"L1_OUTPUT_FDS": value}, clear=True), \
                     mock.patch("builtins.open") as opened, mock.patch.object(p.os,"write") as writer:
                    with self.assertRaises(RuntimeError):
                        p.main()
                    opened.assert_not_called()
                    writer.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)

