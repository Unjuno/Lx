#!/usr/bin/env python3
"""Check a retained bounded screened-diffusion result without NumPy or a solve."""
import argparse
from hashlib import sha256
import json
from math import fsum, isfinite, sqrt
import os
from pathlib import Path
import stat
from struct import unpack
import sys

LIMIT = 1e-9


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate grid field")
        obj[key] = value
    return obj


def trusted_blob(name, path, expected, limit, exact=None):
    if len(expected) != 64 or any(c not in "0123456789abcdef" for c in expected):
        raise ValueError(f"{name} SHA-256 must be 64 lowercase hexadecimal characters")
    # Files are local saved artifacts. Refuse pipes/devices rather than
    # consuming an unbounded stream; nonblocking open avoids waiting on FIFO.
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0))
    with os.fdopen(fd, "rb") as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise ValueError(f"{name} must be an ordinary file")
        raw = stream.read(limit + 1)
    if not 1 <= len(raw) <= limit or (exact is not None and len(raw) != exact):
        raise ValueError(f"{name} length does not match the bounded input")
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"{name} SHA-256 mismatch")
    return raw


def load_grid(raw):
    obj = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)
    if not isinstance(obj, dict) or set(obj) != {"schema", "rows", "cols", "rhs_sha256"}:
        raise ValueError("wrong grid schema fields")
    if obj["schema"] != "lx.screened-diffusion/v1":
        raise ValueError("unknown grid schema")
    h, w = obj["rows"], obj["cols"]
    if (type(h) is not int or type(w) is not int
            or not 8 <= h <= 128 or not 8 <= w <= 128 or h*w > 9216):
        raise ValueError("grid shape outside the solver's bounded contract")
    return h, w, obj["rhs_sha256"]


def check_equation(h, w, rhs, solution):
    if not all(map(isfinite, rhs)) or not all(map(isfinite, solution)):
        raise ValueError("RHS or solution contains a non-finite value")
    scale = max(map(abs, rhs))
    if scale == 0:
        if any(solution):
            raise ValueError("nonzero residual for zero RHS")
        return 0.0
    if not 1e-100 <= scale <= 1e100:
        raise ValueError("RHS scale outside the solver's bounded contract")
    # A = I+3L is strictly diagonally dominant by at least 1; a
    # residual-passing solution obeys ||x||inf <= ||b||inf+||r||inf.
    # This loose 2x guard prevents overflow from forged finite operands.
    if max(map(abs, solution)) > 2*scale:
        raise ValueError("solution magnitude incompatible with the residual limit")

    # Independent flux formulation with explicit zero exterior neighbors;
    # no solve, NumPy, shared stencil, or solver-reported residual.
    def squared_residuals():
        for i in range(h):
            for j in range(w):
                k = i*w+j
                x = solution[k]
                neighbors = (solution[k-w] if i else 0.0,
                             solution[k+w] if i+1<h else 0.0,
                             solution[k-1] if j else 0.0,
                             solution[k+1] if j+1<w else 0.0)
                r = fsum([x, -rhs[k], *(3*(x-y) for y in neighbors)])
                yield r*r

    value = sqrt(fsum(squared_residuals()) / fsum(b*b for b in rhs))
    if not isfinite(value) or value > LIMIT:
        raise ValueError(f"relative residual {value:.12g} exceeds {LIMIT:g}")
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("grid", "rhs", "solution"):
        parser.add_argument("--"+name, required=True, type=Path)
        parser.add_argument("--"+name+"-sha256", required=True)
    args = parser.parse_args()
    try:
        raw_grid = trusted_blob("grid", args.grid, args.grid_sha256, 512)
        h, w, grid_rhs = load_grid(raw_grid)
        count = 8*h*w
        raw_rhs = trusted_blob("rhs", args.rhs, args.rhs_sha256, count, exact=count)
        if grid_rhs != args.rhs_sha256:
            raise ValueError("grid RHS SHA-256 does not match the original RHS")
        raw_sol = trusted_blob("solution", args.solution, args.solution_sha256, count, exact=count)
        fmt = f"<{h*w}d"
        value = check_equation(h, w, unpack(fmt, raw_rhs), unpack(fmt, raw_sol))
    except (OSError, ValueError, OverflowError, RecursionError) as exc:
        detail = exc.strerror if isinstance(exc, OSError) else str(exc)
        print(f"retained diffusion check refused: {detail}", file=sys.stderr)
        return 1

    print(json.dumps({"schema": "lx.screened-diffusion/retained-check-v1",
                      "shape": [h, w], "grid_sha256": args.grid_sha256,
                      "rhs_sha256": args.rhs_sha256,
                      "solution_sha256": args.solution_sha256,
                      "solution_bytes": count, "relative_residual": value,
                      "relative_residual_limit": LIMIT},
                     sort_keys=True, separators=(",", ":"), allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
