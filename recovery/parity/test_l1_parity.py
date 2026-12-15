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
            smoke = dict(result=OUTPUT, serial_objects=["zip-head", "zip-tail", "fonts"], fuel=42)
            source = (HERE / "l1_numeric.py").read_bytes()
            manifest = dict(schema="l1.execution/v1", runtime="site-wasi-python", runtime_build=build,
                            source_sha256=hashlib.sha256(source).hexdigest(), source_bytes=len(source))
            good = dict(stdout=OUTPUT, stderr="", exit_code=0, termination=None,
                        stdout_captured_bytes=88, stdout_total_bytes=88,
                        stderr_captured_bytes=0, stderr_total_bytes=0,
                        stdout_truncated=False, stderr_truncated=False)
            receipt = dict(state="succeeded", stop_observed=True, execution_manifest=manifest, result=good)
            digest = hashlib.sha256(OUTPUT.encode()).hexdigest()

            def compare(a, b, ok=False):
                local.write_text(json.dumps(a))
                live.write_text(b if isinstance(b, str) else json.dumps(b))
                proc = subprocess.run([sys.executable, "-B", HERE / "compare-l1.py", root, local, live],
                                      capture_output=True, text=True)
                self.assertEqual(proc.returncode, int(not ok), proc.stderr)
                self.assertEqual(proc.stderr, "")
                report = json.loads(proc.stdout)
                self.assertEqual(report["outputs_sha256"], digest if ok else None)
                self.assertEqual(report["expected_stdout_sha256"], digest)
                self.assertEqual(all(report["checks"].values()), ok)
                return report

            for change in ({}, {"termination": "fuel_exhausted"}, {"exit_code": False},
                           {"exit_code": 0.0}, {"stderr_total_bytes": 1},
                           {"stdout_total_bytes": 88.0}, {"stderr_captured_bytes": False},
                           {"stderr_truncated": True}, {"stdout_truncated": True},
                           {"stdout": OUTPUT.rstrip()}):
                with self.subTest(change=change):
                    report = compare(smoke, receipt | {"result": good | change}, ok=not change)
                    self.assertEqual(report["checks"]["confirmed_success"], not change)

            for bad in (None, [], {"result": OUTPUT}, smoke | {"fuel": False}, smoke | {"fuel": 0},
                        smoke | {"result": "\ud800"}, smoke | {"state": "failed"},
                        smoke | {"serial_objects": ["zip-tail", "zip-head", "fonts"]}):
                with self.subTest(local=bad):
                    self.assertFalse(compare(bad, receipt)["checks"]["local_smoke"])
            for bad in (None, [], "{", receipt | {"result": None}, receipt | {"result": []},
                        receipt | {"execution_manifest": None}, receipt | {"execution_manifest": []},
                        receipt | {"state": "running"}, receipt | {"stop_observed": 1}):
                with self.subTest(live=bad):
                    self.assertFalse(all(compare(smoke, bad)["checks"].values()))
            for bad in ({"schema": "other"}, {"runtime": "other"}, {"source_bytes": float(len(source))},
                        {"runtime_build": "b" * 64}, {"source_sha256": "c" * 64}):
                with self.subTest(manifest=bad):
                    r = compare(smoke, receipt | {"execution_manifest": manifest | bad})
                    self.assertFalse(all(r["checks"].values()))
            changed = OUTPUT.replace("32", "31")
            observed = hashlib.sha256(changed.encode()).hexdigest()
            for side in ("local", "live"):
                with self.subTest(wrong_output=side):
                    if side == "local":
                        r = compare(smoke | {"result": changed}, receipt)
                    else:
                        r = compare(smoke, receipt | {"result": good | {"stdout": changed}})
                    self.assertFalse(r["checks"]["exact_output"])
                    self.assertEqual(r[side + "_stdout_sha256"], observed)


if __name__ == "__main__":
    unittest.main()
