"""Independent VTU semantic verifier for both small, single-block cases."""
from base64 import b64decode
import json
import struct
import sys
import xml.etree.ElementTree as ET
import zlib


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def unpack(element, kinds, values, components):
    check(element.get("format") == "binary", "nonbinary VTU")
    check(int(element.get("NumberOfComponents", "1")) == components, "component count")
    kind = element.get("type")
    check(kind in kinds, "array dtype")
    fmt = "<" + str(len(values)) + {"Float64": "d", "Int32": "i", "Int64": "q"}[kind]
    encoded = element.text.strip()
    # Inline VTK XML zlib: separate base64 strings for header and compressed data.
    blocks, size, last, length = struct.unpack("<4I", b64decode(encoded[:24], validate=True))
    check((blocks, size, last) == (1, 32768, struct.calcsize(fmt)), "zlib header")
    payload = b64decode(encoded[24:], validate=True)
    check(len(payload) == length, "zlib block length")
    decoder = zlib.decompressobj()
    raw = decoder.decompress(payload, last + 1)
    check(decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail, "bad zlib block")
    check(struct.unpack(fmt, raw) == tuple(values), "VTU values: " + element.get("Name"))
    return len(values)


def equals(got, want):
    if type(want) is list:
        return type(got) is list and len(got) == len(want) and all(
            equals(g, w) for g, w in zip(got, want))
    if want is None:
        return got is None
    return type(got) in (int, float) and got == want


def verify(outputs):
    check(type(outputs) is list and len(outputs) == 2, "two cases")
    vertices = [[0, 0, 0], [1, 0, 0], [0, 1, 0], [1, 1, 0]]
    triangles = [[0, 1, 2], [1, 3, 2]]
    scalars = arrays = 0
    for n, case in enumerate(outputs, start=1):
        points = vertices[:n+2]
        cells = triangles[:n]
        t = [1, 2, 3] if n == 1 else [1, -2, 3.5, 4]
        p = None if n == 1 else [8, 13]
        expected = {"points": points, "triangle": cells, "temperature": t,
                    "pressure": p, "field_sum": sum(t)}
        check(type(case) is dict and set(case) == set(expected) | {"xml"}, "schema")
        for key, value in expected.items():
            check(equals(case[key], value), "meshio readback: " + key)
        root = ET.fromstring(case["xml"])
        check(root.tag == "VTKFile" and root.get("type") == "UnstructuredGrid", "VTK type")
        check(root.get("byte_order") == "LittleEndian" and root.get("header_type", "UInt32") == "UInt32", "endianness")
        check(root.get("compressor") == "vtkZLibDataCompressor", "compressor")
        piece, = root.findall("UnstructuredGrid/Piece")
        check((int(piece.get("NumberOfPoints")), int(piece.get("NumberOfCells"))) == (n+2, n), "dimensions")
        spec = {
            ("Points", "Points"): (["Float64"], sum(points, []), 3),
            ("Cells", "connectivity"): (["Int64"], sum(cells, []), 1),
            ("Cells", "offsets"): (["Int64"], [3, 6][:n], 1),
            ("Cells", "types"): (["Int32", "Int64"], [5]*n, 1),
            ("PointData", "temperature"): (["Float64"], t, 1),
        }
        if p is not None:
            spec["CellData", "pressure"] = (["Float64"], p, 1)
        for group in piece:
            for e in group:
                check(e.tag == "DataArray", "unexpected child")
                scalars += unpack(e, *spec.pop((group.tag, e.get("Name"))))
                arrays += 1
        check(not spec, "missing arrays")
    return {"cases": 2, "binary_arrays": arrays, "decoded_scalars": scalars,
            "temperature_sums": [c["field_sum"] for c in outputs]}


if __name__ == "__main__":
    print(json.dumps(verify(json.load(sys.stdin)), sort_keys=True))
