"""Read the bounded meshio 5.3.5 default-compressed VTU triangle profile.

The existing ASCII reader retains ownership of final topology, scalar-field
and finite-value validation. No writes, network, or install at runtime.
"""
import base64
import binascii
import struct
import xml.etree.ElementTree as ET
import zlib

from wasi_vtu_mesh import (
    MAX_BYTES, MAX_CELLS, MAX_FIELDS, MAX_POINTS, _elements, _INT, read_vtu,
)

BLOCK = 32768
FORMATS = {"Float64": ("d", 8), "Int32": ("i", 4), "Int64": ("q", 8), "UInt8": ("B", 1)}


def _b64(text):
    try:
        raw = base64.b64decode(text, validate=True)
    except (binascii.Error, ValueError) as error:
        raise ValueError("invalid VTU Base64") from error
    if base64.b64encode(raw).decode("ascii") != text:
        raise ValueError("noncanonical VTU Base64")
    return raw


def _compressed_array(node, allowed, count, components):
    dtype = node.get("type")
    if (node.tag != "DataArray" or len(node) or (node.tail or "").strip()
            or set(node.attrib) - {"Name", "NumberOfComponents", "type", "format"}
            or node.get("format") != "binary" or dtype not in allowed
            or node.get("NumberOfComponents", "1") != str(components)):
        raise ValueError("unsupported binary DataArray layout")
    code, width = FORMATS[dtype]
    wanted = count * width
    blocks = (wanted + BLOCK - 1) // BLOCK
    final = wanted - (blocks - 1)*BLOCK
    head_bytes = 4*(3+blocks)
    head_chars = 4*((head_bytes+2)//3)
    text = (node.text or "").strip()
    encoded_header, encoded_data = text[:head_chars], text[head_chars:]
    raw_header = _b64(encoded_header)
    if len(raw_header) != head_bytes:
        raise ValueError("invalid VTU compressed header size")
    found, normal, last, *lengths = struct.unpack("<" + "I"*(blocks+3), raw_header)
    if (found, normal, last) != (blocks, BLOCK, final) or any(n == 0 for n in lengths):
        raise ValueError("invalid VTU compressed block geometry")
    raw_data = _b64(encoded_data)
    if len(raw_data) != sum(lengths):
        raise ValueError("invalid VTU compressed payload size")
    chunks, start = [], 0
    for number, length in enumerate(lengths):
        max_output = final if number == blocks-1 else BLOCK
        dec = zlib.decompressobj()
        try:
            chunk = dec.decompress(raw_data[start:start+length], max_output + 1)
        except zlib.error as error:
            raise ValueError("invalid VTU compressed stream") from error
        if len(chunk) != max_output or not dec.eof or dec.unconsumed_tail or dec.unused_data:
            raise ValueError("invalid VTU expanded block")
        chunks.append(chunk)
        start += length
    values = struct.unpack(f"<{count}{code}", b"".join(chunks))
    node.text = " ".join(map(str, values))
    node.set("format", "ascii")


def read_vtu_binary(blob):
    """Return points, triangles and named scalar arrays from one old-profile VTU."""
    if type(blob) is not bytes or not 1 <= len(blob) <= MAX_BYTES:
        raise ValueError("invalid VTU byte length")
    if not blob.isascii() or b"&" in blob or b"<!" in blob.replace(
            b"<!--This file was created by meshio v5.3.5-->", b""):
        raise ValueError("unsupported binary VTU XML syntax")
    first_pi = blob.find(b"<?")
    if first_pi != -1 and (first_pi != 0 or not blob.startswith(b"<?xml ") or blob.find(b"<?", 2) != -1):
        raise ValueError("unsupported processing instruction")
    try:
        root = ET.fromstring(blob)
    except (ET.ParseError, LookupError) as error:
        raise ValueError("invalid VTU XML") from error
    required = {"type", "version", "byte_order", "compressor"}
    if (root.tag != "VTKFile" or root.attrib.keys() not in (required, required | {"header_type"})
            or root.get("type") != "UnstructuredGrid" or root.get("version") != "0.1"
            or root.get("byte_order") != "LittleEndian" or root.get("header_type", "UInt32") != "UInt32"
            or root.get("compressor") != "vtkZLibDataCompressor"):
        raise ValueError("unsupported binary VTU profile")
    grid = _elements(root, {"UnstructuredGrid"}, {"UnstructuredGrid"})["UnstructuredGrid"]
    piece = _elements(grid, {"Piece"}, {"Piece"})["Piece"]
    if grid.attrib or set(piece.attrib) != {"NumberOfPoints", "NumberOfCells"}:
        raise ValueError("unsupported Piece metadata")

    def bounded(name, limit):
        v = piece.get(name)
        if not _INT.fullmatch(v) or not 1 <= int(v) <= limit:
            raise ValueError("invalid Piece count")
        return int(v)

    n, k = bounded("NumberOfPoints", MAX_POINTS), bounded("NumberOfCells", MAX_CELLS)
    sections = _elements(piece, {"Points", "Cells", "PointData", "CellData"}, {"Points", "Cells"})
    point = _elements(sections["Points"], {"DataArray"}, {"DataArray"})["DataArray"]
    _compressed_array(point, {"Float64"}, 3*n, 3)

    cells = list(sections["Cells"])
    names = {c.get("Name") for c in cells}
    if len(cells) != 3 or names != {"connectivity", "offsets", "types"}:
        raise ValueError("unsupported Cells arrays")
    for c in cells:
        name = c.get("Name")
        kinds = {"Int32", "Int64", "UInt8"} if name == "types" else {"Int32", "Int64"}
        _compressed_array(c, kinds, 3*k if name == "connectivity" else k, 1)
    for tag, count in (("PointData", n), ("CellData", k)):
        if tag in sections:
            group = sections[tag]
            if len(group) > MAX_FIELDS:
                raise ValueError("too many scalar fields")
            for field in group:
                _compressed_array(field, {"Float64"}, count, 1)
    del root.attrib["compressor"]
    root.attrib.pop("header_type", None)
    return read_vtu(ET.tostring(root, encoding="ascii"))
