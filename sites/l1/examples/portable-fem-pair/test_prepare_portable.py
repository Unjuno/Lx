"""Offline portable FEM packaging tests, not a solver or Site request."""
import hashlib
import io
import json
import os
from base64 import b64decode
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from zipfile import ZipFile
import unittest

HERE = Path(__file__).resolve().parent
spec = spec_from_file_location("prepare_portable", HERE / "prepare_portable.py")
assert spec is not None and spec.loader is not None
app = module_from_spec(spec)
spec.loader.exec_module(app)

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def compact(value):
    return json.dumps(value, ensure_ascii=True, separators=(",", ":")).encode("ascii")

class InputLimits(unittest.TestCase):
    def test_rejects_non_p0_ids_and_input_before_packing(self):
        with self.assertRaisesRegex(ValueError, "request ID"):
            app.prepare(b"", b"{}", "bad.id")
        for raw in (b"", b" " * 4097, bytearray(b"{}")):
            with self.subTest(type=type(raw), size=len(raw)), self.assertRaisesRegex(ValueError, "byte limit"):
                app.prepare(b"", raw, "test-limits")

class RealSources(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        profile = os.environ.get("LX_MESHIO_VTU_PROFILE")
        if not profile:
            raise unittest.SkipTest("provide the pinned public VTU-only ZIP in LX_MESHIO_VTU_PROFILE")
        src = Path(os.environ.get("LX_PORTABLE_SOURCE_DIR", str(HERE)))
        cls.profile = Path(profile).read_bytes()
        cls.portable = (src / "lx_portable_fem.py").read_bytes()
        heat = os.environ.get("LX_POISSON_HEAT_SOURCE")
        cls.heat = (Path(heat) if heat else src.parent / "poisson-heat-field" / "lx_poisson_heat.py").read_bytes()
        cls.old = b'{"mode":"legacy-sine","schema":"lx.portable-fem/v1"}'
        h = [[0] * 8 for _ in range(8)]
        h[2][1] = 12
        cls.var = compact({"schema": "lx.portable-fem/v1", "mode": "heat",
                           "heat": h, "boundary": [7, 2, -3]})

    def pack(self, raw, req="offline-portable-test"):
        return app.prepare(self.profile, raw, req, portable_source=self.portable, heat_source=self.heat)

    def test_two_inputs_share_project_and_keep_distinct_raw_bytes(self):
        old = self.pack(self.old)
        self.assertEqual(old, self.pack(self.old))
        changed = self.pack(self.var, "offline-portable-changed")
        self.assertEqual(old["project.zip"], changed["project.zip"])
        self.assertNotEqual(sha(old["input-fem.json"]), sha(changed["input-fem.json"]))
        for prepared, original in ((old, self.old), (changed, self.var)):
            self.assertEqual(prepared["input-fem.json"], original)
            put = json.loads(prepared["01-project-put.json"])
            data = json.loads(prepared["02-fem-put.json"])
            run = json.loads(prepared["03-project-run.json"])
            meta = json.loads(prepared["manifest.json"])
            expected = {
                "fuel": 650_000_000, "retain_result": True, "directory_dependency_id": app.DIRECTORY_SHA256,
                "datasets": [{"name": "fem", "dataset_id": sha(original), "sha256": sha(original),
                              "offset": 0, "length": len(original)}],
                "outputs": [{"name": "fem-metrics", "max_bytes": 8192},
                            {"name": "fem-field", "max_bytes": 16384}],
            }
            self.assertEqual(run["inputs"], expected)
            self.assertEqual(run["entry_module"], "lx_portable_fem")
            self.assertEqual(run["project_id"], sha(prepared["project.zip"]))
            self.assertEqual(put["expected_sha256"], sha(prepared["project.zip"]))
            self.assertEqual(data["expected_sha256"], sha(original))
            self.assertEqual(b64decode(put["base64"], validate=True), prepared["project.zip"])
            self.assertEqual(b64decode(data["base64"], validate=True), original)
            self.assertTrue(meta["requires_verified_completed_transfer"])
            self.assertEqual(meta["entry_sha256"], sha(self.portable))
            self.assertEqual(max(meta["mcp_wire_bytes"].values()), app._tool_wire("runner_dataset_put", put))
            self.assertLess(max(meta["mcp_wire_bytes"].values()), 104 * 1024)
            with ZipFile(io.BytesIO(prepared["project.zip"])) as z, ZipFile(io.BytesIO(self.profile)) as src:
                self.assertIsNone(z.testzip())
                self.assertEqual(set(z.namelist()), set(src.namelist()) | {"lx_portable_fem.py", "lx_poisson_heat.py"})
                self.assertTrue(all(z.read(n) == src.read(n) for n in src.namelist()))
                self.assertEqual(z.read("lx_portable_fem.py"), self.portable)
                self.assertEqual(z.read("lx_poisson_heat.py"), self.heat)

    def test_pins_and_guest_validation_fail_closed(self):
        bad = bytearray(self.profile)
        bad[50] ^= 1
        with self.assertRaisesRegex(ValueError, "pinned meshio"):
            app.prepare(bytes(bad), self.old, "bad-profile", portable_source=self.portable, heat_source=self.heat)
        with self.assertRaisesRegex(ValueError, "Poisson heat source"):
            app.prepare(self.profile, self.old, "bad-heat", portable_source=self.portable, heat_source=self.heat+b"#")
        with self.assertRaises(ValueError):
            self.pack(b'{"schema":"not-a-valid-fem-schema"}')

if __name__ == "__main__":
    unittest.main()
