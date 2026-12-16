"""Link a separate, metered LX forest command. Default = pin checks only.

Uses *unmodified* scikit-learn 1.6.1 tree kernels, plus the optional original
SHAP 0.47.2 C extension. No old 1.9.1 objects and no Linux guest.
"""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import sys
import time

HERE = Path(__file__).resolve().parent
HELPERS = "649d56ad7574d6d33939e9ee212b4582a5590522124f40c19d980e34b6e895a4"
FOREST = "8100b743fb956e68eb62f3566eea553ccc744e1d88adae5cf2be61b09dd53446"
EXTRA = "4623d42bf6493d896d048316d584a1776e2c3f33e654da646f32acc13ea5442c"
BASE = "2457cb12424c6fc147488ab9f91157874545ec609a0aecf1422547b83b709fe9"
NUMPY = "numpy-install/usr/local/lib/python3.15/site-packages/numpy"
DECLS = {
    "numpy/__init__.cython-30.pxd": (NUMPY + "/__init__.cython-30.pxd",
        "5ebeacf05054237c65c891ad5ba4ad63c700f77281f619adb18e363a50adea8b"),
    "numpy/__init__.pxd": (NUMPY + "/__init__.pxd",
        "d1eb7b2564edcd634940165b1adddf59c04059e237ea6d8f5f68ed63768a1117"),
    "scipy/special/cython_special.pxd": ("scipy-build/scipy/special/cython_special.pxd",
        "52b4dd4081acfb63bac4aca545593cbf2bcb33912bc5987410d851735909a0ac"),
}
NP_HEADERS = "a1805a622d688017d72c9643db0773904ac9d61cc1c47ec85b691c20763471c3"
SHARED = "55af314e3cb96c51665246031c05f65a655ee284042ce590cc5fd8f960ebe41c"

if sha256((HERE / "build_helpers.py").read_bytes()).hexdigest() != HELPERS:
    raise ValueError("different shared builder")
sys.path.insert(0, str(HERE))
from build_helpers import (SUPPORT, TOOLS, MODULES, check, digest, invoke, save,
                           table_extension, instrument)


def inputs(root, source, forest):
    files = {}
    for path, pin, folder in [("upstream-pins.json", BASE, source),
                              ("forest-pins.json", FOREST, forest),
                              ("forest-native-pins.json", EXTRA, forest)]:
        check(HERE / path, pin)
        for name, item in json.loads((HERE / path).read_bytes()).items():
            check(folder / name, item["sha256"])
            if name in files:
                check(files[name], item["sha256"])
            files[name] = folder / name
    for name, (path, pin) in DECLS.items():
        check(root / path, pin)
        files[name] = root / path
    includes = root / NUMPY / "_core/include"
    headers = sorted(f for f in includes.rglob("*") if f.is_file())
    h = sha256(b"".join(f.relative_to(includes).as_posix().encode() + b"\0" +
                        sha256(f.read_bytes()).digest() for f in headers))
    if len(headers) != 29 or h.hexdigest() != NP_HEADERS:
        raise ValueError("wrong NumPy headers")
    check(root / "l1-scipy-link/archives/scipy__cyutility.a", SHARED)
    return files, includes


