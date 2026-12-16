"""Reconstruct and meter five or eight official scikit-learn 1.6.1 native helpers.

Default: verify inputs only. --build requires a fresh output directory.
No guest is launched. Uses the repository's existing link and metering helpers.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
SUPPORT = {
    "link_python.py": "818d4f0351503adda3e069b088c692325ad45af07f4cb65ebf0b744edab0dbc4",
    "meter_python.py": "9adb08a6f7ae981b5aaa57485e7b11148f1dd3941ac217614a33676cd2f30d2e",
    "run_python.py": "0dd08a2e1b4cc6267fa0357813c66e61889339a25a2025f60a78752970820d90",
    "run_solver.py": "75a7a17e6471a915cf4332d585616bef8c895dbc6fda713fe3a39594eaa7181a",
    "osqp_syntax.py": "19c29965aba2bb4b2203e6652f3974d07c13f834e69ddcc7358618ee5a19256a",
    "osqp-syntax.json": "06568b3f869283fc575dec1de0f51ff1154b4feebd9e9e7fc964bcd478207e45"
}
HISTORICAL = {
    "_check_build.o": "f48bed8d78777984e9efe83d6c847c47f73bd12f518180a477343bc5f5341ad7",
    "_isfinite.o": "f08a4b9d38220631d4155b1c49dcb25cea9e7eb44a837650b2c92b09e6ff309a",
    "sparsefuncs_fast.o": "e9074ed2c0cc1d645446526887011ec111afea8439bcb5a0a608f25456de51bd",
    "murmurhash.o": "e98e8ce992db13c5eaffc360dd15f34f420285920f94d916ade8493d50e0d200",
    "MurmurHash3.o": "a1aebe5f584e96bd42e56640e9ffd3ddafbf7c928de3de959a8938ae3b515463",
    "_openmp_helpers.o": "c4a1e66ee87d1ff5ac7b88df524c93e650c279ce935c3c52b5a5973870846081"
}
MODULES = {
    "_check_build": "sklearn.__check_build._check_build",
    "_isfinite": "sklearn.utils._isfinite",
    "sparsefuncs_fast": "sklearn.utils.sparsefuncs_fast",
    "murmurhash": "sklearn.utils.murmurhash",
    "_openmp_helpers": "sklearn.utils._openmp_helpers",
}
LLOYD = {
    "_cython_blas": "sklearn.utils._cython_blas",
    "_k_means_common": "sklearn.cluster._k_means_common",
    "_k_means_lloyd": "sklearn.cluster._k_means_lloyd",
}
KMEANS_PINS = "8dbd62523bf6dfeea4d4d7300b9bc19bcc24a3dae82029de8916430d6855e448"
BLAS_PXD = "9474f9b84246a25a446892917b9bd90b90cd2e8c5f4e1fa364381bcbfbaeab2a"
TOOLS = {
    "tools/python/bin/python3": "92cd46cc9c4f7622a8501cf8e0282f5dd384edf3f8111239449e0bd95b8c6849",
    "tools/pylib/bin/cython": "09d37cb29938c46953c2f2c86d4d03520f83a90bf8cc7dc79ebb62bbe31ec0eb",
    "tools/pylib/Cython/Compiler/Main.py": "d23ce6b6add77741f3ca2503c589e1b1a92a17644cc0071edad4993755df2b57",
    "tools/pylib/Cython/Includes/libc/math.pxd": "1f2d1ec2ae17c36b163efae891badba47c3aafa6b3c7c0b59d1b0d5adb8c854b",
    "tools/pylib/Cython/Includes/libc/stdint.pxd": "a87257ce9582adbbc95926876192f6ed524fba942b793665f551a3d2380b7515",
    "Python-3.15.2/cross-build/wasm32-wasip1/libpython3.15.a": "951f3346912a5c3cf5b46e6671a9ee36818c84435742f54088e6405327cba475",
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check(path, expected):
    if digest(path) != expected:
        raise ValueError(f"pin mismatch: {path}")


def save(path, data):
    with path.open("x") as f:
        json.dump(data, f, indent=2)
        f.write("\n")


def invoke(argv, cwd, env=None):
    proc = subprocess.run(argv, cwd=cwd, env=env, capture_output=True, timeout=180)
    if proc.returncode:
        raise RuntimeError(f"{Path(argv[0]).name} exited {proc.returncode}: "
                           + proc.stderr.decode(errors="replace")[-1200:])
    return proc.stdout


def table_extension(modules):
    fragments, register = [], []
    for name, dotted in modules.items():
        fragments.append(f"""
