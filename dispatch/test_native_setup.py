import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import native_setup
from native_engine import build_id

class Response(io.BytesIO):
    def __init__(self, raw, url="https://files.pythonhosted.org/packages/tiny.whl"):
        super().__init__(raw)
        self.url = url
    def geturl(self):
        return self.url

class NativeSetup(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def row(self, raw):
        return {"filename": "tiny.whl", "bytes": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(),
                "url": "https://files.pythonhosted.org/packages/tiny.whl"}

    def test_existing_target_never_touched(self):
        home = self.root / "existing"
        home.mkdir()
        marker = home / "keep"
        marker.write_text("original")
        with patch("native_setup.check_platform"), self.assertRaises(FileExistsError):
            native_setup.setup(home, wheel_dir=self.root)
        self.assertEqual(marker.read_text(), "original")

    def test_bad_runtime_cleans_only_new_installation(self):
        home = self.root / "new"
        with patch("native_setup.check_platform"), patch(
                "native_setup.prepare", side_effect=ValueError("wrong pinned wheel")):
            with self.assertRaisesRegex(ValueError, "wrong pinned wheel"):
                native_setup.setup(home, wheel_dir=self.root)
        self.assertFalse(home.exists())
        self.assertTrue(self.root.is_dir())

    def test_download_checks_size_digest_and_final_origin(self):
        raw = b"fixed reviewed bytes"
        for actual, url in [
            (raw + b"x", "https://files.pythonhosted.org/packages/tiny.whl"),
            (raw[:-1], "https://files.pythonhosted.org/packages/tiny.whl"),
            (b"x" * len(raw), "https://files.pythonhosted.org/packages/tiny.whl"),
            (raw, "https://example.invalid/tiny.whl"),
        ]:
            with self.subTest(actual=actual, url=url):
                dest = self.root / "wheels"
                with patch("native_setup.locked_wheels", return_value=[self.row(raw)]), patch(
                        "native_setup.urlopen", return_value=Response(actual, url)):
                    with self.assertRaises(ValueError):
                        native_setup.download_wheels(dest)
                self.assertFalse(dest.exists())
        dest = self.root / "valid"
        with patch("native_setup.locked_wheels", return_value=[self.row(raw)]), patch(
                "native_setup.urlopen", return_value=Response(raw)):
            self.assertEqual(native_setup.download_wheels(dest), dest)
        self.assertEqual((dest / "tiny.whl").read_bytes(), raw)

    def test_launcher_handles_paths_and_ignores_pythonpath(self):
        # Exercise a real child process; filenames are literal data, no shell.
        dispatch = self.root / "source with spaces $()"
        dispatch.mkdir()
        (dispatch / "native_cli.py").write_text(
            "import json\ndef main(argv=None):\n print(json.dumps(argv));return 0\n"
        )
        unwanted = self.root / "unwanted"
        unwanted.mkdir()
        (unwanted / "native_cli.py").write_text("raise RuntimeError('inherited import')\n")
        home = self.root / "state with spaces"
        def prepared(wheels, runtime):
            runtime.mkdir()
            return {"files": 2, "expanded_bytes": 20}
        with patch("native_setup.check_platform"), patch(
                "native_setup.__file__", str(dispatch / "native_setup.py")), patch(
                "native_setup.prepare", side_effect=prepared), patch(
                "native_setup.verify_prepared", return_value={"runtime_build": build_id()}):
            result = native_setup.setup(home, wheel_dir=self.root)
        self.assertEqual((home.stat().st_mode & 0o777), 0o700)
        self.assertEqual(((home / "jobs.db").stat().st_mode & 0o777), 0o600)
        self.assertEqual(result["guest_starts"], 0)
        marker = self.root / "startup-marker"
        (unwanted / "sitecustomize.py").write_text("from pathlib import Path;Path(" + repr(str(marker)) + ").write_text('unexpected startup')\n")
        env = dict(os.environ, PYTHONPATH=str(unwanted))
        child = subprocess.run([str(home / "lx"), "result", "literal $()"], env=env,
                               check=True, text=True, capture_output=True)
        self.assertFalse(marker.exists(), "launcher imported inherited sitecustomize")
        self.assertEqual(json.loads(child.stdout),
                         ["--db", str(home / "jobs.db"), "result", "literal $()"])
        self.assertEqual(json.loads((home / "installation.json").read_text())["origin"],
                         result["origin"])

    def test_source_change_during_setup_is_not_accepted(self):
        def prepared(wheels, runtime):
            runtime.mkdir()
            return {"files": 2, "expanded_bytes": 20}
        home = self.root / "changed"
        with patch("native_setup.check_platform"), patch(
                "native_setup.prepare", side_effect=prepared), patch(
                "native_setup.verify_prepared", return_value={"runtime_build": "0" * 64}):
            with self.assertRaisesRegex(ValueError, "source changed"):
                native_setup.setup(home, wheel_dir=self.root)
        self.assertFalse(home.exists())

if __name__ == "__main__":
    unittest.main()
