"""Host-only packer and synthetic-wire controls. Does not run SHAP's native API."""
import ast
from base64 import b64encode
import builtins
from hashlib import sha256
from io import BytesIO
import json
import math
from pathlib import Path
import struct
import symtable
import sys
from zipfile import ZipFile

import sklearn

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from forest_job import run
from pack_forest import validate
from pack_tree_api import modules, package
from verify_forest import eval_tree, f32, forest
from verify_tree_api import decode_and_verify


def check_tree(root):
    files = modules(root)
    for path, code in files.items():
        if not path.endswith(".py"):
            continue
        table = symtable.symtable(code, path, "exec")
        defined = set(table.get_identifiers()) | set(dir(builtins))

        def audit(t):
            for sym in t.get_symbols():
                if sym.is_global() and sym.is_referenced() and sym.get_name() not in defined:
                    raise ValueError((path, sym.get_name()))
            for child in t.get_children():
                audit(child)
        audit(table)
    tree = "shap/explainers/_tree.py"
    original = (root / tree).read_bytes().splitlines(keepends=True)
    target = files[tree]
    # Binding the native routine, parsing sklearn nodes, packing trees,
    # predictions, expected values and additivity must remain upstream code.
    chunks = [(620, 651), (670, 701), (833, 858), (957, 965), (1438, 1488),
              (1594, 1648), (1697, 1719), (1984, 1987)]
    for a, b in chunks:
        if b"".join(original[a-1:b]) not in target:
            raise ValueError((a, b))
    return len(chunks)


def controls(data):
    # Only exercise the data codec here. Do not fabricate a native API receipt.
    job = validate(data)
    fit = run(job)
    trees, _ = forest(job, fit)
    numbers = fit["predictions"].copy()
    p = len(job["train"][0])
    for i, row in enumerate(job["queries"][:min(16, 48 // p)]):
        x = tuple(map(f32, row))
        subset = [math.fsum(eval_tree(t, x, s) for t in trees) / len(trees) for s in range(1 << p)]
        if i == 0:
            numbers.append(subset[0])
        for j in range(p):
            bit = 1 << j
            numbers.append(math.fsum((subset[s | bit] - subset[s]) / (p * math.comb(p - 1, s.bit_count()))
                                     for s in range(1 << p) if not s & bit))

    def encode(vals):
        raw = struct.pack("<%dd" % len(vals), *vals)
        return json.dumps(dict(model="tree_api", sklearn=sklearn.__version__, witness=fit["witness"],
                               values=b64encode(raw).decode()), separators=(",", ":")).encode()+b"\n"

    def check(values):
        return decode_and_verify(encode(values), data, version=sklearn.__version__)

    check(numbers)
    bad_phi = numbers.copy()
    bad_phi[-1] += 0.1
    bad_phi[-2] -= 0.1
    for invalid in (numbers[:-1], numbers+[1.0], [float("nan")]+numbers[1:],
                    [numbers[0]+1]+numbers[1:], bad_phi):
        try:
            check(invalid)
        except ValueError:
            continue
        raise AssertionError("corrupted response not detected")
    return len(encode(numbers))


if __name__ == "__main__":
    root, classical, dependencies = (Path(p) for p in sys.argv[1:])
    data = (HERE/"forest-job.json").read_bytes()
    size = controls(data)
    n = check_tree(root)
    raw = package(classical, dependencies, data, root)
    if raw != package(classical, dependencies, data, root):
        raise ValueError("not deterministic")
    with ZipFile(BytesIO(raw)) as z:
        for p in z.namelist():
            if p.endswith(".py"):
                ast.parse(z.read(p), p)
        count = len(z.namelist())
    print(json.dumps(dict(scope="host_tree_api_packer_and_synthetic_codec_only",
                          sklearn=sklearn.__version__, synthetic_bytes=size,
                          guest_count=0, native_shap_run=False, host_negative_cases=5,
                          native_call_path_chunks=n, project_sha256=sha256(raw).hexdigest(),
                          project_bytes=len(raw), members=count)))
