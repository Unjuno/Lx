"""Fixed-science four-map contraction. Only the named input and named FD are used."""
from hashlib import sha256
import json
import os

INPUT = "/work/input-tensor-chain.bin"
OUTPUT = "contracted-tensor"
EXPR = "ab,bc,cd,de->ae"
SHAPES = ((2, 3), (3, 4), (4, 5), (5, 2))
LEFT = [(0, 1), (0, 2), (0, 1)]
CAP = 1024

def load_matrices(raw):
    if not 0 < len(raw) <= CAP:
        raise ValueError("invalid fixed input length")
    def strict_pairs(pairs):
        obj = dict(pairs)
        if len(obj) != len(pairs):
            raise ValueError("duplicate input key")
        return obj
    doc = json.loads(raw.decode("utf-8", errors="strict"), object_pairs_hook=strict_pairs)
    if type(doc) is not dict or set(doc) != {"schema", "matrices"} or doc["schema"] != "lx.tensor-chain.input/v1":
        raise ValueError("wrong input schema")
    ms = doc["matrices"]
    if type(ms) is not list or len(ms) != len(SHAPES):
        raise ValueError("four matrices required")
    for a, (rows, cols) in zip(ms, SHAPES, strict=True):
        if type(a) is not list or len(a) != rows:
            raise ValueError("matrix row count")
        for row in a:
            if type(row) is not list or len(row) != cols:
                raise ValueError("matrix column count")
            if any(type(x) is not int or not -32 <= x <= 32 for x in row):
                raise ValueError("matrix values must be bounded integers")
    return ms

def calculate(raw):
    import numpy as np
    import opt_einsum as oe
    if np.__version__ != "2.5.4" or oe.__version__ != "3.4.0":
        raise ValueError("unexpected fixed runtime library versions")
    operands = tuple(np.asarray(m, dtype=np.int64) for m in load_matrices(raw))
    chosen, info = oe.contract_path(EXPR, *operands, optimize="optimal", use_blas=False)
    _, left = oe.contract_path(EXPR, *operands, optimize=LEFT, use_blas=False)
    result = oe.contract(EXPR, *operands, optimize=chosen, backend="numpy", use_blas=False)
    if type(result) is not np.ndarray or result.dtype != np.dtype("int64") or result.shape != (2, 2):
        raise ValueError("expected genuine NumPy int64 result")
    obj = {
        "schema": "lx.tensor-chain.result/v1",
        "input_sha256": sha256(raw).hexdigest(),
        "numpy": np.__version__,
        "opt_einsum": oe.__version__,
        "equation": EXPR,
        "dtype": "int64",
        "path": [list(step) for step in chosen],
        "planner_cost": {"chosen": int(info.opt_cost), "left": int(left.opt_cost),
                         "naive": int(info.naive_cost), "largest_intermediate": int(info.largest_intermediate)},
        "values": result.tolist(),
    }
    return (json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode("ascii")

def main():
    outputs = json.loads(os.environ.get("L1_OUTPUT_FDS", "null"))
    if type(outputs) is not dict or set(outputs) != {OUTPUT} or type(outputs[OUTPUT]) is not int or not 3 <= outputs[OUTPUT] < 2**31:
        raise ValueError("exact named output descriptor required")
    with open(INPUT, "rb") as source:
        raw = source.read(CAP + 1)
    result = calculate(raw)
    if not 0 < len(result) <= CAP:
        raise ValueError("bounded named output required")
    tail = memoryview(result)
    while tail:
        n = os.write(outputs[OUTPUT], tail)
        if n <= 0 or n > len(tail):
            raise ValueError("short named output write")
        tail = tail[n:]

if __name__ == "__main__":
    main()
