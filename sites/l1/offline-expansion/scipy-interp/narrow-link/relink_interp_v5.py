#!/usr/bin/env python3
"""Rebuild only an offline narrow SciPy interpolation artifact; no guest runs."""
import argparse
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import zipfile

BASE_WASM = "f6da5d6dcc324afedfbcf126e800020cb57a52cab1ae7f645ef2e3aeff67dbbb"
BASE_ZIP_GZIP = "c622ee6fe715d95c58afef1e8a7126603395396cdc53f38614c69f50a1f752d8"
BASE_ZIP = "ecb7536bb21eaab4a11e80769e33ee4a91b891d0a6e666db33e51cfadb02f1db"
BASE_C = "cf12d9e7507dff93fb4ba66a4ce5fcb8c3158f2a4e135af8ecb6b8f4bee5f44b"
BASE_LOG = "1f2856864edf3d87cea744a2ed207b50205c828c101ae1ab1ea32e7dbb1dc040"
COMPILER = "061f88b9f4c48f3742434c2513d5038ab7fa4dc27abff5cb13b5eaedcb51d6ea"
MATH = "bc3624e157ba6656818d5f16c70efcd0c5414ffc8f354dce80aa76d639f9587f"
MODULES = {
    "scipy.interpolate._fitpack": ("798f0a73080ca45452a1761e44df70b145296346b170d455b500a8668acfff33", MATH),
    "scipy.interpolate._dierckx": ("a7ac0904dd2633a4d9290828259ba06571e585943a22ee21c6044b5f651cb553", "3f153fdf08ec853bb0584c3b8a8a8d385205aadfd67ffd9c2aa687d738da482d"),
    "scipy.interpolate._ppoly": ("78788be7d0d71b78c95139a9e964c73a7bbe3666cd8522cac1ab9554fa8d1836", MATH),
    "scipy.interpolate._interpnd": ("1534a9fc5fd7e1b918b927f98d94086ace9350431af3feba61a1266c35725d1b", MATH),
    "scipy.spatial._qhull": ("02a02bc1407a62f909f73bf1bb67437bdf5d73a12aa7810895322f02adeb5ef2", "5fe5a25592d4759892e7bc2cb80760f7f1ea51be150f82697ed57188f88d2b9c"),
}
STATIC = {
    "scipy-build/scipy/interpolate/lib__fitpack.a": "fb423b5180a57b5be6c15119127d1a377360e571733e11ce5ca50d1ac7350d6a",
    "scipy-build/scipy/interpolate/lib__fitpack.a.p/src___fitpack.cc.o": "28eb4799f2ae30fae3d6bd578ec20c2dfcb311e5fb3165e53c76a041f326649a",
    "plot-libs/lib/libqhull_r.a": "f782fbc8013b7bb736985eae763bca3883ae85aeb474d6f4c8cab7895af6b150",
    "scipy-build/scipy/libdummy_g77_abi_wrappers.a": "2ee0dd06f1476bab9c03249e4bb1596e1fbcd54f566b8e77a4fbee9ade357dbe",
    "openblas-wasi/lib/libopenblas.a": "81d7c1f41050e67a6751631d4052991e82eea64bd6771d0288a4edb5165bc234",
}
PYTHON = {
    "_bsplines.py": "b099333d1dc57d0d4ad5300c04cd2767350048cac2b9dee464e40ab469510caa",
    "_fitpack_impl.py": "2deabef1ab47a8e6a2be8ae41c8d6009678b11d352fef5d37ca5d385f13662d8",
    "_fitpack_py.py": "9de9741228c4ae7e7b39b73e3dcf739644a2f367f9af0dcf23c3ecf746af54d7",
    "_interpolate.py": "92c50167ae74ed52af3cca3f714f8c80a827c7ae016da357208d4c32faad52eb",
    "_polyint.py": "5219d30d9bac0c9bfd99d23b878fcf4859105ef7ebb893458564c2d517995cbe",
}
CAPS = ["-z", "stack-size=16777216", "-Wl,--stack-first",
        "-Wl,--initial-memory=41943040", "-fwasm-exceptions", "-Wl,--max-memory=100663296"]
