"""The oracle is independent of both encoder/decoder APIs."""
import hashlib
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fixture_oracle import check_plain_tiff, PIXELS

def make_fixture(compression=1):
    tags = {256: (4, 5), 257: (4, 4), 258: (3, 16), 259: (3, compression),
            262: (3, 1), 273: (4, 0), 277: (3, 1), 278: (4, 4), 279: (4, 40)}
    offset=8+2+12*len(tags)+4
    tags[273]=(4,offset)
    header=b"II*\x00"+struct.pack("<I", 8) + struct.pack("<H",len(tags))
    directory=b"".join(struct.pack("<HHII",k,v[0],1,v[1]) for k,v in sorted(tags.items()))
    body=struct.pack("<20H",*PIXELS)
    return header+directory+(b"\x00"*4)+body

class Contract(unittest.TestCase):
    def test_good_control_checks_exact_original_little_endian_pixels(self):
        data=make_fixture()
        self.assertEqual(check_plain_tiff(data)["pixel_sha256"],
            "b90944383572e1353b59e3cc6b747cb0c8802e13f7f359756d581fcbc5f1a9c9")

    def test_rejects_non_plain_format_wrong_length_andChangedPixels(self):
        data=make_fixture()
        for altered in (make_fixture(5),data[:-1],data[:-1]+bytes([data[-1]^1])):
            with self.assertRaises(ValueError):
                check_plain_tiff(altered)

if __name__ == "__main__":
    unittest.main()