def compile_objects(root, files, includes, sdk, cross, out, modules):
    src = out / "inputs"
    for key, item in files.items():
        if key.endswith((".pyx", ".pxd", ".cpp", ".cc", ".h")):
            target = src / key
            target.parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(item, target)
            check(target, digest(item))
    py = root / "tools/python/bin/python3"
    cython = root / "tools/pylib/bin/cython"
    env = dict(os.environ, PYTHONPATH=str(root / "tools/pylib"), PYTHONDONTWRITEBYTECODE="1")
    if invoke([py, "-B", "-c", "import Cython; print(Cython.__version__)"], out, env).strip() != b"3.3.0":
        raise ValueError("wrong Cython")
    base = ["--target=wasm32-wasip1", "-Oz", "-g0", "-fno-openmp", "-U_OPENMP",
            "-ffunction-sections", "-fdata-sections", "-ffp-contract=off", "-DNDEBUG",
            "-ffile-prefix-map=" + str(root) + "=/wasi-python-build",
            "-ffile-prefix-map=" + str(out) + "=/lx-forest",
            "-D_WASI_EMULATED_SIGNAL", "-D_WASI_EMULATED_PROCESS_CLOCKS",
            "-D_WASI_EMULATED_GETPID", "-DNPY_NO_SIGNAL",
            "-I" + str(cross), "-I" + str(root / "Python-3.15.2/Include"),
            "-I" + str(includes), "-I" + str(src / "sklearn/utils")]
    cpp = ["-std=c++17", "-fwasm-exceptions", "-mllvm", "-wasm-use-legacy-eh=false", "-fexceptions"]
    common = ["-X", "boundscheck=False", "-X", "wraparound=False",
              "-X", "initializedcheck=False", "-X", "nonecheck=False",
              "-X", "cdivision=True", "-X", "profile=False"]
    outputs = {}
    for name, dotted in modules.items():
        is_cpp = name in ("_tree", "_cext")
        compiler = sdk / ("clang++" if is_cpp else "clang")
        flags = cpp.copy() if is_cpp else []
        if name == "_cext":
            source = src / "shap/cext/_cext.cc"
        else:
            source = name + (".cpp" if is_cpp else ".c")
            pyx = src / (dotted.replace(".", "/") + ".pyx")
            opts = ["--cplus"] if is_cpp else []
            if name != "_check_build":
                opts.extend(common)
            # Reuse the already linked Cython 3.3.0 memoryview utility.
            if name not in ("_check_build", "_openmp_helpers"):
                opts.append("--shared=scipy._cyutility")
            invoke([py, "-B", cython, "-3", "--no-docstrings", "--module-name", dotted,
                    "-I", src, *opts, "-o", source, pyx], out, env)
        # CPython itself already owns PyInit__random.
        if name == "sklearn_utils__random":
            flags.append("-DPyInit__random=PyInit_sklearn_utils__random")
        obj = name + ".o"
        invoke([compiler, *base, *flags, "-c", source, "-o", obj], out)
        symbols = invoke([sdk / "llvm-nm", "--defined-only", obj], out)
        if not any(line.split()[-2:] == [b"T", b"PyInit_" + name.encode()]
                   for line in symbols.splitlines()):
            raise ValueError("missing PyInit_" + name)
        if any(s.startswith((b"omp_", b"__kmpc_", b"GOMP_")) for s in
               invoke([sdk / "llvm-nm", "-u", obj], out).split()):
            raise ValueError("OpenMP in serial forest")
        outputs[obj] = digest(out / obj)
    invoke([sdk / "clang++", *base, "-c", src / "sklearn/utils/src/MurmurHash3.cpp",
            "-o", "MurmurHash3.o"], out)
    outputs["MurmurHash3.o"] = digest(out / "MurmurHash3.o")
    return outputs


def main(args):
    support, root, source, forest, wabt, out = [p.resolve() for p in
        (args.support, args.root, args.source, args.forest, args.wabt, args.out)]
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
    files, includes = inputs(root, source, forest)
    modules = {**MODULES, "sklearn_utils__random": "sklearn.utils._random",
               "_quad_tree": "sklearn.neighbors._quad_tree",
               **{n: "sklearn.tree." + n for n in
                  ("_utils", "_criterion", "_partitioner", "_splitter", "_tree")}}
    if args.shap_kernel:
        modules["_cext"] = "shap._cext"
    table = root / "l1-scipy-link/inittab.c"
    check(table, TABLE)
    link = resolve_recipe(root)
    stamp = dict(scope="sklearn_161_forest", guest_count=0, hosted=False,
                 source_count=len(files), manifest_sha256=BASE, modules=list(modules.values()),
                 forest_sha256=FOREST, native_sha256=EXTRA, numpy_headers_sha256=NP_HEADERS,
                 cython_utility_sha256=SHARED, helper_sha256=HELPERS, recipe_inputs=312,
                 builder_sha256=digest(Path(__file__)), shap_kernel=args.shap_kernel)
    if not args.build:
        print(json.dumps(dict(stamp, stage="inputs_only")))
        return
    if shutil.disk_usage(out.parent).free < 800 * 1024**2:
        raise ValueError("less than 800 MiB free for the metering stage")
    out.mkdir()
    save(out / "started.json", stamp)
    start = time.monotonic()
    try:
        compiled = compile_objects(root, files, includes, sdk, cross, out, modules)
        stamp.update(objects=compiled)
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
    for name in ("root", "source", "forest", "wabt", "out"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--support", type=Path, default=HERE.parent / "cvxpy-osqp")
    parser.add_argument("--shap-kernel", action="store_true",
                        help="also link SHAP 0.47.2's unmodified CPU kernel (not the Python API)")
    parser.add_argument("--build", action="store_true")
    main(parser.parse_args())