extern PyObject *PyInit_{name}(void);
static PyObject *ctx_{name}(void) {{
    const char *old = _PyImport_SwapPackageContext("{dotted}");
    PyObject *module = PyInit_{name}();
    _PyImport_SwapPackageContext(old);
    return module;
}}
""")
        register.append(f'    if (PyImport_AppendInittab("{dotted}", ctx_{name}) < 0) __builtin_trap();')
    return ("".join(fragments) + "__attribute__((constructor)) static void register_sklearn(void) {\n"
            + "\n".join(register) + "\n}\n").encode()


def objects(root, source, out, sdk, cross, pins, modules):
    # Use an isolated copy of the pinned build inputs. No untracked Cython includes.
    tree = out / "inputs"
    for name in pins:
        if name.endswith((".pyx", ".pxd", ".cpp", ".h")):
            target = tree / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source / name, target)
    if "_cython_blas" in modules:
        # Use the real LP64 Cython interface from this exact SciPy WASI build.
        dest = tree / "scipy/linalg/cython_blas.pxd"
        dest.parent.mkdir(parents=True)
        shutil.copyfile(root / "scipy-build/scipy/linalg/cython_blas.pxd", dest)
        check(dest, BLAS_PXD)
    utils = tree / "sklearn/utils"
    cc = [sdk / "clang", "--target=wasm32-wasip1", "-Oz", "-g0",
          "-I" + str(cross), "-I" + str(root / "Python-3.15.2/Include")]
    py = root / "tools/python/bin/python3"
    cython = root / "tools/pylib/bin/cython"
    env = dict(os.environ, PYTHONPATH=str(root / "tools/pylib"), PYTHONDONTWRITEBYTECODE="1")
    if invoke([py, "-B", "-c", "import Cython; print(Cython.__version__)"], out, env).strip() != b"3.3.0":
        raise ValueError("wrong Cython")
    directives = ["-X", "boundscheck=False", "-X", "wraparound=False",
                  "-X", "initializedcheck=False", "-X", "nonecheck=False",
                  "-X", "cdivision=True", "-X", "profile=False"]
    for name, dotted in modules.items():
        src = tree / (dotted.replace(".", "/") + ".pyx")
        opts = [] if name == "_check_build" else directives
        flags = []
        if name == "_openmp_helpers" or name in LLOYD:
            flags += ["-fno-openmp", "-U_OPENMP"]
        if name in LLOYD:
            flags += ["-ffp-contract=off"]
        if name == "murmurhash":
            flags += ["-I" + str(utils)]
        invoke([py, "-B", cython, "--module-name", dotted, "-I", tree,
                "-3", *opts, "-o", name + ".c", src], out, env)
        invoke([*cc, *flags, "-c", name + ".c", "-o", name + ".o"], out)
        defined = invoke([sdk / "llvm-nm", "--defined-only", name + ".o"], out)
        if not any(line.split()[-2:] == [b"T", b"PyInit_" + name.encode()]
                   for line in defined.splitlines()):
            raise ValueError("missing PyInit_" + name)
    invoke([sdk / "clang++", "--target=wasm32-wasip1", "-Oz", "-g0",
            "-c", utils / "src/MurmurHash3.cpp", "-o", "MurmurHash3.o"], out)
    undefined = invoke([sdk / "llvm-nm", "-u", "murmurhash.o"], out).split()
    defined = invoke([sdk / "llvm-nm", "--defined-only", "MurmurHash3.o"], out).split()
    if b"MurmurHash3_x86_32" not in undefined or b"MurmurHash3_x86_32" not in defined:
        raise ValueError("MurmurHash3 provider mismatch")
    if any(s.startswith((b"omp_", b"__kmpc_", b"GOMP_")) for s in
           invoke([sdk / "llvm-nm", "-u", "_openmp_helpers.o"], out).split()):
        raise ValueError("OpenMP symbols in serial build")
    extras = [name + ".o" for name in LLOYD if name in modules]
    for name in extras:
        symbols = invoke([sdk / "llvm-nm", "-u", name], out).split()
        if any(s.startswith((b"omp_", b"__kmpc_", b"GOMP_")) for s in symbols):
            raise ValueError("unresolved OpenMP symbol in " + name)
    for name in [*HISTORICAL, *extras]:
        if (out / name).read_bytes()[:4] != b"\0asm":
            raise ValueError("non-WASM native helper")
    return {name: digest(out / name) for name in [*HISTORICAL, *extras]}


def instrument(compact, metered, wabt, meter):
    # Stream the disassembly rather than retaining two large text files.
    with tempfile.TemporaryDirectory(dir=compact.parent) as temp:
        wat = Path(temp) / "metered.wat"
        with subprocess.Popen([wabt / "wasm2wat", "--enable-all", compact],
                              stdout=subprocess.PIPE) as child, wat.open("xb") as file:
            try:
                counts = meter(child.stdout, file)
                if child.wait(timeout=180):
                    raise ValueError("wasm2wat failed")
            finally:
                if child.poll() is None:
                    child.kill()
        invoke([wabt / "wat2wasm", "--enable-all", wat, "-o", metered], compact.parent)
    invoke([wabt / "wasm-validate", "--enable-all", metered], compact.parent)
    return counts


def main(args):
    support, root, source, wabt, out = [p.resolve() for p in
        (args.support, args.root, args.source, args.wabt, args.out)]
    for name, pin in SUPPORT.items():
        check(support / name, pin)
    sys.path.insert(0, str(support))
    from link_python import SDK, CROSS, LINKER, TABLE, verify_tools, resolve_recipe
    from meter_python import WABT, meter
    from run_python import inspect
    sdk, cross = root / SDK, root / CROSS
    verify_tools(root)
    for name, pin in TOOLS.items():
        check(root / name, pin)
    check(sdk / "clang", "061f88b9f4c48f3742434c2513d5038ab7fa4dc27abff5cb13b5eaedcb51d6ea")
    check(sdk / "llvm-nm", "54cfa94e7cbf1e4c13b7be58c4df63c7d1981f69898187f9e289e44ce8f135f0")
    check(sdk / "wasm-ld", LINKER)
    for name, pin in WABT.items():
        check(wabt / name, pin)
    manifest = HERE / "upstream-pins.json"
    check(manifest, "2457cb12424c6fc147488ab9f91157874545ec609a0aecf1422547b83b709fe9")
    pins = json.loads(manifest.read_text())
    modules = dict(MODULES)
    if args.lloyd:
        extra = HERE / "kmeans-pins.json"
        check(extra, KMEANS_PINS)
        check(root / "scipy-build/scipy/linalg/cython_blas.pxd", BLAS_PXD)
        pins.update(json.loads(extra.read_text()))
        modules.update(LLOYD)
    for path, pin in pins.items():
        check(source / path, pin["sha256"])
    table = root / "l1-scipy-link/inittab.c"
    check(table, TABLE)
    link = resolve_recipe(root)
    stamp = dict(scope="sklearn_161_five_helpers", guest_count=0, hosted=False,
                 source_count=len(pins), manifest_sha256=digest(manifest),
                 recipe_inputs=312, builder_sha256=digest(Path(__file__)))
    if args.lloyd:
        stamp.update(scope="sklearn_161_gaussian_nb_and_lloyd", modules=list(modules.values()),
                     kmeans_manifest_sha256=KMEANS_PINS, scipy_blas_pxd_sha256=BLAS_PXD)
    if not args.build:
        print(json.dumps(dict(stamp, stage="inputs_only")))
        return
    if shutil.disk_usage(out.parent).free < 800 * 1024**2:
        raise ValueError("less than 800 MiB free for the metering stage")
    out.mkdir()
    save(out / "started.json", stamp)
    start = time.monotonic()
    try:
        compiled = objects(root, source, out, sdk, cross, pins, modules)
        stamp.update(objects=compiled, historical_matches={
            n: compiled[n] == pin for n, pin in HISTORICAL.items()})
        save(out / "objects.json", stamp)
        (out / "register.c").write_bytes(table.read_bytes() + table_extension(modules))
        invoke([sdk / "clang", "--target=wasm32-wasip1", "-Oz",
                "-I" + str(root / "Python-3.15.2/Include"), "-I" + str(cross),
                "-c", "register.c", "-o", "register.o"], out)
        compact, metered = out / "compact.wasm", out / "metered.wasm"
        link[link.index("python.wasm")] = str(compact)
        i = link.index("Modules/inittab.o")
        link[i:i+1] = [out / "register.o"] + [out / name for name in compiled]
        invoke([*link, "-Wl,--strip-all", "-Wl,--threads=1", "-Wl,--compress-relocations"], cross)
        stamp["compact_sha256"] = digest(compact)
        stamp["functions"], stamp["loops"] = instrument(compact, metered, wabt, meter)
        raw = metered.read_bytes()
        abi = inspect(raw)
        exports = [(name, kind) for name, kind, _ in abi["exports"]]
        stamp.update(metered_bytes=len(raw), metered_sha256=digest(metered), memory=abi["memory"])
        if len(raw) >= 32 * 1024**2 or abi["memory"] != [640, 1536]:
            raise ValueError("WASM resource limits")
        if exports != [("memory", 2), ("_start", 0), ("__l1_remaining", 3)]:
            raise ValueError("WASM ABI mismatch")
        if any(mod != "wasi_snapshot_preview1" for mod, _, _ in abi["imports"]):
            raise ValueError("unexpected import namespace")
        stamp["status"] = "PASS"
    except Exception as error:
        stamp.update(status="FAIL", reason=str(error)[:1600])
        raise
    finally:
        stamp["elapsed_s"] = round(time.monotonic() - start, 3)
        save(out / "link-result.json", stamp)
        print(json.dumps(stamp))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "source", "wabt", "out"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--support", type=Path, default=HERE.parent / "cvxpy-osqp")
    parser.add_argument("--lloyd", action="store_true",
                        help="also include scikit-learn's original Cython BLAS, common and Lloyd kernels")
    parser.add_argument("--build", action="store_true")
    main(parser.parse_args())
