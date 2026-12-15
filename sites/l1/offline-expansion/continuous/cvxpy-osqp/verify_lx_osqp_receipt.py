"""Independently audit the saved metered OSQP receipt; never starts Wasm.

Usage from the evidence directory: python3 -IB verify_lx_osqp_receipt.py
Optional: add the exact metered WASM, original stdlib ZIP and project ZIP
on the command line to independently check their bytes and layout.
"""
from fractions import Fraction as Q
import hashlib
from io import BytesIO
import json
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parent
PREFIX = b'import sys\nsys.path.insert(0, "/work/project.zip")\n'
ATTEMPT = "353f1edbc454106f2c8f6b6260aa49646192d65358b98b04830da93bf36741d7"
TERMINAL = "b9fdb12af91db159fd368ba804600f45bf32d0abca6655a80b31182dbd805493"
ORIGINAL = {
    "osqp/__init__.py": "667516092ec233fda3953ea9f46625501ff8c94b",
    "osqp/interface.py": "67b659afd39a3cc84c455656ea06a9ddd34f5309",
    "osqp/builtin.py": "96cb2d3038ceebee56a9cdcbd5e4b54ce1607912",
    "osqp/LICENSE": "8dada3edaf50dbc082c9a125058f25def75e625a",
}


def need(condition, why):
    if not condition:
        raise ValueError(why)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def fixed_file(path, expect):
    raw = path.read_bytes()
    need(sha(raw) == expect, "hash mismatch " + path.name)
    return raw


def q(num, den=1):
    return Q(num, den)


def errors(record):
    need(record["osqp"] == "1.0.4" and record["backend"] == "builtin", "backend")
    need(type(record["iterations"]) is int and 0 < record["iterations"] <= 1000, "iterations")
    need(len(record["x"]) == 3 and len(record["dual"]) == 4, "shape")
    need(all(type(value) in (int, Q) for value in [*record["x"], *record["dual"],
         record["value"], record["max_error"]]), "invalid numeric field")
    x = list(map(Q, record["x"]))
    y = list(map(Q, record["dual"]))
    optimum = [q(0), q(7, 5), q(13, 5)]
    shift = [q(-2), q(2), q(3)]
    scale = range(1, 4)
    bound_violation = max([q(0)] + [-u for u in x] + [u - 10 for u in x])
    objective = sum(w * (v - s)**2 for w,v,s in zip(scale,x,shift))
    square = sum(w * (v - o)**2 for w,v,o in zip(scale,x,optimum))
    # Include the equality residual term so the identity holds for any x.
    # On the feasible set that term vanishes and the remaining lower bound
    # proves the unique minimizer independently of the solver.
    need(objective - q(26,5) == square + q(32,5)*x[0] - q(12,5)*(sum(x)-4),
         "objective identity")
    residuals = {
        "primal": max(abs(sum(x) - 4), bound_violation),
        "solution": max(abs(a-b) for a,b in zip(x,optimum)),
        "objective": max(abs(record["value"] - q(26,5)),
                         abs(record["value"] - objective)),
        "dual": max(abs(a-b) for a,b in zip(y,[q(12,5), q(-32,5), q(0), q(0)])),
        "stationarity": max(abs(2*w*(v-s) + y[0] + b)
                            for w,v,s,b in zip(scale,x,shift,y[1:])),
        "complementarity": max(abs(min(0,b)*v) + abs(max(0,b)*(10-v))
                               for v,b in zip(x,y[1:])),
    }
    need(max(residuals.values()) < q(2,10**12), "independent KKT check")
    need(0 <= record["max_error"] < q(2,10**12), "reported numerical error")
    return {k: float(v) for k,v in residuals.items()}


def u32(m):
    out = 0
    for s in range(0, 35, 7):
        b = m.read(1)
        need(len(b) == 1, "truncated integer")
        out |= (b[0] & 127) << s
        if b[0] < 128 and out < (1 << 32):
            return out
    raise ValueError("invalid integer")


