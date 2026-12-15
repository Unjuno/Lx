"""Host-only tests, separate from the pinned metered archived LX run."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

from verify_netcdf import LEGACY, SIGNED, inspect

ENTRY = Path(__file__).with_name("wasi_legacy_netcdf.py")

class NetCDFWriterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not ENTRY.is_file():
            raise AssertionError("NetCDF4 guest writer is not implemented")
        spec = importlib.util.spec_from_file_location("lx_netcdf_writer", ENTRY)
        cls.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.module)

    def read(self, file, expected):
        with tempfile.TemporaryDirectory() as scratch:
            path = Path(scratch, "result.nc")
            path.write_bytes(file)
            return inspect(path, expected)

    def test_legacy_reference_reader(self):
        raw = self.module.write_netcdf4(LEGACY)
        result = self.read(raw, LEGACY)
        self.assertEqual((result["shape"], result["sum"], result["deflate"], result["filter_mask"]),
                         ([3, 4], 66, True, 0))

    def test_signed_limits_follow_input_not_template(self):
        self.assertNotEqual(self.module.write_netcdf4(LEGACY), self.module.write_netcdf4(SIGNED))
        self.assertEqual(self.read(self.module.write_netcdf4(SIGNED), SIGNED)["values"], list(SIGNED))

    def test_fixed_schema_rejects_invalid_inputs(self):
        for values in ([0]*11, [0]*13, [False]*12, [1.5]*12, [2**31]*12, [-2**31-1]*12):
            with self.subTest(values=values):
                with self.assertRaises(ValueError):
                    self.module.write_netcdf4(values)

    def test_corruption_is_rejected(self):
        raw = bytearray(self.module.write_netcdf4(LEGACY))
        raw[8761] ^= 128
        with self.assertRaises(ValueError):
            self.read(raw, LEGACY)
