"""Numerical oracle for fem_p1.py stdout. No package imports or network traffic."""
import json
import math
import sys

MAX_BYTES = 4000
FIELDS = {"n", "nnz", "peak", "l2", "energy", "nodal", "residual"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique_object(items):
    record = dict(items)
    require(len(items) == len(record), "duplicate JSON field")
    return record


def validate(raw):
    """Check only the numerical stdout, not identity, stop or execution provenance."""
    require(0 < len(raw) <= MAX_BYTES, "invalid output length")
    data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)
    require(type(data) is list and len(data) == 2, "expected two meshes")
    for n, row in zip((8, 16), data):
        require(type(row) is dict and row.keys() == FIELDS, "unexpected fields")
        require(all(type(x) in (float, int) and math.isfinite(x) for x in row.values()),
                "expected finite numbers")
        require(type(row["n"]) is int and row["n"] == n, "mesh size")
        require(type(row["nnz"]) is int and row["nnz"] == 3*n-5, "nonzero count")
        for k, exact in (("l2", 1/(n*n*math.sqrt(30))),
                         ("energy", 1/(n*math.sqrt(3))), ("peak", 0.25)):
            require(abs(row[k] - exact) < 1e-13, "wrong " + k)
        for k in ("nodal", "residual"):
            require(0 <= row[k] < 1e-13, "wrong " + k)
    for k, factor in (("l2", 4.0), ("energy", 2.0)):
        require(abs(data[0][k] / data[1][k] - factor) < 1e-12, "wrong " + k + " rate")


if __name__ == "__main__":
    try:
        validate(sys.stdin.buffer.read(MAX_BYTES + 1))
    except (ValueError, OverflowError, RecursionError) as exc:
        sys.exit(f"FAIL: {exc}")
    print("PASS: P1 FEM numerical output")
