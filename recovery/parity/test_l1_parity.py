"""Offline regression cases for the L1 parity CLI; no submitted jobs."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
OUTPUT = '{"dot":32,"gradient":[2.0,4.0,6.0],"ols":[2.0,1.0],"root":1.41421356,"solve":[2.0,3.0]}\n'


class ParityTest(unittest.TestCase):
    def test_capture(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            js = root / "dist/server/index.js"
            js.parent.mkdir(parents=True)
            build = "a" * 64
            js.write_text(f'const l1BuildRuntimeDigest = "{build}";\n')
            local, live = root / "local.json", root / "live.json"
            local.write_text(json.dumps({"result": OUTPUT}))
            manifest = {"source_sha256": hashlib.sha256((HERE / "l1_numeric.py").read_bytes()).hexdigest(),
                        "runtime_build": build}
            good = dict(stdout=OUTPUT, stderr="", exit_code=0, termination=None,
                        stdout_captured_bytes=88, stdout_total_bytes=88,
                        stderr_captured_bytes=0, stderr_total_bytes=0,
                        stdout_truncated=False, stderr_truncated=False)
            for change in ({}, {"termination": "fuel_exhausted"}, {"exit_code": False},
                           {"exit_code": 0.0}, {"stderr_total_bytes": 1},
                           {"stdout_total_bytes": 88.0}, {"stderr_captured_bytes": False},
                           {"stderr_truncated": True}, {"stdout_truncated": True},
                           {"stdout": OUTPUT.rstrip()}):
                with self.subTest(change=change):
                    live.write_text(json.dumps(dict(state="succeeded", stop_observed=True,
                                                    execution_manifest=manifest, result=good | change)))
                    proc = subprocess.run([sys.executable, "-B", HERE / "compare-l1.py", root, local, live],
                                          capture_output=True, text=True)
                    self.assertEqual(proc.returncode, int(bool(change)), proc.stderr)
                    self.assertEqual(json.loads(proc.stdout)["checks"]["confirmed_success"], not change)


if __name__ == "__main__":
    unittest.main()