SENTINEL = b"static int registered = 0;"
RELOCATE = b"from scipy.optimize import minimize_scalar"
SMOOTHING = b"\n    n = X.shape[1]\n\n    XtWX = compute_banded_symmetric_XT_W_Y(X, w, X)\n"

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def pinned(path, digest):
    value = path.read_bytes()
    require(sha(value) == digest, f"pin mismatch: {path.name}")
    return value

def once(data, old, new):
    require(data.count(old) == 1, f"missing or repeated before link: {old!r}")
    return data.replace(old, new, 1)

def write(path, body):
    with path.open("xb") as stream:
        stream.write(body)

def registrations(source):
    return re.findall(rb'\bPyImport_AppendInittab\("([^"]+)", ctx_(\d+)\);', source)

def extend_c(original):
    base = registrations(original)
    require([int(i) for _, i in base] == list(range(55)), "baseline registrations")
    require(original.endswith(b"}\n"), "registration final block")
    wrappers = []
    calls = []
    for index, name in enumerate(MODULES, start=55):
        symbol = ("PyInit_scipy_spatial__qhull" if name == "scipy.spatial._qhull"
                  else "PyInit_" + name.rsplit(".", 1)[1])
        require(symbol.encode() not in original and name.encode() not in original, "duplicate native registration")
        wrappers.append(f'extern PyObject *{symbol}(void);\nstatic PyObject *ctx_{index}(void)\n{{\n'
                        f'    const char *old = _PyImport_SwapPackageContext("{name}");\n'
                        f'    PyObject *m = {symbol}();\n    _PyImport_SwapPackageContext(old);\n    return m;\n}}\n\n')
        calls.append(f'    PyImport_AppendInittab("{name}", ctx_{index});\n')
    updated = once(original, SENTINEL, "".join(wrappers).encode() + SENTINEL)
    updated = updated[:-2] + "".join(calls).encode() + b"}\n"
    require(registrations(updated) == base + [(name.encode(), str(i).encode()) for i, name in enumerate(MODULES, 55)],
            "registration order changed")
    return updated

def no_guest_abi(blob):
    require(blob[:8] == b"\0asm\x01\0\0\0", "invalid WASM v1 header")
    b = memoryview(blob)

    def int_at(i, end):
        result = 0
        for s in range(0, 35, 7):
            require(i < end, "truncated ULEB32")
            n = b[i]
            i += 1
            result |= (n & 127) << s
            if n < 128:
                require(result < 2**32, "out-of-range ULEB32")
                return result, i
        raise ValueError("oversize ULEB32")

    def name_at(i, end):
        n, i = int_at(i, end)
        require(i + n <= end, "truncated name")
        return bytes(b[i:i+n]).decode("utf-8"), i+n

    i = 8
    used = set()
    imports, exports = [], []
    memory = []
    while i < len(b):
        section = b[i]
        n, start = int_at(i + 1, len(b))
        end = start + n
        require(end <= len(b), "truncated section")
        i = end
        if section not in {2, 5, 7}:
            continue
        require(section not in used, "duplicate ABI section")
        used.add(section)
        n, at = int_at(start, end)
        if section == 2:
            for _ in range(n):
                mod, at = name_at(at, end)
                fn, at = name_at(at, end)
                require(at < end and b[at] == 0 and mod == "wasi_snapshot_preview1", "new non-WASI function import")
                signature, at = int_at(at + 1, end)
                imports.append([mod, fn])
        elif section == 5:
            for _ in range(n):
                flags, at = int_at(at, end)
                require(flags == 1, "must be bounded, unshared wasm32 memory")
                minimum, at = int_at(at, end)
                maximum, at = int_at(at, end)
                memory.append([minimum, maximum])
        else:
            for _ in range(n):
                fn, at = name_at(at, end)
                require(at < end, "truncated export")
                kind = b[at]
                index, at = int_at(at + 1, end)
                exports.append([fn, kind])
        require(at == end, "unconsumed ABI section")
    require(used == {2, 5, 7} and memory == [[640, 1536]] and ["_start", 0] in exports, "wasm32 command ABI changed")
    return {"imports": imports, "memory_pages": memory[0], "exports": exports}

