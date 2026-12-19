"""Bounded data-only LX project for a localized steady-state heat load."""
import hashlib
import json
import math
import os

INPUT_SCHEMA = "lx.poisson-heat/v1"
RESULT_SCHEMA = "lx.poisson-heat-result/v1"
INPUT_PATH = "/work/input-heat.bin"
OUTPUT_NAME = "heat-field"
GRID_CELLS = 8
MAX_INPUT_BYTES = 4096
MAX_OUTPUT_BYTES = 8192
MAX_ABS = 10_000


class HeatInputError(ValueError):
    """Invalid heat data; messages do not disclose submitted values."""


def _unique_object(pairs):
    value = {}
    for key, part in pairs:
        if key in value:
            raise HeatInputError("duplicate JSON field")
        value[key] = part
    return value


def _bad_constant(_token):
    raise HeatInputError("nonfinite JSON number")


def _number(value):
    if type(value) not in (int, float) or not -MAX_ABS <= value <= MAX_ABS:
        raise HeatInputError("heat and boundary values must be finite numbers within ±10000")
    value = float(value)
    if not math.isfinite(value):
        raise HeatInputError("heat and boundary values must be finite")
    return value


def validate(raw: bytes) -> dict:
    """Validate fixed-size y-major heat cells and boundary [c, a, b]."""
    if not isinstance(raw, bytes):
        raise TypeError("heat input must be bytes")
    if not 1 <= len(raw) <= MAX_INPUT_BYTES:
        raise HeatInputError("heat input must contain 1 to 4096 bytes")
    try:
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object,
                          parse_constant=_bad_constant)
    except HeatInputError:
        raise
    except (ValueError, RecursionError):
        raise HeatInputError("heat input must be valid UTF-8 JSON") from None
    if (not isinstance(data, dict) or data.keys() != {"schema", "heat", "boundary"}
            or data["schema"] != INPUT_SCHEMA):
        raise HeatInputError("expected the heat schema and exact input fields")
    heat = data["heat"]
    n = GRID_CELLS
    if (not isinstance(heat, list) or len(heat) != n
            or any(not isinstance(row, list) or len(row) != n for row in heat)):
        raise HeatInputError("heat must have 8 rows of 8 cells in y-major order")
    boundary = data["boundary"]
    if not isinstance(boundary, list) or len(boundary) != 3:
        raise HeatInputError("boundary must contain [c, a, b]")
    return {"schema": INPUT_SCHEMA,
            "heat": [[_number(value) for value in row] for row in heat],
            "boundary": [_number(value) for value in boundary]}


def _grid(mesh, np):
    """Check the old regular NW–SE topology and map node IDs to y-major order."""
    n = GRID_CELLS
    width = n + 1
    pos = n * mesh.p
    if pos.shape != (2, width * width) or mesh.t.shape != (3, 2 * n * n):
        raise RuntimeError("unexpected fixed heat mesh dimensions")
    ij = pos.astype(np.int64)
    node_id = width * ij[1] + ij[0]
    if (not np.array_equal(ij, pos) or np.any(ij < 0) or np.any(ij > n)
            or not np.array_equal(np.sort(node_id), np.arange(width * width))):
        raise RuntimeError("unexpected fixed heat mesh coordinates")
    expected = set()
    for y in range(n):
        for x in range(n):
            sw = width * y + x
            se, nw, ne = sw + 1, sw + width, sw + width + 1
            expected.update(((sw, se, nw), (se, nw, ne)))
    actual = {tuple(sorted(int(i) for i in face)) for face in node_id[mesh.t].T}
    if actual != expected:
        raise RuntimeError("unexpected fixed NW-SE heat mesh topology")
    return ij, node_id


def compute(raw: bytes) -> dict:
    """Solve -Laplacian(T)=heat on the unit square with affine Dirichlet data."""
    data = validate(raw)
    import numpy as np
    import skfem as fem
    from skfem.models.poisson import laplace

    if fem.__version__ != "11.0.0":
        raise RuntimeError("expected pinned scikit-fem 11.0.0")
    mesh = fem.MeshTri().refined(3)
    ij, node_id = _grid(mesh, np)
    basis = fem.Basis(mesh, fem.ElementTriP1(), intorder=5)
    if not np.array_equal(basis.doflocs, mesh.p):
        raise RuntimeError("unexpected P1 node layout")

    cell_x, cell_y = ij[:, mesh.t].min(axis=1)
    source = np.asarray(data["heat"], dtype=np.float64)
    # A 2-D quadrature array is a field; a 1-D array would be nodal DOFs.
    heat_values = np.broadcast_to(source[cell_y, cell_x, None], basis.dx.shape)

    @fem.LinearForm
    def body_heat(v, w):
        return w.heat * v

    stiffness = fem.asm(laplace, basis)
    loads = fem.asm(body_heat, basis, heat=heat_values)
    c, a, b = data["boundary"]
    prescribed = c + a * basis.doflocs[0] + b * basis.doflocs[1]
    boundary = basis.get_dofs().all()
    on_boundary = np.any((ij == 0) | (ij == GRID_CELLS), axis=0)
    if not np.array_equal(np.sort(boundary), np.flatnonzero(on_boundary)):
        raise RuntimeError("unexpected P1 Dirichlet boundary")
    temperature = fem.solve(*fem.condense(stiffness, loads, x=prescribed.copy(), D=boundary))
    if (temperature.shape != node_id.shape or not np.isfinite(temperature).all()
            or not np.array_equal(temperature[boundary], prescribed[boundary])):
        raise RuntimeError("heat solve returned an invalid temperature field")
    residual = (stiffness @ temperature - loads)[~on_boundary]
    if not np.isfinite(residual).all() or np.max(np.abs(residual)) > 1e-8 * (1 + np.max(np.abs(loads))):
        raise RuntimeError("heat solve residual exceeds the fixed-grid limit")

    width = GRID_CELLS + 1
    y_major = temperature[np.argsort(node_id)].reshape(width, width)
    return {"schema": RESULT_SCHEMA, "input_sha256": hashlib.sha256(raw).hexdigest(),
            "scikit_fem": fem.__version__, "grid_cells": GRID_CELLS,
            "temperature": y_major.tolist()}


def _output_fd() -> int:
    try:
        fds = json.loads(os.environ.get("L1_OUTPUT_FDS", ""), object_pairs_hook=_unique_object)
    except (ValueError, RecursionError):
        raise RuntimeError("configured heat-field output is required") from None
    if not isinstance(fds, dict) or fds.keys() != {OUTPUT_NAME}:
        raise RuntimeError("configured heat-field output is required")
    fd = fds[OUTPUT_NAME]
    if type(fd) is not int or not 3 <= fd < 2**31:
        raise RuntimeError("invalid heat-field output descriptor")
    return fd


def main() -> None:
    fd = _output_fd()
    with open(INPUT_PATH, "rb") as inp:
        data = inp.read(MAX_INPUT_BYTES + 1)
    result = compute(data)
    raw = (json.dumps(result, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode("ascii")
    if not 1 <= len(raw) <= MAX_OUTPUT_BYTES:
        raise RuntimeError("heat-field exceeds its output limit")
    pending = memoryview(raw)
    while pending:
        written = os.write(fd, pending)
        if not 0 < written <= len(pending):
            raise OSError("incomplete heat-field write")
        pending = pending[written:]


if __name__ == "__main__":
    main()

