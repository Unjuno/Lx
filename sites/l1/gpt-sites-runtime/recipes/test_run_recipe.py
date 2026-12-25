import contextlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace

SPEC = importlib.util.spec_from_file_location(
    "lx_portable_recipes", Path(__file__).with_name("run-recipe.py")
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class RecipeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.folder = self.root / "example"
        self.folder.mkdir()
        (self.folder / "verify.py").write_text("print('fixture')\n")
        (self.folder / "test_verify.py").write_text("import unittest\n")
        self.data = {
            "schema": MODULE.SCHEMA, "id": "example",
            "target": "wasm32-wasip1", "stage": "source-preflight",
            "entrypoints": ["verify.py"],
            "publicInputs": [{"role": "source", "sha256": "ab" * 32}],
            "privatePrerequisites": ["target-header-overlay"],
            "evidence": {"scope": "fixture, not a runtime result"},
        }
        self.write()
        self.calls = []

    def write(self):
        (self.folder / "recipe.json").write_text(json.dumps(self.data))

    def runner(self, args, **kwargs):
        self.calls.append((args, kwargs))
        return SimpleNamespace(returncode=0)

    def invoke(self, *args, rc=0):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            result = MODULE.run(list(args), root=self.root, runner=self.runner)
        self.assertEqual(result, rc)

    def test_list_and_check_do_not_execute(self):
        self.invoke("list")
        self.invoke("check")
        self.assertEqual(self.calls, [])

    def test_exact_named_entrypoint_and_literal_args(self):
        self.invoke("run", "example", "verify.py", "--", "value with spaces", ";literal")
        args, kwargs = self.calls.pop()
        self.assertEqual(args[-3:], [str(self.folder / "verify.py"), "value with spaces", ";literal"])
        self.assertEqual(kwargs["cwd"], self.folder)
        self.assertNotIn("shell", kwargs)
        self.invoke("run", "example", "test_verify.py", rc=2)
        self.assertEqual(self.calls, [])

    def test_tests_are_separate_from_entrypoint(self):
        self.invoke("test", "example")
        args, _ = self.calls.pop()
        self.assertIn("unittest", args)
        self.assertIn("discover", args)
        self.assertNotIn(str(self.folder / "verify.py"), args)

    def test_invalid_target_stage_pin_and_privacy(self):
        for key, value in [
            ("target", "x86_64-linux"),
            ("stage", "hosted-pass"),
            ("publicInputs", [{"role": "source", "sha256": "short"}]),
            ("privatePrerequisites", ["/private/local"]),
            ("evidence", {"source": "libfile_" + "opaque123456789"}),
            ("siteActivation", True),
        ]:
            with self.subTest(key=key):
                previous = dict(self.data)
                self.data[key] = value
                self.write()
                self.invoke("check", rc=2)
                self.data = previous
        self.assertEqual(self.calls, [])

    def test_path_traversal_symlink_and_unlisted(self):
        self.data["entrypoints"] = ["../outside.py"]
        self.write()
        self.invoke("check", rc=2)
        self.data["entrypoints"] = ["link.py"]
        (self.folder / "link.py").symlink_to(self.folder / "verify.py")
        self.write()
        self.invoke("check", rc=2)
        self.invoke("run", "../example", "verify.py", rc=2)
        self.assertEqual(self.calls, [])

    def test_missing_package_tests_fail_closed(self):
        (self.folder / "test_verify.py").unlink()
        self.invoke("test", "example", rc=2)
        self.assertEqual(self.calls, [])

    def test_real_dispatch_process_and_unittest_discovery(self):
        (self.folder / "verify.py").write_text(
            "import sys\nraise SystemExit(17 if sys.argv[1:] == ['two words', ';literal'] else 19)\n"
        )
        (self.folder / "test_verify.py").write_text(
            "import unittest\nclass RealFixture(unittest.TestCase):\n"
            "    def test_one(self):\n        self.assertEqual(2 + 3, 5)\n"
        )
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(MODULE.run(
                ["run", "example", "verify.py", "--", "two words", ";literal"],
                root=self.root), 17)
            self.assertEqual(MODULE.run(["test", "example"], root=self.root), 0)

    def test_child_status_preserved(self):
        def failed(*args, **kwargs):
            return SimpleNamespace(returncode=7)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(MODULE.run(["test"], root=self.root, runner=failed), 7)


if __name__ == "__main__":
    unittest.main()
