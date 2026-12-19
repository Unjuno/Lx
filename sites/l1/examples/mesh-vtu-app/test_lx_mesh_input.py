import itertools
import json
import unittest

from pathlib import Path
from runpy import run_path

_contract = run_path(str(Path(__file__).with_name("lx_mesh_input.py")))
MAX_INPUT_BYTES, SCHEMA, validate = (_contract[k] for k in ("MAX_INPUT_BYTES", "SCHEMA", "validate"))


def mesh():
    return {
        "schema": SCHEMA,
        "points": [[0, 0, 0], [1, 0, 0], [0, 1, 0]],
        "triangles": [[0, 1, 2]],
        "temperature": [1, 2, 3],
    }


def encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


class MeshInputTests(unittest.TestCase):
    def test_original_values(self):
        p = mesh()
        validated = validate(encode(p))
        self.assertEqual(p, validated)
        self.assertIs(type(validated["points"][0][0]), float)
        self.assertIs(type(validated["triangles"][0][0]), int)
        self.assertIs(type(validated["temperature"][0]), float)

    def test_changed_geometry_and_signed_fields(self):
        data = dict(mesh(), points=[[0, 0, 0], [2, 0, 0], [0, 3, 0], [2, 3, 1.5]],
                    triangles=[[0, 1, 2], [1, 3, 2]], temperature=[-4, 0.5, 7, 10])
        self.assertEqual(data, validate(encode(data)))

    def test_exact_caps_and_large_finite_value(self):
        data = dict(mesh(), points=[[i, i * i, 1e6 if i % 2 == 0 else -1e6] for i in range(64)],
                    triangles=list(itertools.islice(itertools.combinations(range(64), 3), 96)),
                    temperature=[-1e6] * 63 + [1e6])
        valid = validate(encode(data))
        self.assertEqual(len(valid["points"]), 64)
        self.assertEqual(len(valid["triangles"]), 96)
        self.assertEqual(valid["temperature"][-1], 1e6)

    def test_byte_cap_including_whitespace(self):
        raw = encode(mesh())
        exact = raw + b" " * (MAX_INPUT_BYTES - len(raw))
        self.assertEqual(MAX_INPUT_BYTES, 65536)
        self.assertEqual(mesh(), validate(exact))
        with self.assertRaises(ValueError):
            validate(exact + b" ")

    def test_exact_fields_and_schema(self):
        for value in ([], None, {}, dict(mesh(), schema=1), dict(mesh(), schema="wrong"),
                      dict(mesh(), point_data={}), {k: v for k, v in mesh().items() if k != "points"}):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    validate(encode(value))

    def test_coordinate_and_temperature_errors(self):
        for field, raw in (
            ("points", [[0, 0]] * 3),
            ("points", [[0, 0, 0]] * 2),
            ("points", [[0, 0, 0]] * 65),
            ("points", [[0, 0, 0], [1, True, 0], [0, 1, 0]]),
            ("points", [[0, 0, 0], [1, 1000000.01, 0], [0, 1, 0]]),
            ("points", [[0, 0, 0], [1, float("inf"), 0], [0, 1, 0]]),
            ("temperature", [0, 1]),
            ("temperature", [1, "2", 3]),
            ("temperature", [1, None, 3]),
            ("temperature", [1, 2, False]),
            ("temperature", [1, 2, -1000001]),
            ("temperature", [1, 2, float("nan")]),
        ):
            with self.subTest(field=field, raw=raw):
                with self.assertRaises(ValueError):
                    validate(encode(dict(mesh(), **{field: raw})))

    def test_triangle_errors(self):
        for raw in ([], [[0, 1]], [[0, 1, 2, 3]], [[0, 0, 1]], [[0, 1, -1]],
                    [[0, 1, 3]], [[False, 1, 2]], [[0.0, 1, 2]], [[0, 1, 2]] * 97):
            with self.subTest(raw=raw):
                with self.assertRaises(ValueError):
                    validate(encode(dict(mesh(), triangles=raw)))

    def test_duplicate_face_under_any_order(self):
        for face in itertools.permutations((0, 1, 2)):
            with self.subTest(order=face):
                with self.assertRaisesRegex(ValueError, "duplicate triangle"):
                    validate(encode(dict(mesh(), triangles=[[0, 1, 2], list(face)])))

    def test_distinct_indices_do_not_allow_zero_area(self):
        for points in (
            [[0, 0, 0], [1, 1, 1], [-1, -1, -1]],
            [[-1, 2, 3], [-1, 2, 3], [1, 0, 2]],
            [[0, 0, 0], [1e-200, 0, 0], [0, 1e-200, 0]],
        ):
            with self.subTest(points=points):
                with self.assertRaisesRegex(ValueError, "nonzero area"):
                    validate(encode(dict(mesh(), points=points)))

    def test_three_dimensions_and_no_epsilon_cutoff(self):
        for points in (
            [[0, 0, 0], [0, 0, 1], [0, 1, 0]],
            [[0, 0, 0], [1e-12, 0, 0], [0, 1e-12, 0]],
        ):
            with self.subTest(points=points):
                data = dict(mesh(), points=points, triangles=[[2, 1, 0]])
                self.assertEqual(data, validate(encode(data)))

    def test_strict_json(self):
        raw = encode(mesh())
        for broken in (
            b"",
            raw + b" unexpected",
            b"\xff" + raw,
            b"\xef\xbb\xbf" + raw,
            raw[:-1] + b',"schema":"lx.meshio.vtu/v1"}',
            raw.replace(b"[1,2,3]", b"[1,2,1e999]"),
            b"[" * 2000 + b"0" + b"]" * 2000,
        ):
            with self.subTest(prefix=broken[:38]):
                with self.assertRaises(ValueError):
                    validate(broken)
        with self.assertRaises(TypeError):
            validate(raw.decode("utf-8"))


if __name__ == "__main__":
    unittest.main(verbosity=2)

