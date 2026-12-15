import base64
import hashlib
import json
import math
from pathlib import Path
import struct
import unittest
from xml.dom import minidom
import zlib

from wasi_vtu_binary import read_vtu_binary
from wasi_vtu_binary_write import write_vtu_binary

HERE=Path(__file__).resolve().parent


def fixture():
    return json.loads((HERE/"binary-write-input.json").read_text())


def stress():
    points=[[i%32,i//32,-0.0 if i==5 else (i%4)*.25] for i in range(1024)]
    cells=[]
    for y in range(31):
        for x in range(31):
            a=y*32+x
            cells.extend(([a,a+1,a+32],[a+1,a+33,a+32]))
    return {"points":points,"triangles":cells,
            "point_data":{"temperature":[-0.0 if i==0 else (i-700)/8 for i in range(1024)]},
            "cell_data":{"pressure":[(6-i)/4 for i in range(1922)]}}


def direct_arrays(raw):
    # Separate host wire oracle, without either LX decoder or encoder helpers.
    dom=minidom.parseString(raw)
    node=dom.documentElement
    assert node.getAttribute("byte_order")=="LittleEndian"
    assert node.getAttribute("compressor")=="vtkZLibDataCompressor"
    assert node.getAttribute("header_type") in ("","UInt32")
    decoded={}
    for da in node.getElementsByTagName("DataArray"):
        text="".join(n.data for n in da.childNodes if n.nodeType==n.TEXT_NODE)
        count=struct.unpack_from("<I",base64.b64decode(text[:8]))[0]
        head_len=4*((4*(3+count)+2)//3)
        _,size,tail,*lens=struct.unpack("<"+"I"*(3+count),base64.b64decode(text[:head_len],validate=True))
        assert size==32768 and 0<tail<=size and len(lens)==count
        compressed=base64.b64decode(text[head_len:],validate=True)
        assert len(compressed)==sum(lens)
        pos=0
        parts=[]
        for n in lens:
            d=zlib.decompressobj()
            part=d.decompress(compressed[pos:pos+n],32769)
            assert d.eof and not d.unused_data and not d.unconsumed_tail
            pos+=n
            parts.append(part)
        assert [len(p) for p in parts]==[32768]*(count-1)+[tail]
        fmt={"Float64":"d","Int64":"q"}[da.getAttribute("type")]
        data=b"".join(parts)
        decoded[(da.parentNode.tagName,da.getAttribute("Name"))]=(
            list(struct.unpack("<"+fmt*(len(data)//8),data)),[len(p) for p in parts])
    return decoded


class BinaryWriterTest(unittest.TestCase):
    def test_independent_wire_and_application_roundtrip(self):
        mesh=fixture()
        raw=write_vtu_binary(mesh)
        self.assertEqual(raw,write_vtu_binary(mesh))
        self.assertEqual(mesh,read_vtu_binary(raw))
        fields=direct_arrays(raw)
        expected={
            ("Points","Points"):[c for p in mesh["points"] for c in p],
            ("Cells","connectivity"):[0,1,2,0,2,3],
            ("Cells","offsets"):[3,6],
            ("Cells","types"):[5,5],
            ("PointData","temperature"):[1,2,3,4],
            ("CellData","pressure"):[8,-0.0],
        }
        self.assertEqual({k:v[0] for k,v in fields.items()},expected)
        self.assertIs(type(fields[("Cells","types")][0][0]),int)
        self.assertEqual(math.copysign(1,fields[("Points","Points")][0][5]),-1)
        self.assertEqual(math.copysign(1,fields[("CellData","pressure")][0][1]),-1)

    def test_frozen_guest_bytes(self):
        raw=(HERE/"binary-write-output.vtu").read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),
                         "c54ade957bc06e7e65cfa866362e1344698d5014b99ffc1d036a24d310ff1f57")
        mesh=fixture()
        self.assertEqual(read_vtu_binary(raw),mesh)
        independent=direct_arrays(raw)
        self.assertEqual({k:v[0] for k,v in independent.items()},{
            ("Points","Points"):[p for row in mesh["points"] for p in row],
            ("Cells","connectivity"):[0,1,2,0,2,3],
            ("Cells","offsets"):[3,6],
            ("Cells","types"):[5,5],
            ("PointData","temperature"):[1,2,3,4],
            ("CellData","pressure"):[8,-0.0],
        })
        self.assertEqual(math.copysign(1,independent[("Points","Points")][0][5]),-1)
        self.assertEqual(math.copysign(1,independent[("CellData","pressure")][0][1]),-1)

    def test_two_full_grid_arrays_and_multiblock_order(self):
        mesh=stress()
        raw=write_vtu_binary(mesh)
        self.assertEqual(read_vtu_binary(raw),mesh)
        arrays=direct_arrays(raw)
        conn, sizes=arrays[("Cells","connectivity")]
        self.assertEqual(sizes,[32768,13360])
        self.assertEqual(conn,[i for p in mesh["triangles"] for i in p])
        self.assertEqual(arrays[("CellData","pressure")][0],mesh["cell_data"]["pressure"])

    def test_invalid_mesh_rejected(self):
        for patch in ({"points":[[math.nan,0,0]]},
                      {"triangles":[[0,0,2]]},
                      {"triangles":[[0,1,4]]},
                      {"point_data":{"temperature":[1,2,3]}},
                      {"cell_data":{"invalid name":[8,9]}},
                      {"cell_data":{"vectors":[[0,0],[0,0]]}},
                      {"cell_data":{"String":["8","9"]}},
                      {"points":[[0,0]]*4}):
            with self.subTest(patch=patch),self.assertRaises(ValueError):
                write_vtu_binary({**fixture(),**patch})


if __name__=="__main__":
    unittest.main()
