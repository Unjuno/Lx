"""Exact simplex integral and rational elimination; no NumPy/SciPy/scikit-fem."""
from fractions import Fraction as F
from math import factorial, isfinite
from itertools import product
import json
import sys

XS = (0, 1, 2, 4)
YS = (0, 1, 3, 4)
POINTS = tuple(product(XS, YS))
TRIANGLES = tuple(t for i, j in product(range(3), repeat=2)
                  for t in ((4*i+j, 4*i+j+1, 4*i+j+5),
                            (4*i+j, 4*i+j+4, 4*i+j+5)))
FREE = (5, 6, 9, 10)
FIXED = tuple(i for i in range(16) if i not in FREE)


def moment(area, *coordinates):
    counts = [coordinates.count(i) for i in range(3)]
    return F(2 * area * (factorial(counts[0]) * factorial(counts[1]) *
                         factorial(counts[2])), factorial(2 + len(coordinates)))


def expected():
    matrix = [[F(0) for _ in range(16)] for _ in range(16)]
    rhs = [F(0) for _ in range(16)]
    for tri in TRIANGLES:
        x, y = tuple(zip(*(POINTS[i] for i in tri)))
        det = (x[1]-x[0])*(y[2]-y[0]) - (x[2]-x[0])*(y[1]-y[0])
        area = F(abs(det), 2)
        gradients = [(F(y[j]-y[k], det), F(x[k]-x[j], det))
                     for j, k in ((1, 2), (2, 0), (0, 1))]
        diff = [F(1 + px + 2*py) for px, py in zip(x, y)]
        react = [2 + F(px, 8) for px in x]
        load = [F(2 + px + 3*py) for px, py in zip(x, y)]
        for i, p in enumerate(tri):
            rhs[p] += sum(load[k] * moment(area, i, k) for k in range(3))
            for j, q in enumerate(tri):
                inner = sum(l * r for l, r in zip(gradients[i], gradients[j]))
                matrix[p][q] += inner * area * sum(diff) / 3
                matrix[p][q] += sum(react[k] * moment(area, i, j, k) for k in range(3))
    solution = [F(x, 2) - F(y, 4) for x, y in POINTS]
    rows = [[matrix[i][j] for j in FREE] +
            [rhs[i] - sum(matrix[i][j] * solution[j] for j in FIXED)] for i in FREE]
    for k in range(4):
        pivot = rows[k][k]
        assert pivot != 0
        rows[k] = [v / pivot for v in rows[k]]
        for j, row in enumerate(rows):
            if j != k:
                rows[j] = [v - row[k]*r for v, r in zip(row, rows[k])]
    for i, row in zip(FREE, rows):
        solution[i] = row[-1]
    return matrix, rhs, solution


def validate(data):
    keys = {"phase", "upstream_source_tag", "distribution_metadata_version", "format", "elements", "dofs", "free", "matrix", "rhs",
            "solution", "free_residual"}
    if type(data) is not dict or keys != set(data) or data["phase"] != "solved":
        raise ValueError("not a full assembly output")
    if (data["upstream_source_tag"], data["distribution_metadata_version"], data["format"], data["elements"], data["dofs"], data["free"]) != (
            "11.0.0", "unknown", "csr", 18, 16, list(FREE)):
        raise ValueError("public API identity mismatch")
    expected_m, expected_rhs, expected_u = expected()
    errs = {"matrix": [], "rhs": [], "solution": []}

    def shape(obj, n):
        if type(obj) is not list or len(obj) != n:
            raise ValueError("bad shape")
        return obj

    def numeric(observed):
        if type(observed) not in (int, float) or not isfinite(observed):
            raise ValueError("bad number")
        return observed

    def check(kind, observed, reference):
        v = numeric(observed)
        err = abs(v - float(reference))
        if err > 1.e-11:
            raise ValueError((kind, v, str(reference)))
        errs[kind].append(err)

    for r, expected_row in zip(shape(data["matrix"], 16), expected_m):
        for v, ref in zip(shape(r, 16), expected_row):
            check("matrix", v, ref)
    for key, ref in (("rhs", expected_rhs), ("solution", expected_u)):
        for v, x in zip(shape(data[key], 16), ref):
            check(key, v, x)

    recomputed = max(abs(sum(a*F.from_float(float(u)) for a, u in
                               zip(expected_m[i], data["solution"])) - expected_rhs[i])
                     for i in FREE)
    reported = numeric(data["free_residual"])
    if not (0 <= reported < 1.e-10 and recomputed < 1.e-10):
        raise ValueError("large residual")
    return {"checked_matrices": len(errs["matrix"]), "checked_loads": len(errs["rhs"]),
            "checked_nodes": len(errs["solution"]), "max_matrix_error": max(errs["matrix"]),
            "max_load_error": max(errs["rhs"]), "max_solution_error": max(errs["solution"]),
            "independent_free_residual": float(recomputed)}


if __name__ == "__main__":
    print(json.dumps(validate(json.load(sys.stdin)), sort_keys=True))
