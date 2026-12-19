"""Independent readback check for the bounded mesh-vtu project, not a general VTU parser."""
import base64
import binascii
from hashlib import sha256
import json
import math
from pathlib import Path
import struct
import sys
from xml.etree import ElementTree as ET
import zlib

SCHEMA = "lx.meshio.vtu/v1"
OUTPUT_BYTES = 65536
MAX_POINTS = 64
MAX_TRIANGLES = 96
FORMATS = {"Float64": "d", "Int32": "i", "Int64": "q"}


def check(ok, why):
    if not ok:
        raise ValueError(why)


def exact_keys(pairs):
    out = {}
    for key, value in pairs:
        check(key not in out, "duplicate input key")
        out[key] = value
    return out


def expected_arrays(mesh):
    check(type(mesh) is dict and set(mesh) == {"schema", "points", "triangles", "temperature"}
          and mesh["schema"] == SCHEMA, "input schema")
    points, triangles, values = mesh["points"], mesh["triangles"], mesh["temperature"]
    check(type(points) is list and 3 <= len(points) <= MAX_POINTS, "input points")
    check(type(triangles) is list and 1 <= len(triangles) <= MAX_TRIANGLES, "input triangles")
    n, m = len(points), len(triangles)
    check(type(values) is list and len(values) == n, "input temperature")
    check(all(type(row) is list and len(row) == 3 for row in points), "input coordinates")
    coords = tuple(v for row in points for v in row)
    check(all(type(v) in (int, float) and abs(v) <= 1e6 and math.isfinite(v)
              for v in coords + tuple(values)), "input finite numbers")
    check(all(type(row) is list and len(row) == 3 and
              all(type(i) is int and 0 <= i < n for i in row) for row in triangles), "input connectivity")
    float64 = ("Float64",)
    integers = ("Int32", "Int64")
    return n, m, {
        ("Points", "Points"): (float64, 3, coords),
        ("Cells", "connectivity"): (integers, 1, tuple(i for row in triangles for i in row)),
        ("Cells", "offsets"): (integers, 1, tuple(range(3, 3*m + 1, 3))),
        ("Cells", "types"): (integers, 1, (5,)*m),
        ("PointData", "temperature"): (float64, 1, tuple(values)),
    }


def unpack_array(text, n, form):
    body = text.strip().encode("ascii")
    pack = "<" + str(n) + FORMATS[form]
    size = struct.calcsize(pack)
    try:
        head = base64.b64decode(body[:24], validate=True)
        encoded = base64.b64decode(body[24:], validate=True)
        frame = struct.unpack("<4I", head)
        check(frame == (1, 32768, size, len(encoded)) and size <= 32768, "VTU compression frame")
        decoder = zlib.decompressobj()
        payload = decoder.decompress(encoded, size+1)
    except (binascii.Error, struct.error, zlib.error) as e:
        raise ValueError("VTU compression frame") from e
    check(len(payload) == size and decoder.eof and not decoder.unused_data and
          not decoder.unconsumed_tail, "VTU compression frame")
    return struct.unpack(pack, payload)


def verify(data, mesh):
    n, m, expected = expected_arrays(mesh)
    check(type(data) is bytes and 0 < len(data) <= OUTPUT_BYTES, "VTU byte count")
    xml = data.decode("utf-8")
    upper = xml.upper()
    check("<!DOCTYPE" not in upper and "<!ENTITY" not in upper, "VTU schema declarations")
    try:
        root = ET.fromstring(xml)
    except ET.ParseError as e:
        raise ValueError("VTU schema XML") from e
    header = {"type": "UnstructuredGrid", "version": "0.1", "byte_order": "LittleEndian",
              "compressor": "vtkZLibDataCompressor"}
    check(root.tag == "VTKFile" and all(root.get(k) == v for k, v in header.items()) and
          root.get("header_type", "UInt32") == "UInt32" and
          [child.tag for child in root] == ["UnstructuredGrid"], "VTU schema")
    grid = root[0]
    check([child.tag for child in grid] == ["Piece"], "VTU schema piece")
    piece = grid[0]
    check(piece.attrib == {"NumberOfPoints": str(n), "NumberOfCells": str(m)}, "VTU dimensions")
    check(sorted(child.tag for child in piece) == ["Cells", "PointData", "Points"], "VTU schema arrays")
    seen = {}
    for section in piece:
        for array in section:
            key = section.tag, array.get("Name")
            check(array.tag == "DataArray" and key in expected and key not in seen and not list(array),
                  "VTU schema array")
            forms, components, values = expected[key]
            form = array.get("type")
            check(form in forms and array.get("format") == "binary" and
                  array.get("NumberOfComponents", "1") == str(components), "VTU schema " + key[1])
            actual = unpack_array(array.text or "", len(values), form)
            check(actual == values, "VTU values differ: " + key[1])
            seen[key] = actual
    check(seen.keys() == expected.keys(), "VTU schema missing array")
    return {"arrays": len(seen), "scalars": sum(map(len, seen.values())),
            "points": n, "triangles": m, "field_sum": sum(seen[("PointData", "temperature")]),
            "bytes": len(data), "sha256": sha256(data).hexdigest()}


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: verify_vtu_result.py MESH.json < mesh.vtu")
    with Path(sys.argv[1]).open("rb") as stream:
        original = stream.read(OUTPUT_BYTES+1)
    check(0 < len(original) <= OUTPUT_BYTES, "input byte count")
    mesh = json.loads(original, object_pairs_hook=exact_keys)
    print(json.dumps(verify(sys.stdin.buffer.read(OUTPUT_BYTES+1), mesh), sort_keys=True))


if __name__ == "__main__":
    main()
