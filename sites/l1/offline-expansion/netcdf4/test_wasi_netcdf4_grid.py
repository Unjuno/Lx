import json
from pathlib import Path
import unittest

from wasi_netcdf4_grid import read_verified_netcdf4

HERE = Path(__file__).resolve().parent
NATIVE = json.loads((HERE / "native-oracle.json").read_text())["cases"]


class LegacyCompressedNetcdf4(unittest.TestCase):
    def test_native_compressed_and_signed_full_matrices(self):
        for known, compressed in zip(NATIVE[:2], [23,29], strict=True):
            with self.subTest(name=known["fixture"]):
                out=read_verified_netcdf4((HERE / known["fixture"]).read_bytes())
                self.assertEqual({k:out[k] for k in ("dims","shape","data","sum","zlib","shuffle","level")},
                                 {k:known[k] for k in ("dims","shape","data","sum","zlib","shuffle","level")})
                self.assertEqual(out["chunk"],{"compressed_bytes":compressed,"filter_mask":0,
                                               "expanded_bytes":48})
                self.assertTrue(all(type(x) is int for row in out["data"] for x in row))

    def test_no_filter_is_not_success(self):
        raw=(HERE/"uncompressed-control.nc").read_bytes()
        with self.assertRaisesRegex(ValueError,"^required shuffle and DEFLATE filters absent$"):
            read_verified_netcdf4(raw)

    def test_unpinned_and_damaged_inputs_rejected(self):
        raw=(HERE/"legacy-shape.nc").read_bytes()
        for bad in (raw+b"x",raw[:-1],raw[:-1]+bytes([raw[-1]^1]),b"CDF\x02",b""):
            with self.subTest(n=len(bad)),self.assertRaisesRegex(ValueError,"^untrusted NetCDF4 fixture$"):
                read_verified_netcdf4(bad)


if __name__ == "__main__":
    unittest.main()
