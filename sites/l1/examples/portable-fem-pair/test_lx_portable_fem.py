import hashlib
from io import StringIO
import json
import unittest
from unittest import mock

import lx_portable_fem as project


SCHEMA = "lx.portable-fem/v1"


def package(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":")).encode() + b"\n"


def heat(*, active=None):
    q = [[0 for _ in range(8)] for _ in range(8)]
    if active is not None:
        y, x = active
        q[y][x] = 12
    return {"schema": SCHEMA, "mode": "heat", "heat": q, "boundary": [7, 2, -3]}


def legacy():
    return {"schema": SCHEMA, "mode": "legacy-sine"}


class PortableFemTests(unittest.TestCase):
    def test_exact_inputs_and_limit(self):
        self.assertEqual(project.validate(package(legacy())), legacy())
        self.assertEqual(project.validate(package(heat())), heat())
        raw = package(legacy())
        full = raw + b" " * (4096 - len(raw))
        self.assertEqual(project.validate(full), legacy())
        with self.assertRaises(ValueError):
            project.validate(full + b" ")
        bad = [
            b"\xff", b"\xef\xbb\xbf" + raw, raw + b"x",
            b'{"mode":"heat","mode":"legacy-sine","schema":"lx.portable-fem/v1"}',
            package(dict(legacy(), heat=[])), package(dict(legacy(), mode="script")),
            package(dict(heat(), heat=[[0] * 8] * 7)), package(dict(heat(), boundary=[0, False, 0])),
            package(dict(heat(), boundary=[0, 10001, 0])),
            package(dict(heat(), boundary=[0, float("inf"), 0])),
            package(dict(heat(), extra="x")),
        ]
        for entry in bad:
            with self.subTest(prefix=entry[:45]):
                with self.assertRaises(ValueError):
                    project.validate(entry)
        with self.assertRaises(TypeError):
            project.validate(raw.decode())

    def test_legacy_reproduces_exact_case_shape(self):
        raw = package(legacy())
        metrics, vtu = project.compute(raw)
        self.assertEqual(metrics["mode"], "legacy-sine")
        self.assertEqual(metrics["input_sha256"], hashlib.sha256(raw).hexdigest())
        self.assertAlmostEqual(metrics["l2_error"], 0.042267342667656846, delta=1e-10)
        self.assertEqual((metrics["points"], metrics["triangles"]), (81, 128))
        self.assertEqual(metrics["vtu_sha256"], hashlib.sha256(vtu).hexdigest())
        self.assertIn(b'compressor="vtkZLibDataCompressor"', vtu)
        self.assertLessEqual(len(vtu), 16384)

    def test_affine_heat_uses_one_original_compute_and_all_flux(self):
        import lx_poisson_heat
        import meshio
        import numpy as np
        raw = package(heat())
        with mock.patch.object(lx_poisson_heat, "compute", wraps=lx_poisson_heat.compute) as original:
            record, vtu = project.compute(raw)
        self.assertEqual(original.call_count, 1)
        self.assertIsNone(record["l2_error"])
        proved = meshio.read(StringIO(vtu.decode()), file_format="vtu")
        expected_temp = [7 + (2*x - 3*y)/8 for y in range(9) for x in range(9)]
        self.assertTrue(np.allclose(proved.point_data["temperature"], expected_temp, rtol=0, atol=1e-11))
        expected_flux = np.tile([-2, 3, 0], (128, 1))
        self.assertTrue(np.allclose(proved.cell_data["heat_flux"][0], expected_flux, rtol=0, atol=1e-10))
        self.assertAlmostEqual(record["flux_max"], 13**0.5, delta=1e-10)
        self.assertEqual(proved.cells[0].data[:2].tolist(), [[0, 1, 9], [1, 10, 9]])

    def test_changed_source_changes_raw_vtu_and_cells(self):
        left, left_vtu = project.compute(package(heat(active=(2, 1))))
        right, right_vtu = project.compute(package(heat(active=(2, 6))))
        self.assertNotEqual(left_vtu, right_vtu)
        self.assertGreater(left["temperature"][3][2] - right["temperature"][3][2], 1e-3)
        self.assertGreater(right["temperature"][3][6] - left["temperature"][3][6], 1e-3)

    def test_main_emits_both_only_after_success(self):
        fds = '{"fem-metrics":5,"fem-field":6}'
        raw = package(legacy())
        opened = mock.mock_open(read_data=raw)
        got = {5: bytearray(), 6: bytearray()}
        out = ({"schema": "lx.portable-fem-result/v1"}, b"vtk-test")
        def short_write(fd, chunk):
            n = min(len(chunk), 5)
            got[fd].extend(chunk[:n])
            return n
        with mock.patch.dict(project.os.environ, {"L1_OUTPUT_FDS": fds}, clear=True), \
             mock.patch("builtins.open", opened), mock.patch.object(project, "compute", return_value=out) as compute, \
             mock.patch.object(project.os, "write", side_effect=short_write):
            project.main()
        compute.assert_called_once_with(raw)
        opened.assert_called_once_with("/work/input-fem.bin", "rb")
        opened().read.assert_called_once_with(4097)
        self.assertEqual(got[5], package(out[0]))
        self.assertEqual(got[6], out[1])
        with mock.patch.dict(project.os.environ, {"L1_OUTPUT_FDS": fds}, clear=True), \
             mock.patch("builtins.open", opened), \
             mock.patch.object(project, "compute", return_value=(out[0], b"v" * 16385)), \
             mock.patch.object(project.os, "write") as w:
            with self.assertRaises(RuntimeError):
                project.main()
            w.assert_not_called()

    def test_wrong_descriptors_refuse_before_input(self):
        for value in ('{}', '{"fem-metrics":1,"fem-field":6}', '{"fem-metrics":6,"fem-field":6}',
                      '{"fem-metrics":5,"fem-field":true}', '{"fem-metrics":5,"fem-field":6,"evil":7}',
                      '{"fem-metrics":5,"fem-field":6,"fem-field":7}'):
            with self.subTest(value=value):
                with mock.patch.dict(project.os.environ, {"L1_OUTPUT_FDS": value}, clear=True), \
                     mock.patch("builtins.open") as opened, mock.patch.object(project.os, "write") as writer:
                    with self.assertRaises(RuntimeError):
                        project.main()
                    opened.assert_not_called()
                    writer.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)

