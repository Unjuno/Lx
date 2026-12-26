import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

P = Path(__file__).resolve().parent / "verify_source.py"
SPEC = importlib.util.spec_from_file_location("stock_f12_verify", P)
V = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(V)


class PublicSourceTests(unittest.TestCase):
    def sample(self, body=b"abc", path="src/source.c"):
        return {"repository": "sunqm/libcint", "path": path, "kind": "source",
                "size": len(body), "sha256": hashlib.sha256(body).hexdigest(),
                "git": hashlib.sha1(("blob %d\0" % len(body)).encode() + body).hexdigest()}

    def test_actual_lock_structure(self):
        lock = V.load_lock()
        self.assertEqual(len(V.selected(lock, False)), 57)
        self.assertEqual(len(V.selected(lock, True)), 58)
        self.assertEqual(sum(r["size"] for r in V.selected(lock, False)), 1928664)

    def test_measured_roster(self):
        lock = V.load_lock()
        self.assertEqual(len(lock["measuredCompileOnly"]), 31)
        self.assertEqual(sum(r["dependencyCount"] for r in lock["measuredCompileOnly"]), 848)
        self.assertEqual(sum(r["repository"] == "pyscf/pyscf" for r in lock["measuredCompileOnly"]), 10)
        self.assertFalse(lock["boundary"]["recipeCompiles"])

    def test_reject_changed_measured_role(self):
        lock = copy.deepcopy(V.load_lock())
        lock["measuredCompileOnly"][-1]["path"] = "src/fmt.c"
        with self.assertRaises(ValueError):
            V.validate_lock(lock)

    def test_reject_changed_project_flags(self):
        lock = copy.deepcopy(V.load_lock())
        lock["profile"]["pyscfExtraFlags"] = ["-DWITH_F12"]
        with self.assertRaises(ValueError):
            V.validate_lock(lock)

    def test_plan(self):
        self.assertEqual(V.run(["plan"]), 0)

    def test_reject_duplicate(self):
        lock = copy.deepcopy(V.load_lock())
        lock["sources"][-1] = lock["sources"][0]
        with self.assertRaises(ValueError):
            V.validate_lock(lock)

    def test_reject_stage_overclaim(self):
        lock = copy.deepcopy(V.load_lock())
        lock["boundary"]["guest"] = True
        with self.assertRaises(ValueError):
            V.validate_lock(lock)

    def test_reject_path(self):
        for path in ("../a", "/a", "src//a", "src/./a", "src/../a"):
            with self.assertRaises(ValueError):
                V.validate_row(self.sample(path=path))

    def test_verify_synthetic_file(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t).resolve()
            (root / "src").mkdir()
            (root / "src/source.c").write_bytes(b"abc")
            self.assertEqual(V.verify_row(root, self.sample()), 3)

    def test_wrong_hash(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t).resolve()
            (root / "src").mkdir()
            (root / "src/source.c").write_bytes(b"abd")
            with self.assertRaises(ValueError):
                V.verify_row(root, self.sample())

    def test_reject_symlink_leaf(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t).resolve()
            (root / "src").mkdir()
            (root / "original").write_bytes(b"abc")
            (root / "src/source.c").symlink_to(root / "original")
            with self.assertRaises(OSError):
                V.verify_row(root, self.sample())

    def test_reject_symlink_directory(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t).resolve()
            (root / "original").mkdir()
            (root / "original/source.c").write_bytes(b"abc")
            (root / "src").symlink_to(root / "original", target_is_directory=True)
            with self.assertRaises(OSError):
                V.verify_row(root, self.sample())


if __name__ == "__main__":
    unittest.main()
