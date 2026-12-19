"""Verify the bounded NW→SE P1 heat-field result on all nodes without scikit-fem."""
from fractions import Fraction as Q
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
import sys

N = 8
INPUT_BYTES = 4096
OUTPUT_BYTES = 8192
ABS_INPUT = 10_000
INPUT = "lx.poisson-heat/v1"
OUTPUT = "lx.poisson-heat-result/v1"


def need(ok, why):
    if not ok:
        raise ValueError(why)


def unique(pairs):
    obj = {}
    for key, value in pairs:
        need(key not in obj, "duplicate JSON key")
        obj[key] = value
    return obj


def nonfinite(_):
    raise ValueError("nonfinite JSON number")


def obj(raw, limit, keys):
    need(type(raw) is bytes and 0 < len(raw) <= limit, "invalid JSON byte length")
    try:
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique, parse_constant=nonfinite)
    except (UnicodeError, RecursionError) as e:
        raise ValueError("invalid bounded UTF-8 JSON") from e
    need(type(data) is dict and data.keys() == keys, "unexpected JSON fields")
    return data


def finite(value, bound=None):
    need(type(value) in (int, float), "expected real JSON number")
    if bound is not None:
        need(abs(value) <= bound, "input value out of bounds")
    try:
        x = float(value)
    except OverflowError as e:
        raise ValueError("nonfinite JSON number") from e
    need(isfinite(x), "nonfinite JSON number")
    return x


def rows(table, size):
    need(type(table) is list and len(table) == size and
         all(type(row) is list and len(row) == size for row in table), "wrong field shape")


def read_input(raw):
    data = obj(raw, INPUT_BYTES, {"schema", "heat", "boundary"})
    need(data["schema"] == INPUT, "input schema mismatch")
    heat = data["heat"]
    rows(heat, N)
    boundary = data["boundary"]
    need(type(boundary) is list and len(boundary) == 3, "wrong affine boundary shape")
    # The project consumes binary64 numbers; preserve those inputs exactly
    # here, then assemble and solve only with exact rational arithmetic.
    return [[Q(finite(v, ABS_INPUT)) for v in row] for row in heat], tuple(Q(finite(v, ABS_INPUT)) for v in boundary)


def cell_loads(heat):
    loads = [[Q(0) for _ in range(N+1)] for _ in range(N+1)]
    for j, row in enumerate(heat):
        for i, q in enumerate(row):
            per_triangle_node = Q(q) / (6*N*N)
            # Each cell consists of SW-SE-NW and SE-NE-NW.
            loads[j][i] += per_triangle_node
            loads[j][i+1] += 2 * per_triangle_node
            loads[j+1][i] += 2 * per_triangle_node
            loads[j+1][i+1] += per_triangle_node
    return loads


def neighbors(i, j):
    return (i-1, j), (i+1, j), (i, j-1), (i, j+1)


def exact_solve(matrix, rhs):
    size = len(rhs)
    # The known Dirichlet five-point matrix is SPD; all pivots are positive.
    for k in range(size):
        p = matrix[k][k]
        need(p > 0, "nonpositive independent stiffness pivot")
        for i in range(k+1, size):
            if matrix[i][k]:
                w = matrix[i][k] / p
                matrix[i][k] = Q(0)
                for j in range(k+1, size):
                    matrix[i][j] -= w * matrix[k][j]
                rhs[i] -= w * rhs[k]
    solved = [Q(0)] * size
    for i in range(size-1, -1, -1):
        solved[i] = (rhs[i] - sum(matrix[i][j]*solved[j] for j in range(i+1, size))) / matrix[i][i]
    return solved


def reference(heat, lift):
    c, a, b = lift
    field = [[c + a*Q(i, N) + b*Q(j, N) for i in range(N+1)] for j in range(N+1)]
    loads = cell_loads(heat)
    points = [(i,j) for j in range(1, N) for i in range(1, N)]
    pos = {p: k for k,p in enumerate(points)}
    order = len(points)
    m = [[Q(0) for _ in points] for _ in points]
    rhs = [Q(0)] * order
    for k, (i,j) in enumerate(points):
        m[k][k] = Q(4)
        rhs[k] = loads[j][i]
        for x,y in neighbors(i,j):
            n = pos.get((x,y))
            if n is None:
                rhs[k] += field[y][x]
            else:
                m[k][n] = Q(-1)
    for (i,j), value in zip(points, exact_solve(m, rhs), strict=True):
        field[j][i] = value
    return field, loads


def verify(input_raw, result_raw):
    heat, lift = read_input(input_raw)
    result = obj(result_raw, OUTPUT_BYTES, {"schema", "input_sha256", "scikit_fem", "grid_cells", "temperature"})
    need(result["schema"] == OUTPUT and result["scikit_fem"] == "11.0.0" and
         type(result["grid_cells"]) is int and result["grid_cells"] == N, "result schema or identity mismatch")
    digest = sha256(input_raw).hexdigest()
    need(result["input_sha256"] == digest, "result binds a different input")
    rows(result["temperature"], N+1)
    observed = [[Q(finite(x)) for x in row] for row in result["temperature"]]
    canonical = json.dumps(result, allow_nan=False, sort_keys=True, separators=(",", ":")).encode("ascii") + b"\n"
    need(result_raw == canonical, "noncanonical heat-field bytes")

    field, loads = reference(heat, lift)
    maximum = Q(0)
    for j in range(N+1):
        for i in range(N+1):
            delta = abs(observed[j][i] - field[j][i])
            need(delta <= max(1, abs(field[j][i])) / (10**10), "independent nodal value mismatch")
            maximum = max(maximum, delta)
    rmax = max(abs(4*observed[j][i] - sum(observed[y][x] for x,y in neighbors(i,j)) - loads[j][i])
               for j in range(1, N) for i in range(1, N))
    scale = max(Q(1), max(abs(v) for row in field for v in row), max(abs(v) for row in loads for v in row))
    need(rmax <= scale / (10**11), "independent stiffness residual mismatch")
    return {"grid_cells": N, "verified_nodes": (N+1)**2, "verified_interior_nodes": (N-1)**2,
            "verified_boundary_nodes": 4*N, "expected_center": str(field[N//2][N//2]),
            "integrated_source": str(sum(q for row in heat for q in row)/(N*N)),
            "max_node_error": float(maximum), "max_free_residual": float(rmax),
            "input_sha256": digest, "output_bytes": len(result_raw),
            "output_sha256": sha256(result_raw).hexdigest()}


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: verify_poisson_heat.py EXACT-INPUT.json < heat-field.json")
    with Path(sys.argv[1]).open("rb") as data:
        result = verify(data.read(INPUT_BYTES+1), sys.stdin.buffer.read(OUTPUT_BYTES+1))
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
