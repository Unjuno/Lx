import base64
import math
from pathlib import Path
import re
import struct
import unittest
import zlib

from wasi_vtu_mesh import OLD_SAMPLE, read_vtu, write_vtu
from wasi_vtu_binary import read_vtu_binary

HERE = Path(__file__).resolve().parent


def legacy():
    return (HERE / "regenerated-legacy.vtu").read_bytes()


def changed_block(blob, field, mutate):
    rex = rb'(<DataArray[^>]* Name="' + field.encode() + rb'"[^>]*>)([^<]+)(</DataArray>)'
    match = re.search(rex, blob)
    assert match and match.group(2)
    t = match.group(2)
    head = list(struct.unpack("<4I", base64.b64decode(t[:24], validate=True)))
    stream = base64.b64decode(t[24:], validate=True)
    h, s = mutate(head, stream)
    payload = base64.b64encode(struct.pack("<4I", *h)) + base64.b64encode(s)
    return blob[:match.start(2)] + payload + blob[match.end(2):]


class LegacyBinaryVtu(unittest.TestCase):
    def test_default_old_shape(self):
        self.assertEqual(read_vtu_binary(legacy()), OLD_SAMPLE)
        self.assertEqual(read_vtu(write_vtu(OLD_SAMPLE)), OLD_SAMPLE)

    def test_two_block_data_exact(self):
        mesh = read_vtu_binary((HERE / "synthetic-two-block.vtu").read_bytes())
        points = [[float(i % 32), float(i // 32), -0.0 if i == 5 else (i % 4)*.25]
                  for i in range(1024)]
        conn = []
        for y in range(31):
            for x in range(31):
                a = y*32+x
                conn.extend(([a,a+1,a+32],[a+1,a+33,a+32]))
        self.assertEqual(mesh["points"], points)
        self.assertEqual(mesh["triangles"], conn)
        self.assertEqual(mesh["point_data"], {"temperature":[-0.0 if i==0 else (i-700)/8 for i in range(1024)]})
        self.assertEqual(mesh["cell_data"], {"pressure":[(6-i)/4 for i in range(1922)]})
        self.assertEqual(math.copysign(1,mesh["points"][5][2]), -1)
        self.assertEqual(math.copysign(1,mesh["point_data"]["temperature"][0]), -1)

    def test_bad_headers_and_streams(self):
        b=legacy()
        def change(j, v):
            return lambda h,s: ([v if i==j else p for i,p in enumerate(h)],s)
        def payload(value):
            encoded = zlib.compress(struct.pack("<3d", 1.0, value, 3.0))
            return lambda h,s: (h[:3]+[len(encoded)], encoded)
        def append_data(suffix):
            return lambda h,s: (h[:3]+[len(s+suffix)], s+suffix)
        def large(h,s):
            encoded=zlib.compress(b"\0"*65536)
            return h[:3]+[len(encoded)],encoded
        bad=[
            b.replace(b'LittleEndian',b'BigEndian'),
            b.replace(b'vtkZLibDataCompressor',b'vtkLZMADataCompressor'),
            b.replace(b' byte_order=',b' header_type="UInt64" byte_order='),
            b.replace(b'format="binary"',b'format="ascii"',1),
            b.replace(b'NumberOfCells="1"',b'NumberOfCells="2"'),
            changed_block(b,"temperature",change(0,4294967295)),
            changed_block(b,"temperature",change(1,0)),
            changed_block(b,"temperature",change(2,25)),
            changed_block(b,"temperature",change(3,0)),
            changed_block(b,"temperature",append_data(b"more")),
            changed_block(b,"temperature",append_data(zlib.compress(b"second"))),
            changed_block(b,"temperature",lambda h,s: (h,s[:-1])),
            changed_block(b,"temperature",lambda h,s: (h[:3]+[len(s)-1],s[:-1])),
            changed_block(b,"temperature",payload(float("nan"))),
            changed_block(b,"temperature",large),
            b.replace(b'format="binary">',b'format="binary">%',1),
        ]
        for i,item in enumerate(bad):
            with self.subTest(i=i), self.assertRaises(ValueError):
                read_vtu_binary(item)


if __name__ == "__main__":
    unittest.main()