def commands(log, compiler, original_obj, cfile, ofile, wasm, extra):
    found = {}
    for line in log.decode().splitlines():
        if not line.startswith(str(compiler) + " ") or not re.search(r" -o (?:Modules/inittab\.o|python\.wasm)(?: |$)", line):
            continue
        args = shlex.split(line)
        if "-o" not in args:
            continue
        n = args.index("-o") + 1
        if args[n] in {"Modules/inittab.o", "python.wasm"}:
            require(args[n] not in found and args.count("-o") == 1, "ambiguous build log")
            found[args[n]] = args
    require(set(found) == {"Modules/inittab.o", "python.wasm"}, "missing prior compile/link commands")
    cc, ld = found["Modules/inittab.o"], found["python.wasm"]
    require(cc[cc.index("-c") + 1] == "../../Modules/inittab.c" and Path(ld[0]) == compiler
            and ld[1:7] == CAPS and ld.count(original_obj) == 1, "saved compiler flags changed")
    cc[cc.index("-c") + 1] = str(cfile)
    cc[cc.index("-o") + 1] = str(ofile)
    ld[ld.index("-o") + 1] = str(wasm)
    ld[ld.index(original_obj)] = str(ofile)
    anchors = [i for i, a in enumerate(ld) if a.endswith("/scipy_special_cython_special.a")]
    require(len(anchors) == 1 and set(extra).isdisjoint(ld), "extension order or baseline changed")
    n = anchors[0] + 1
    ld[n:n] = extra
    return cc, ld

