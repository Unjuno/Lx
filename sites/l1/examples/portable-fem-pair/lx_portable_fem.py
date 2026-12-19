"""Portable P1 heat solve with an exact numeric report and a matching VTU."""
import hashlib
from io import StringIO
import json
import math
import os
import sys

INPUT_SCHEMA = "lx.portable-fem/v1"
RESULT_SCHEMA = "lx.portable-fem-result/v1"
INPUT_PATH = "/work/input-fem.bin"
MAX_INPUT_BYTES = 4096
OUTPUTS = {"fem-metrics": 8192, "fem-field": 16384}
GRID = 8
POINTS = (GRID + 1)**2
TRIANGLES = 2 * GRID**2


class FemInputError(ValueError):
    """Invalid request without echoing the input."""


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise FemInputError("duplicate JSON field")
        result[key] = value
    return result


def _bad_constant(_token):
    raise FemInputError("nonfinite JSON number")


def _number(value):
    if type(value) not in (int, float) or not -10000 <= value <= 10000:
        raise FemInputError("heat and boundary values must be finite and within ±10000")
    value = float(value)
    if not math.isfinite(value):
        raise FemInputError("heat and boundary values must be finite")
    return value


def validate(raw: bytes) -> dict:
    """Validate only the exact byte-bound and data schema; imports stay standard-library."""
    if not isinstance(raw, bytes):
        raise TypeError("FEM input must be bytes")
    if not 1 <= len(raw) <= MAX_INPUT_BYTES:
        raise FemInputError("FEM input must contain 1 to 4096 bytes")
    try:
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique,
                          parse_constant=_bad_constant)
    except FemInputError:
        raise
    except (ValueError, RecursionError):
        raise FemInputError("FEM input must be valid UTF-8 JSON") from None
    if not isinstance(data, dict) or data.get("schema") != INPUT_SCHEMA:
        raise FemInputError("unsupported portable FEM schema")
    mode = data.get("mode")
    if mode == "legacy-sine" and data.keys() == {"schema", "mode"}:
        return {"schema": INPUT_SCHEMA, "mode": mode}
    if mode != "heat" or data.keys() != {"schema", "mode", "heat", "boundary"}:
        raise FemInputError("expected exactly the fields for legacy-sine or heat")
    heat, boundary = data["heat"], data["boundary"]
    if (not isinstance(heat, list) or len(heat) != GRID
            or any(not isinstance(row, list) or len(row) != GRID for row in heat)):
        raise FemInputError("heat must have 8 rows of 8 cells in y-major order")
    if not isinstance(boundary, list) or len(boundary) != 3:
        raise FemInputError("boundary must contain [c, a, b]")
    return {"schema": INPUT_SCHEMA, "mode": mode,
            "heat": [[_number(q) for q in row] for row in heat],
            "boundary": [_number(v) for v in boundary]}


