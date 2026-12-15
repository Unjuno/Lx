"""Acceptance for a bounded, real GeoTIFF fixture, not the Rasterio API."""
import importlib.util
import json
from pathlib import Path
import struct
import subprocess
import sys
import unittest

ENTRY=Path(__file__).with_name("wasi_legacy_geotiff.py")
EXPECTED={"shape":[4,4],"pixels":list(range(16)),"epsg":4326,
          "first_pixel_center":[10.25,19.75]}

class LegacyGeoTIFF(unittest.TestCase):
    def setUp(self):
        self.assertTrue(ENTRY.is_file(),"legacy GeoTIFF not yet implemented")
        spec=importlib.util.spec_from_file_location("legacy_geotiff",ENTRY)
        self.fixture=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.fixture)

    def test_legacy_file_round_trip(self):
        b=self.fixture.encode_geotiff(list(range(16)))
        self.assertEqual(b[:8],b"II\x2a\x00\x08\x00\x00\x00")
        self.assertLess(len(b),1024)
        self.assertEqual(self.fixture.decode_geotiff(b),EXPECTED)

    def test_signed_int16_storage_keeps_negative_samples(self):
        vals=[-32768,-1]+[0]*13+[32767]
        self.assertEqual(self.fixture.decode_geotiff(self.fixture.encode_geotiff(vals))["pixels"],vals)
        for invalid in ([0]*15,[0]*15+[True],[0]*15+[32768],[0]*15+[1.5]):
            with self.subTest(data=invalid),self.assertRaises(ValueError):
                self.fixture.encode_geotiff(invalid)

    def test_reject_unknown_compression_damaged_offsets_and_trailing_bytes(self):
        b=self.fixture.encode_geotiff(list(range(16)))
        for bad in (b[:-1],b+b"\0",b"MM"+b[2:]):
            with self.subTest(bytes=len(bad)),self.assertRaises(ValueError):
                self.fixture.decode_geotiff(bad)
        for tag,changed in ((259,8),(273,len(b)+10),(33550,0)):
            mutable=bytearray(b)
            for i in range(struct.unpack_from("<H",mutable,8)[0]):
                at=10+12*i
                if struct.unpack_from("<H",mutable,at)[0]==tag:
                    struct.pack_into("<I",mutable,at+8,changed)
                    break
            with self.subTest(tag=tag),self.assertRaises(ValueError):
                self.fixture.decode_geotiff(bytes(mutable))

    def test_actual_cli_artifact_and_no_rasterio(self):
        result=subprocess.run([sys.executable,"-I","-S","-B",str(ENTRY)],check=True,
                              capture_output=True,timeout=8)
        self.assertEqual(result.stderr,b"")
        self.assertLessEqual(len(result.stdout),4000)
        q=json.loads(result.stdout)
        self.assertIs(q["rasterio_ran"],False)
        self.assertEqual(q["recovered"],EXPECTED)
        self.assertEqual(self.fixture.decode_geotiff(bytes.fromhex(q["artifact_hex"])),EXPECTED)

if __name__=="__main__":
    unittest.main()