def module(raw):
    m = BytesIO(raw)
    need(m.read(8) == b"\0asm\1\0\0\0", "module header")
    sections = {}
    while tag := m.read(1):
        size = u32(m)
        item = m.read(size)
        need(tag[0] not in sections and len(item) == size, "section")
        sections[tag[0]] = item
    need(8 not in sections and sections[5] == bytes.fromhex("01018005800c"),
         "start section or memory cap")
    m = BytesIO(sections[2])
    names = []
    need(u32(m) == 42, "import count")
    for _ in range(42):
        need(m.read(u32(m)) == b"wasi_snapshot_preview1", "import namespace")
        names.append(m.read(u32(m)).decode("ascii"))
        need(m.read(1) == b"\0", "non-function import")
        u32(m)
    need(m.read(1) == b"", "import table layout")
    return sha(" ".join(sorted(names)).encode())


def validate(root, bins):
    a = json.loads(fixed_file(root/"lx-attempt.json",ATTEMPT))
    t = json.loads(fixed_file(root/"lx-result.json",TERMINAL))
    need(all(t[k] == v for k,v in a.items()), "start/terminal disagreement")
    need(t["calls"] == 1 and t["pass"] and t["exit_code"] == 0
         and t["stderr_bytes"] == 0 and t["stderr"] == "" and t["termination"] is None,
         "terminal state")
    need(t["language"] == "site-wasi-python" and t["python_version"] == "3.15.2"
         and t["scope"] == "Offline LX shim; not Sites, not CVXPY", "scope")
    need(t["module_bytes"] < 32 << 20 and t["project_bytes"] <= 256 << 10 and
         0 < t["fuel_used"] <= t["fuel_cap"] == 650_000_000 and t["linear_memory_mib"] == 96,
         "limits")
    out = t["stdout"].encode()
    need(len(out) == t["stdout_bytes"] == 254 and len(out) < t["stdout_cap"]
         and sha(out) == t["stdout_sha256"], "stdout")
    r = json.loads(out,parse_float=Q)
    pins = t["pins"]
    need(sha(PREFIX + (root/"osqp_python_qp.py").read_bytes()) == pins["code"], "fixture")
    met = json.loads((root/"meter-result.json").read_bytes())
    need(met["status"] == "PASS" and met["metered"] ==
         {"sha256":pins["wasm"],"bytes":t["module_bytes"]}, "meter binding")
    link = json.loads((root/"python-link-result.json").read_bytes())
    need(link["module_sha256"] == met["source_module"] and
         all(link[k]["exit_code"] == 0 for k in ("binding","registration","link")), "link chain")
    if bins:
        need(len(bins) == 3, "provide all pinned binaries or none")
        wasm, stdlib, project = [fixed_file(path,pins[k]) for path,k in
                                zip(bins, ("wasm","stdlib","project"))]
        need(module(wasm) == pins["imports"] and len(wasm) == t["module_bytes"], "wasm")
        need(len(stdlib) < 32 << 20 and len(project) == t["project_bytes"], "zip budgets")
        with zipfile.ZipFile(BytesIO(project)) as z:
            need(len(set(z.namelist())) == len(z.namelist()) == 34
                 and z.testzip() is None, "project ZIP integrity")
            for name, expected in ORIGINAL.items():
                src = z.read(name)
                need(hashlib.sha1(b"blob %d\0"%len(src)+src).hexdigest() == expected, name)
            need(z.read("osqp/_version.py") == b'version = "1.0.4"\n', "version")
    return {"iteration": r["iterations"], "errors": errors(r), "binary_readback": bool(bins),
            "fuel":t["fuel_used"], "stdout_sha256":sha(out)}


if __name__ == "__main__":
    print(json.dumps(validate(ROOT, list(map(Path, sys.argv[1:]))),sort_keys=True))