def _json_bytes(obj):
    return (json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode("ascii")


def _geometry(np):
    """Use the fixed dyadic NW-SE topology, ordered by ascending y then x."""
    n = GRID + 1
    points = np.array([(x / GRID, y / GRID, 0.0) for y in range(n) for x in range(n)],
                      dtype=np.float64)
    triangles = []
    for y in range(GRID):
        for x in range(GRID):
            sw = y * n + x
            se, nw, ne = sw + 1, sw + n, sw + n + 1
            triangles.extend(((sw, se, nw), (se, ne, nw)))
    return points, np.asarray(triangles, dtype=np.int32)


def _solve_legacy(np, fem, points, triangles):
    """Use the old P1, intorder=5, amplitude=2 case and direct SciPy solve."""
    from scipy.sparse.linalg import spsolve
    from skfem.models.poisson import laplace

    mesh = fem.MeshTri().refined(3)
    basis = fem.Basis(mesh, fem.ElementTriP1(), intorder=5)
    if (mesh.p.shape != (2, POINTS) or mesh.t.shape != (3, TRIANGLES)
            or not np.array_equal(mesh.p, basis.doflocs)):
        raise RuntimeError("unexpected legacy P1 geometry")
    xy = GRID * mesh.p
    ij = xy.astype(np.int64)
    if not np.array_equal(ij, xy) or np.any(ij < 0) or np.any(ij > GRID):
        raise RuntimeError("unexpected legacy P1 coordinates")
    ids = ij[1] * (GRID + 1) + ij[0]
    order = np.argsort(ids)
    if not np.array_equal(mesh.p.T[order], points[:, :2]):
        raise RuntimeError("unexpected legacy P1 ordering")
    if (set(map(tuple, np.sort(ids[mesh.t].T, axis=1)))
            != set(map(tuple, np.sort(triangles, axis=1)))):
        raise RuntimeError("unexpected legacy P1 connectivity")

    @fem.LinearForm
    def load(v, w):
        return 4 * np.pi**2 * np.sin(np.pi*w.x[0]) * np.sin(np.pi*w.x[1]) * v

    @fem.Functional
    def error(w):
        return (w.uh - 2 * np.sin(np.pi*w.x[0]) * np.sin(np.pi*w.x[1]))**2

    stiffness, loads, result, free = fem.condense(
        fem.asm(laplace, basis), fem.asm(load, basis), D=basis.get_dofs())
    result[free] = spsolve(stiffness, loads)
    l2 = float(np.sqrt(error.assemble(basis, uh=basis.interpolate(result))))
    if not math.isfinite(l2) or l2 < 0:
        raise RuntimeError("invalid legacy L2 error")
    return result[order], l2


def _solve_heat(data, np):
    import lx_poisson_heat as heat

    if sys.platform == "wasi" and not heat.__file__.startswith("/work/project.zip/"):
        raise RuntimeError("expected the pinned heat project module")
    # Reuse the published solver exactly once. The portable input hash remains
    # the hash of the original request, not of this private adapter document.
    heat_raw = _json_bytes({"schema": "lx.poisson-heat/v1", "heat": data["heat"],
                            "boundary": data["boundary"]})
    result = heat.compute(heat_raw)
    if (result["schema"] != "lx.poisson-heat-result/v1" or result["grid_cells"] != GRID
            or result["scikit_fem"] != "11.0.0"
            or result["input_sha256"] != hashlib.sha256(heat_raw).hexdigest()):
        raise RuntimeError("unexpected heat project result")
    field = np.asarray(result["temperature"], dtype=np.float64)
    if field.shape != (GRID + 1, GRID + 1):
        raise RuntimeError("unexpected heat-field dimensions")
    return field.reshape(POINTS), None


def _flux(temperature, triangles, np):
    """Evaluate the gradient of the P1 field on each right triangle."""
    lower, upper = temperature[triangles[::2]], temperature[triangles[1::2]]
    out = np.zeros((TRIANGLES, 3), dtype=np.float64)
    # Lower vertices are (SW, SE, NW); upper vertices are (SE, NE, NW).
    out[::2, 0] = GRID * (lower[:, 0] - lower[:, 1])
    out[::2, 1] = GRID * (lower[:, 0] - lower[:, 2])
    out[1::2, 0] = GRID * (upper[:, 2] - upper[:, 1])
    out[1::2, 1] = GRID * (upper[:, 0] - upper[:, 1])
    return out


def _vtu(np, meshio, points, triangles, temperature, flux):
    buf = StringIO()
    meshio.write(buf, meshio.Mesh(points, [("triangle", triangles)],
                                 point_data={"temperature": temperature},
                                 cell_data={"heat_flux": [flux]}),
                 file_format="vtu", binary=True, compression="zlib")
    xml = buf.getvalue()
    raw = xml.encode("utf-8")
    if (not 1 <= len(raw) <= OUTPUTS["fem-field"]
            or 'compressor="vtkZLibDataCompressor"' not in xml or 'format="ascii"' in xml):
        raise RuntimeError("unexpected bounded compressed-binary FEM output")
    reread = meshio.read(StringIO(xml), file_format="vtu")
    if (not np.array_equal(reread.points, points) or len(reread.cells) != 1
            or reread.cells[0].type != "triangle"
            or not np.array_equal(reread.cells[0].data, triangles)
            or reread.point_data.keys() != {"temperature"}
            or not np.array_equal(reread.point_data["temperature"], temperature)
            or reread.cell_data.keys() != {"heat_flux"} or len(reread.cell_data["heat_flux"]) != 1
            or not np.array_equal(reread.cell_data["heat_flux"][0], flux)):
        raise RuntimeError("FEM VTU changed the structure, temperature, or flux on reread")
    return raw


def compute(raw: bytes) -> tuple[dict, bytes]:
    data = validate(raw)
    import numpy as np
    import skfem as fem
    import meshio

    if fem.__version__ != "11.0.0":
        raise RuntimeError("expected pinned scikit-fem 11.0.0")
    if sys.platform == "wasi" and (not meshio.__file__.startswith("/work/project.zip/")
                                   or not fem.__file__.startswith("/lx-deps/")):
        raise RuntimeError("expected the pinned project profile and read-only FEM dependency")
    points, triangles = _geometry(np)
    temperature, l2 = (_solve_legacy(np, fem, points, triangles) if data["mode"] == "legacy-sine"
                       else _solve_heat(data, np))
    if temperature.shape != (POINTS,) or not np.isfinite(temperature).all():
        raise RuntimeError("invalid FEM nodal temperatures")
    flux = _flux(temperature, triangles, np)
    if not np.isfinite(flux).all():
        raise RuntimeError("nonfinite FEM heat flux")
    vtu = _vtu(np, meshio, points, triangles, temperature, flux)
    metrics = {"schema": RESULT_SCHEMA, "mode": data["mode"],
               "input_sha256": hashlib.sha256(raw).hexdigest(),
               "vtu_sha256": hashlib.sha256(vtu).hexdigest(),
               "points": POINTS, "triangles": TRIANGLES,
               "temperature": temperature.reshape(GRID + 1, GRID + 1).tolist(),
               "l2_error": l2, "flux_max": float(np.max(np.hypot(flux[:, 0], flux[:, 1])))}
    return metrics, vtu


def _descriptors():
    try:
        fds = json.loads(os.environ.get("L1_OUTPUT_FDS", ""), object_pairs_hook=_unique)
    except (ValueError, RecursionError):
        raise RuntimeError("the two named FEM outputs are required") from None
    if (not isinstance(fds, dict) or fds.keys() != OUTPUTS.keys()
            or any(type(fd) is not int or not 3 <= fd < 2**31 for fd in fds.values())
            or len(set(fds.values())) != len(OUTPUTS)):
        raise RuntimeError("the two distinct named FEM descriptors are required")
    return fds


def _write_all(fd, data):
    pending = memoryview(data)
    while pending:
        n = os.write(fd, pending)
        if not 0 < n <= len(pending):
            raise OSError("incomplete FEM artifact write")
        pending = pending[n:]


def main() -> None:
    fds = _descriptors()
    with open(INPUT_PATH, "rb") as inp:
        raw = inp.read(MAX_INPUT_BYTES + 1)
    metrics, vtu = compute(raw)
    results = {"fem-metrics": _json_bytes(metrics), "fem-field": vtu}
    if any(not 1 <= len(value) <= OUTPUTS[name] for name, value in results.items()):
        raise RuntimeError("one of the FEM artifacts exceeds its bound")
    # Both complete results are verified before either write. L1 publishes
    # its named outputs only after a successful terminal.
    for name, value in results.items():
        _write_all(fds[name], value)


if __name__ == "__main__":
    main()

