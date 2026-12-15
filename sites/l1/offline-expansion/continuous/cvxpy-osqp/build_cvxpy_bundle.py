"""Derive a CVXPY/OSQP LX Python ZIP without building _cvxcore or modifying math.

python3.15 build_cvxpy_bundle.py CVXPY_CHECKOUT PINNED_STDLIB_ZIP NEW_DIR
The pinned 3.15.2 compiler translates source to bytecode; no CVXPY code runs here.
"""
from importlib._bootstrap_external import _code_to_hash_pyc
import hashlib
from importlib.util import MAGIC_NUMBER, source_hash
import json
from pathlib import Path
import sys
import zlib
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED


BASE = "1f9ebd363d980a52e0fa81c32ba31d5d13b6fc12cfe551f8d31b0024487b3362"
LOCK = "19358979bb3a05e1150fe0c88d3152b3fb82431c76f0326588bbaa5757801393"
REV = "855923ca93d8d28342e2c6340bdbe3790981198f"
LIMIT = 32 << 20
MOVES = {
    "cvxpy/atoms/quantum_rel_entr.py": (
        b"from scipy.stats import entropy\n", b"        X, Y = values\n"
    ),
    "cvxpy/lin_ops/canon_backend.py": (
        b"from scipy.signal import convolve\n", b"            return convolve(lhs, x)\n"
    ),
    "cvxpy/lin_ops/tree_mat.py": (
        b"from scipy.signal import fftconvolve\n", b"    constant = mul(lin_op.data, {}, is_abs)\n"
    ),
    "cvxpy/reductions/solvers/qp_solvers/daqp_qpif.py": (
        b"from ctypes import c_double, c_int\n", b"        # using naming conventions in\n"
    ),
}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def pins():
    raw = Path(__file__).with_name("cvxpy-source-lock.json").read_bytes()
    if sha(raw) != LOCK:
        raise ValueError("wrong source lock")
    lock = json.loads(raw)
    if lock["ref"] != REV or len(lock["files"]) != 347:
        raise ValueError("wrong CVXPY snapshot")
    return lock["files"]


def move(raw, imp, anchor):
    # Match a complete module-level import and a unique existing call site.
    if raw.startswith(imp):
        if raw.count(imp) != 1:
            raise ValueError("port import duplicated")
        raw = raw[len(imp):]
    elif raw.count(b"\n" + imp) == 1:
        raw = raw.replace(b"\n" + imp, b"\n", 1)
    else:
        raise ValueError("port import changed")
    if raw.count(anchor) != 1:
        raise ValueError("port site changed")
    indent = anchor[:len(anchor) - len(anchor.lstrip())]
    return raw.replace(anchor, indent + imp + anchor, 1)


def build(root, baseline, out):
    if sys.version_info[:3] != (3, 15, 2) or MAGIC_NUMBER.hex() != "520e0d0a":
        raise ValueError("compiler must match pinned CPython 3.15.2 WASI bytecode")
    if sha(baseline.read_bytes()) != BASE:
        raise ValueError("wrong base Python ZIP")
    files = {}
    changes = {}
    for name, pin, size in pins():
        raw = (root / name).read_bytes()
        if len(raw) != size or blob(raw) != pin:
            raise ValueError("upstream Git object changed: " + name)
        if name in MOVES:
            original = raw
            raw = move(raw, *MOVES[name])
            changes[name] = [sha(original), sha(raw)]
        files[name] = raw
    template = files.pop("setup/versioning.py").decode().split('cnt = """', 1)[1].split('"""')[0]
    files["cvxpy/version.py"] = (template % dict(
        version="1.6.5", full_version="1.6.5", git_revision=REV,
        commit_count="Unknown", isrelease="True")).encode()
    files["cvxpy/LICENSE"] = files.pop("LICENSE")
    package = {}
    for name, raw in files.items():
        if name.endswith(".py"):
            code = compile(raw, name, "exec", dont_inherit=True, optimize=0)
            package[name + "c"] = _code_to_hash_pyc(code, source_hash(raw), checked=False)
        else:
            package[name] = raw
    out.mkdir(mode=0o700, exist_ok=False)
    final = out / "python315.zip"

    def write(archive, name, raw):
        info = ZipInfo(name, (1980, 1, 1, 0, 0, 0))
        info.external_attr = 0o100644 << 16
        archive.writestr(info, raw, compress_type=ZIP_DEFLATED, compresslevel=9)

    with ZipFile(baseline) as source, ZipFile(final, "x") as dest:
        names = sorted(source.namelist())
        if len(names) != len(set(names)) or set(names) & set(package):
            raise ValueError("duplicate package member")
        for name in names:
            write(dest, name, source.read(name))
        for name, raw in sorted(package.items()):
            write(dest, name, raw)
    if final.stat().st_size >= LIMIT:
        raise ValueError("32 MiB Python ZIP bound")
    with ZipFile(baseline) as source, ZipFile(final) as dest:
        for name in names:
            if source.read(name) != dest.read(name):
                raise ValueError("base package bytes changed: " + name)
        if dest.testzip() is not None:
            raise ValueError("archive integrity")
    receipt = dict(scope="Static bytecode build; no CVXPY import or guest",
                   source_lock=LOCK, source_rev=REV, source_files=347,
                   patched_imports=changes, base=BASE, original_members=len(names),
                   new_members=len(package), compiler=sys.version.split()[0],
                   zlib=zlib.ZLIB_RUNTIME_VERSION, wasm_python_version="3.15.2",
                   sha256=sha(final.read_bytes()), bytes=final.stat().st_size)
    with (out/"cvxpy-bundle-result.json").open("x") as f:
        f.write(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    build(*map(Path, sys.argv[1:]))
