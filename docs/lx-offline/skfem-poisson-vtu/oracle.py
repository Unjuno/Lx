"""Verify the compressed mesh, analytic load, modal solution and exact L2 error."""
from base64 import b64decode
import json
import math
import struct
import sys
from xml.etree import ElementTree as ET
import zlib
from math import cos, sin, pi, sqrt
from itertools import product

def spectral(n=8):
    h = 1 / n
    def sinc(t):
        return sin(t) / t
    # On this triangular grid a nodal hat is a centered box spline in the
    # (1,0), (0,1), (1,-1) directions; each segment contributes a sinc.
    inner = list(product(range(1, n), repeat=2))
    c = 2 * pi**2 * h**2 * sinc(pi*h/2)**2
    rhs = {(i,j): c * (sinc(pi*h)*cos(pi*h*(i-j)) - cos(pi*h*(i+j))) for i,j in inner}
    def mode(k,l,i,j):
        return 2*h*sin(k*i*pi*h)*sin(l*j*pi*h)
    weights = {(k,l): sum(rhs[i,j]*mode(k,l,i,j) for i,j in inner) /
               (4-2*cos(k*pi*h)-2*cos(l*pi*h)) for k,l in inner}
    exact = {(i,j): sum(weights[k,l]*mode(k,l,i,j) for k,l in inner)
             for i,j in inner}
    return rhs, exact


def topology(n=8):
    tris = []
    for i,j in product(range(n), repeat=2):
        b,c = (i+1,j), (i,j+1)
        tris.extend([((i,j), b, c), ((i+1,j+1), b, c)])
    return tris


def exact_l2(u, rhs, tris, n=8):
    # Integral of (u_h - 2 sin(pi*x) sin(pi*y))**2 via the P1 mass matrix.
    mass = 0.
    for tri in tris:
        a,b,c = (u[p] for p in tri)
        mass += a*a + b*b + c*c + a*b + a*c + b*c
    cross = sum(u[k] * rhs[k] for k in rhs)
    return sqrt(1 + mass / (12*n*n) - cross / pi**2)


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def decompress(payload, limit):
    decoder = zlib.decompressobj()
    raw = decoder.decompress(payload, limit + 1)
    check(len(raw) <= limit and decoder.eof and not decoder.unused_data
          and not decoder.unconsumed_tail, "invalid zlib block")
    return raw


def values(root, section, name, count, width, real):
    element, = root.findall(f"{section}/DataArray[@Name='{name}']")
    check(element.get("format") == "binary", "expected inline binary")
    check(int(element.get("NumberOfComponents", "1")) == width, "component count")
    kind = element.get("type")
    check((kind == "Float64") if real else (kind in ("Int32", "Int64")), "VTU type")
    dtype = {"Float64": "d", "Int64": "q", "Int32": "i"}[kind]
    spec = f"<{count * width}{dtype}"
    encoded = element.text.strip()
    n, size, last, length = struct.unpack("<4I", b64decode(encoded[:24], validate=True))
    check((n, size, last) == (1, 32768, struct.calcsize(spec)), "unexpected VTU header")
    payload = b64decode(encoded[24:], validate=True)
    check(len(payload) == length, "wrong payload length")
    raw = decompress(payload, last)
    vals = struct.unpack(spec, raw)
    check(all(math.isfinite(v) for v in vals), "nonfinite field")
    if width == 1:
        return vals
    return [vals[k:k+width] for k in range(0, len(vals), width)]


def verify(data):
    check(set(data) == {"dofs", "triangles", "l2_error", "vtu_zlib_base64"}, "schema")
    check((data["dofs"], data["triangles"]) == (81, 128), "metrics")
    xml = decompress(b64decode(data["vtu_zlib_base64"], validate=True), 16384)
    root = ET.fromstring(xml)
    check(root.tag == "VTKFile" and root.get("type") == "UnstructuredGrid", "not VTU")
    check(root.get("byte_order") == "LittleEndian" and root.get("header_type", "UInt32") == "UInt32", "endianness")
    check(root.get("compressor") == "vtkZLibDataCompressor", "compressor")
    piece, = root.findall("UnstructuredGrid/Piece")
    check((piece.get("NumberOfPoints"), piece.get("NumberOfCells")) == ("81", "128"), "VTU dimensions")
    check(len(piece.findall("*/DataArray")) == 5, "unexpected arrays")
    points = values(piece, "Points", "Points", 81, 3, True)
    ids = [(int(x*8), int(y*8)) for x,y,z in points]
    check(set(ids) == set(product(range(9), repeat=2)), "grid coverage")
    check(points == [(i/8, j/8, 0) for i,j in ids], "grid coordinates")
    check(values(piece, "Cells", "offsets", 128, 1, False) == tuple(range(3, 385, 3)), "offsets")
    check(values(piece, "Cells", "types", 128, 1, False) == (5,)*128, "cell types")
    flat = values(piece, "Cells", "connectivity", 384, 1, False)
    connectivity = [flat[k:k+3] for k in range(0, len(flat), 3)]
    check(all(0 <= k < 81 for tri in connectivity for k in tri), "index")
    cells = {tuple(sorted(ids[k] for k in tri)) for tri in connectivity}
    tris = topology()
    check(cells == {tuple(sorted(tri)) for tri in tris}, "mesh topology")
    u = dict(zip(ids, values(piece, "PointData", "u", 81, 1, True)))
    rhs, exact = spectral()
    check(all(u[k] == 0 for k in u if k not in rhs), "Dirichlet values")
    residual = max(abs(4*u[i,j] - u[i-1,j] - u[i+1,j] - u[i,j-1] - u[i,j+1] - rhs[i,j])
                   for i,j in rhs)
    discrepancy = max(abs(u[p] - exact[p]) for p in exact)
    measured = data["l2_error"]
    l2 = exact_l2(u, rhs, tris)
    check(residual < 2e-7 and discrepancy < 1e-6, "PDE mismatch")
    check(abs(measured - 0.04226734266765678) < 1e-11, "legacy quadrature mismatch")
    check(abs(measured - l2) < 2e-6 and l2 < .05, "integrated error mismatch")
    return {"points": len(points), "triangles": len(cells), "dofs_free": len(rhs),
            "uncompressed_xml_bytes": len(xml), "max_analytic_load_residual": residual,
            "max_modal_discrepancy": discrepancy, "l2_exact_field_integral": l2,
            "l2_degree5_quadrature": measured}


if __name__ == "__main__":
    print(json.dumps(verify(json.load(sys.stdin)), sort_keys=True))