def project_zip(base, zip_out, source_dir):
    extra = {
        "scipy/interpolate/__init__.py": (b'"""LX narrow SciPy profile: the upstream one-dimensional interp1d only."""\n'
                                          b'from ._interpolate import interp1d\n__all__ = ("interp1d",)\n'),
        "scipy/spatial/__init__.py": b'"""Namespace for the native Qhull dependency; no public spatial API here."""\n',
    }
    for name, expected in PYTHON.items():
        data = pinned(source_dir / name, expected)
        if name == "_bsplines.py":
            data = once(data, RELOCATE + b"\n", b"")
            data = once(data, SMOOTHING, b"\n    " + RELOCATE + b"\n" + SMOOTHING)
        compile(data, name, "exec")
        extra["scipy/interpolate/" + name] = data
    with zipfile.ZipFile(io.BytesIO(base)) as z:
        names = z.namelist()
        require(len(names) == 2011 and len(names) == len(set(names)), "unexpected or duplicate baseline entries")
        require(not any(n.startswith(("scipy/interpolate/", "scipy/spatial/")) for n in names), "collision")
        require(sha(z.read("scipy/version.py")) == "76c439fe556df030423da9c852b801dc7a59f7d1e9d285f995486674374c6c0b", "wrong SciPy version")
    write(zip_out, base)
    with zipfile.ZipFile(zip_out, "a") as z:
        for n, data in sorted(extra.items()):
            entry = zipfile.ZipInfo(n)
            entry.external_attr = 0o100644 << 16
            z.writestr(entry, data, zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(io.BytesIO(base)) as source, zipfile.ZipFile(zip_out) as candidate:
        require(candidate.namelist() == names + sorted(extra), "member list changed")
        require(all(source.read(n) == candidate.read(n) for n in names), "base member changed")
        require(all(candidate.read(n) == value for n, value in extra.items()), "projection mismatch")
    return {n: {"bytes": len(value), "sha256": sha(value)} for n, value in extra.items()}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive_root", type=Path)
    p.add_argument("output", type=Path)
    opts = p.parse_args()
    root, output = opts.archive_root.resolve(strict=True), opts.output.resolve()
    build = root / "upstream-src/build"
    cross = build / "Python-3.15.2/cross-build/wasm32-wasip1"
    require(build.is_dir() and cross.is_dir() and not output.is_relative_to(root), "isolate outputs outside archive")
    output.mkdir()
    compiler = build / "tools/wasi-sdk-34.0-x86_64-linux/bin/clang"
    pinned(compiler, COMPILER)
    base_wasm = pinned(build / "out/l1-scipy-command.wasm", BASE_WASM)
    original_c = pinned(build / "l1-scipy-link/inittab.c", BASE_C)
    log = pinned(build / "l1-scipy-link/build.log", BASE_LOG)
    base = gzip.decompress(pinned(root / "research-integrated-scipy-ode.zip.gz", BASE_ZIP_GZIP))
    require(sha(base) == BASE_ZIP, "uncompressed stdlib identity")
    for name, expected in STATIC.items():
        pinned(build / name, expected)
    ext = []
    for name, (expected, sidecar) in MODULES.items():
        dependency = build / "scipy-modules" / (name.replace(".", "/") + ".cpython-315-wasm32-wasi.so")
        require(pinned(dependency, expected).startswith(b"!<arch>\n"), "not a WASI static archive")
        pinned(Path(str(dependency) + ".deps"), sidecar)
        ext.append(str(dependency))
    ext.extend(str(build / n) for n in ("scipy-build/scipy/interpolate/lib__fitpack.a", "plot-libs/lib/libqhull_r.a"))
    base_abi = no_guest_abi(base_wasm)
    extension_c = extend_c(original_c)
    cfile, ofile, wasm, zpath = (output / n for n in ("inittab.c", "inittab.o", "candidate.wasm", "candidate-stdlib.zip"))
    write(cfile, extension_c)
    projected = project_zip(base, zpath, build / "scipy-install/scipy/interpolate")
    cc, ld = commands(log, compiler, "Modules/inittab.o", cfile, ofile, wasm, ext)
    child_env = {"PATH": os.environ["PATH"], "LC_ALL": "C", "TMPDIR": str(output)}
    for action, argv in [("cc", cc), ("ld", ld)]:
        child = subprocess.run(argv, cwd=cross, env=child_env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
        write(output / (action + ".log"), child.stdout + child.stderr)
        require(child.returncode == 0 and not child.stderr.strip() and not child.stdout.strip(),
                f"{action} failed or warned; inspect {action}.log")
    candidate = wasm.read_bytes()
    candidate_abi = no_guest_abi(candidate)
    require(base_abi == candidate_abi, "public ABI imports/exports/memory changed")
    require(all(name.encode() + b"\0" in candidate for name in MODULES), "missing built-in strings")
    require(sha((build / "l1-scipy-link/inittab.c").read_bytes()) == BASE_C
            and sha((build / "out/l1-scipy-command.wasm").read_bytes()) == BASE_WASM, "shared archive mutated")
    evidence = {
        "status": "static_link_only_guest_not_started",
        "scope": "SciPy 1.18.1 / narrow upstream interp1d; smoothing not provided",
        "original_inputs_replayed": 0,
        "base": {"command_wasm_sha256": BASE_WASM, "stdlib_sha256": BASE_ZIP, "stdlib_unchanged_members": 2011},
        "additions": {"native": MODULES, "retained_builtin_count": 55, "added_builtin_count": 5,
                      "python": projected, "static_archives": STATIC},
        "abi": candidate_abi,
        "output": {q.name: {"bytes": q.stat().st_size, "sha256": sha(q.read_bytes())} for q in (cfile, wasm, zpath)},
    }
    write(output / "evidence.json", json.dumps(evidence, indent=2, sort_keys=True).encode() + b"\n")
    print(json.dumps({"status": evidence["status"], "output": evidence["output"]}, sort_keys=True))

if __name__ == "__main__":
    main()

