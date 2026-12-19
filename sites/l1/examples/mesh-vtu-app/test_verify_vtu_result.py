"""Stdlib-only verifier tests. Synthetic output cases do not claim a WASI run."""
import argparse
import base64
import json
from pathlib import Path
from runpy import run_path
import struct
from xml.etree import ElementTree as ET
import zlib

OLD = {"schema": "lx.meshio.vtu/v1", "points": [[0, 0, 0], [1, 0, 0], [0, 1, 0]],
       "triangles": [[0, 1, 2]], "temperature": [1, 2, 3]}
CHANGED = {"schema": "lx.meshio.vtu/v1", "points": [[0, 0, 0], [2, 0, 0], [0, 3, 0], [2, 3, 1.5]],
           "triangles": [[0, 1, 2], [1, 3, 2]], "temperature": [-4, 0.5, 7, 10]}
NAMES = (
    ("Points", "Points", "Float64", "d", (0, 0, 0, 2, 0, 0, 0, 3, 0, 2, 3, 1.5), 3),
    ("Cells", "connectivity", "Int64", "q", (0, 1, 2, 1, 3, 2), 1),
    ("Cells", "offsets", "Int64", "q", (3, 6), 1),
    ("Cells", "types", "Int32", "i", (5, 5), 1),
    ("PointData", "temperature", "Float64", "d", (-4, 0.5, 7, 10), 1),
)


def make_vtu(override=None):
    root = ET.Element("VTKFile", type="UnstructuredGrid", version="0.1",
                      byte_order="LittleEndian", compressor="vtkZLibDataCompressor")
    grid = ET.SubElement(root, "UnstructuredGrid")
    piece = ET.SubElement(grid, "Piece", NumberOfPoints="4", NumberOfCells="2")
    sections = {tag: ET.SubElement(piece, tag) for tag in ("Points", "Cells", "PointData")}
    for tag, name, typ, form, values, nc in NAMES:
        if override is not None and name == override[0]:
            values = override[1]
        array = ET.SubElement(sections[tag], "DataArray", Name=name, type=typ, format="binary")
        if nc != 1:
            array.set("NumberOfComponents", str(nc))
        plain = struct.pack("<" + form * len(values), *values)
        payload = zlib.compress(plain)
        header = struct.pack("<4I", 1, 32768, len(plain), len(payload))
        array.text = (base64.b64encode(header) + base64.b64encode(payload)).decode("ascii")
    return ET.tostring(root, encoding="utf-8")


def rejects(verify, mesh, data, message):
    try:
        verify(data, mesh)
    except ValueError as e:
        if message in str(e):
            return
        raise AssertionError((message, str(e))) from e
    raise AssertionError("bad fixture passed: " + message)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("historical_receipt", type=Path)
    p.add_argument("--verifier", type=Path, default=Path(__file__).with_name("verify_vtu_result.py"))
    args = p.parse_args()
    verify = run_path(str(args.verifier.resolve()))["verify"]
    receipt = json.loads(args.historical_receipt.read_text())
    archived_vtu = base64.b64decode(receipt["saved_fixture_base64"], validate=True)
    real = verify(archived_vtu, OLD)
    assert real == {
        "arrays": 5, "scalars": 17, "points": 3, "triangles": 1, "field_sum": 6.0,
        "bytes": 955, "sha256": "db4b592e1e0a1495488bf5cf146636ca281dd9480dc5b020432b4fd98cbe55bd",
    }
    new = make_vtu()
    observed = verify(new, CHANGED)
    assert {k: observed[k] for k in ("arrays", "scalars", "points", "triangles", "field_sum")} == {
        "arrays": 5, "scalars": 26, "points": 4, "triangles": 2, "field_sum": 13.5,
    }
    rejects(verify, CHANGED, archived_vtu, "dimensions")
    rejects(verify, CHANGED, make_vtu(("Points", (0, 0, 0, 2, 0, 0, 0, 3, 0, 2, 3, 1))), "Points")
    rejects(verify, CHANGED, make_vtu(("connectivity", (0, 1, 2, 1, 2, 3))), "connectivity")
    rejects(verify, CHANGED, make_vtu(("offsets", (3, 5))), "offsets")
    rejects(verify, CHANGED, make_vtu(("types", (5, 9))), "types")
    rejects(verify, CHANGED, make_vtu(("temperature", (0.5, -4, 7, 10))), "temperature")
    rejects(verify, CHANGED, make_vtu(("temperature", (-4, 0.5, 7))), "frame")
    rejects(verify, CHANGED, new.replace(b'LittleEndian', b'BigEndian'), "schema")
    print(json.dumps({"archived_fixture": real, "synthetic_changed_fixture": observed,
                      "refused": 8, "guests_started": 0}, sort_keys=True))


if __name__ == "__main__":
    main()
