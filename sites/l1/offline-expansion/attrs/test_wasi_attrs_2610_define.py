"""Offline acceptance tests for a bounded attrs 26.1.0 fixture."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import unittest

ENTRY = Path(__file__).with_name("wasi_attrs_2610_define.py")
ORIGINAL = {"sensor": {"name": "bench", "count": 3}, "batch": "cal"}
EVOLVED = {"sensor": {"name": "bench", "count": 7}, "batch": "cal"}


class AttrsFixtureTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(ENTRY.is_file(), "standalone attrs fixture not yet present")
        spec = importlib.util.spec_from_file_location("attrs_fixture", ENTRY)
        self.fixture = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.fixture)

    def test_nested_asdict_and_immutable_evolution(self):
        got = self.fixture.run_case()
        self.assertEqual(got["attrs"], "26.1.0")
        self.assertEqual(got["original"], ORIGINAL)
        self.assertEqual(got["evolved"], EVOLVED)
        self.assertEqual(got["validator_rejections"], ["bool", "above_range", "below_range"])

    def test_count_rejects_booleans_and_outside_range_on_construction(self):
        with self.assertRaises(TypeError):
            self.fixture.Sensor("bench", True)
        for count in (0, 65, -1):
            with self.subTest(count=count), self.assertRaises(ValueError):
                self.fixture.Sensor("bench", count)
        self.assertEqual(self.fixture.Sensor("bench", 1).count, 1)
        self.assertEqual(self.fixture.Sensor("bench", 64).count, 64)

    def test_split_or_wrong_zip_path_refused(self):
        g = self.fixture.verify_module_origins
        g("/work/dependency-0.zip/attrs/__init__.py",
          "/work/dependency-0.zip/attr/__init__.py")
        for bad in (
            ("/work/dependency-0.zip/attrs/__init__.py", "/stdlib/attr/__init__.py"),
            ("/work/dependency-1.zip/attrs/__init__.py", "/work/dependency-0.zip/attr/__init__.py"),
            ("/work/dependency-0.zip.bak/attrs/__init__.py", "/work/dependency-0.zip/attr/__init__.py"),
        ):
            with self.subTest(paths=bad), self.assertRaises(RuntimeError):
                g(*bad)

    def test_guest_script_prints_only_small_fixed_json(self):
        p = subprocess.run([sys.executable, "-I", "-B", str(ENTRY)],
                           capture_output=True, check=True, timeout=5)
        self.assertEqual(p.stderr, b"")
        self.assertLessEqual(len(p.stdout), 512)
        self.assertEqual(json.loads(p.stdout), {
            "attrs": "26.1.0", "original": ORIGINAL, "evolved": EVOLVED,
            "validator_rejections": ["bool", "above_range", "below_range"],
        })


if __name__ == "__main__":
    unittest.main()
