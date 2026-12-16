#!/usr/bin/env python3
"""Stage native LX inputs from immutable public artifacts, or audit only.

The explicit compile stage builds a workbench in a new directory. It may
run upstream CPython build probes, never an LX optimization guest. It does
not link a new compact HiGHS binary. Finish with rebuild_cold.py's separate
strict native and final byte gates. Never run this against an existing tree.
"""
import argparse
from hashlib import file_digest
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

UPSTREAM = "7fbabcec286837441dfa7a4ea160ee4bba7777b8"
UPSTREAM_TAR = "1bedf431c3c4e4a4219b5c1db6b075dec80a5ceebd076e4642f26adcbf999b19"
SUFFIX = ".cpython-315-wasm32-wasi.so"
HERE = Path(__file__).resolve().parent


def require(ok, why):
    if not ok:
        raise ValueError(why)


def sha(p):
    with p.open("rb") as f:
        return file_digest(f, "sha256").hexdigest()


def run(*args, cwd, env=None):
    subprocess.run(list(map(str, args)), cwd=cwd, env=env, check=True)


def extract_selected(archive, output, names):
    with tarfile.open(archive) as tar:
        entries = tar.getmembers()
        for tail, dest in names.items():
            matches = [x for x in entries if x.name.endswith(tail)]
            require(len(matches) == 1 and matches[0].isfile(), "unexpected tool archive content: " + tail)
            dest = output / dest
            dest.parent.mkdir(parents=True, exist_ok=True)
            with tar.extractfile(matches[0]) as src, dest.open("xb") as fp:
                shutil.copyfileobj(src, fp)
            dest.chmod(0o755)


def snapshot_upstream(source, destination):
    destination.mkdir()
    with tarfile.open(source, mode="r:gz") as tar:
        require(tar.pax_headers.get("comment") == UPSTREAM, "wrong upstream Git archive commit")
        members = []
        for f in tar:
            top, sep, tail = f.name.partition("/")
            if not sep or not tail:
                continue
            require(top.startswith("ClayGendron-wasi-python-"), "unexpected archive root")
            f.name = tail
            members.append(f)
        tar.extractall(destination, members=members, filter="data")


def compact_registry_and_objects(u, env):
    b = u / "build"
    p = b / "Python-3.15.2"
    w = p / "cross-build/wasm32-wasip1"
    tool = b / "tools/python/bin/python3"
    sdk = b / "tools/wasi-sdk-34.0-x86_64-linux/bin"
    link = b / "l1-scipy-link"
    mod = b / "l1-scipy-ode"
    mod.mkdir()
    archives = link / "archives"
    archives.mkdir(parents=True)
    for name in (HERE / "scipy-ode-modules.txt").read_text().splitlines():
        require(name.startswith("scipy/") and name.endswith(SUFFIX) and ".." not in name, "unsafe module path")
        for n in (name, name + ".deps"):
            dest = mod / n
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(b / "scipy-modules" / n, dest)
    collection = []
    deps = []
    numpy = b / "numpy-build"
    for so in sorted(numpy.rglob("*" + SUFFIX)):
        name = so.name.removesuffix(SUFFIX)
        if name.endswith("_tests") or name == "_simd":
            continue
        dest = archives / ("numpy_" + name + ".a")
        require(not dest.exists(), "duplicate NumPy archive")
        shutil.copyfile(so, dest)
        collection.append(str(dest))
        for token in Path(str(so) + ".deps").read_text().split():
            deps.append(str(numpy / token) if token[0] not in "/-" else token)
    for so in sorted(mod.rglob("*" + SUFFIX)):
        name = so.relative_to(mod).as_posix().removesuffix(SUFFIX).replace("/", "_")
        dest = archives / (name + ".a")
        require(not dest.exists(), "duplicate SciPy archive")
        shutil.copyfile(so, dest)
        collection.append(str(dest))
        deps.extend(Path(str(so) + ".deps").read_text().split())
    require(len(collection) == 55, "expected exactly 55 original extension archives")
    policy = link / "weak-allow-union.txt"
    policy.write_bytes((HERE / "l1-weak-duplicates-allowed.txt").read_bytes() +
                       (u / "recipes/weak-duplicates-allowed.txt").read_bytes())
    require(sha(policy) == "67c2536259dfe7321602bb3b081b89c39e3e275c5772c6afcee5928bc2851c3f",
            "wrong original weak-policy union")
    reg = link / "inittab.c"
    generator = u / "scripts/gen_inittab_l1_subset.py"
    shutil.copyfile(HERE / generator.name, generator)
    run(tool, generator, "--against", w / "Modules/config.c", reg,
        "numpy=" + str(numpy), "scipy=" + str(mod), cwd=u, env=env)
    require(sha(reg) == "cf12d9e7507dff93fb4ba66a4ce5fcb8c3158f2a4e135af8ecb6b8f4bee5f44b",
            "different donor inittab")
    shutil.copyfile(reg, p / "Modules/inittab.c")
    (p / "Modules/l1_numpy_bootstrap.c").write_text(
        '#include "Python.h"\nstatic struct PyModuleDef module = {\n'
        '    PyModuleDef_HEAD_INIT, "_l1_numpy_bootstrap", NULL, -1, NULL\n};\n'
        'PyMODINIT_FUNC PyInit__l1_numpy_bootstrap(void) {\n    return PyModule_Create(&module);\n}\n')
    libs = (sorted({v for v in deps if v.endswith(".a")}) + sorted({v for v in deps if v.startswith("-L")}) +
            sorted({v for v in deps if v.startswith("-l")}) +
            [str(b / "scipy-shims/libscipy_lapack_shims.a"), str(b / "numpy-shims/libnumpy_lapack_shims.a"),
             "-lwasi-emulated-mman", "-lc++", "-lc++abi", "-lunwind", "-lsetjmp", "-lc-printscan-long-double"])
    (w / "Modules/Setup.local").write_text(
        "*static*\n_l1_numpy_bootstrap l1_numpy_bootstrap.c inittab.c " + " ".join(collection + libs) +
        f"\nzlib zlibmodule.c -I{b / 'zlib-wasi/include'} {b / 'zlib-wasi/lib/libz.a'}\n")
    # Only compile the extra object targets, not python.wasm. Historical link
    # consumed the retained GetBuildInfo object built with 12:11:31 macros.
    stamps = {**env, "SOURCE_DATE_EPOCH": "1796991091"}
    run("make", "-j2", "Modules/config.o", "Modules/l1_numpy_bootstrap.o", "Modules/zlibmodule.o",
        cwd=w, env=stamps)
    run(sdk / "clang", "-c", "-fno-omit-frame-pointer", "-mno-omit-leaf-frame-pointer", "-fno-strict-overflow",
        "-Wsign-compare", "-Wunreachable-code", "-DNDEBUG", "-g", "-O3", "-Wall", "-std=c11",
        "-Wextra", "-Wno-unused-parameter", "-Wno-int-conversion", "-Wno-missing-field-initializers",
        "-Wstrict-prototypes", "-Werror=implicit-function-declaration", "-fvisibility=hidden",
        "-I../../Include/internal", "-I../../Include/internal/mimalloc", "-IObjects", "-IInclude",
        "-IPython", "-I.", "-I../../Include", "-DPy_BUILD_CORE", '-DGITVERSION=""', '-DGITTAG=""', '-DGITBRANCH=""',
        "-o", "Modules/getbuildinfo.o", "../../Modules/getbuildinfo.c", cwd=w, env=stamps)


def upstream_stage_env(build):
    """Use the pinned upstream build.sh environment when dispatching individual steps."""
    return {**os.environ, "LANG": "C", "LC_ALL": "C", "TZ": "UTC", "MAKEFLAGS": "-j3",
            "UV_OFFLINE": "1", "GIT_CEILING_DIRECTORIES": str(build),
            "SOURCE_DATE_EPOCH": "1767225600", "PYTHONHASHSEED": "0"}


def compile_workbench(archive, downloads, lx, root, lock):
    require(not any(x.isspace() for x in str(root)), "upstream Make recipes require a no-space build path")
    root.mkdir()
    u = root / "upstream-src"
    snapshot_upstream(archive, u)
    d = u / "downloads"
    d.mkdir(exist_ok=True)
    b = u / "build"
    (b / "logs").mkdir(parents=True)
    t = b / "tools"
    (t / "host-python").mkdir(parents=True)
    for name in lock:
        if name.startswith(("binaryen-", "wabt-")):
            continue
        shutil.copyfile(downloads / name, d / name)
    for name in [n for n in lock if n.startswith(("wasi-sdk-", "wasmtime-", "cpython-"))]:
        with tarfile.open(downloads / name) as package:
            package.extractall(t, filter="data")
    tool = t / "python/bin/python3"
    run(tool, "-I", "-B", "-c", "import sys; assert sys.version_info[:3] == (3,15,2)", cwd=u)
    for cmd in ("python", "python3", "python3.15"):
        path = t / "host-python" / cmd
        path.write_text(f'#!/bin/sh\nexec "{tool}" "$@"\n')
        path.chmod(0o755)
    for tool_cfg in (t / "wasi-sdk-34.0-x86_64-linux/bin").glob("clang*.cfg"):
        if tool_cfg.name not in ("clang.cfg", "clang++.cfg"):
            continue
        s = tool_cfg.read_text()
        if "-ffp-contract=off" not in s.splitlines():
            with tool_cfg.open("a") as fp:
                fp.write("\n-ffp-contract=off\n")
    wheels = [name for name in lock if name.endswith(".whl") and not name.startswith(("numpy-", "pybind11-"))]
    run("uv", "pip", "install", "--python", tool, "--target", t / "pylib", "--offline", "--no-index", "--no-deps",
        *[d / name for name in wheels], cwd=u)
    host_numpy = next(name for name in lock if name.startswith("numpy-") and name.endswith(".whl"))
    run("uv", "pip", "install", "--python", tool, "--target", t / "f2py-numpy", "--offline", "--no-index",
        "--no-deps", d / host_numpy, cwd=u)
    for name in ("l1-37_qhull.sh", "l1-38_openblas.sh"):
        shutil.copyfile(HERE / name, u / "scripts/steps" / name)
    env = upstream_stage_env(b)
    for step in ("20_cpython.sh", "30_zlib.sh", "l1-37_qhull.sh", "l1-38_openblas.sh", "40_numpy.sh", "57_scipy.sh"):
        run("sh", u / "scripts/steps" / step, cwd=u, env=env)
    compact_registry_and_objects(u, env)
    recover = lx / "docs/lx-offline/scipy-ode-bdf/recover_v38.py"
    require(sha(recover) == "24b41bd4c2c6a1295e109661ce453a14e600e663f4b755bc7dd992694d965446",
            "incorrect public ODE recipe")
    recovered = root / "public-ode"
    run(sys.executable, "-BI", recover, lx, recovered, cwd=u)
    shutil.copyfile(recovered / "ode.wasm", root / "l1-scipy-ode.metered.wasm")
    shutil.copyfile(recovered / "ode.zip.gz", root / "research-integrated-scipy-ode.zip.gz")
    extract_selected(downloads / "binaryen-version_133-x86_64-linux.tar.gz", root,
                     {"/bin/wasm-opt": "binaryen-native-133/wasm-opt"})
    extract_selected(downloads / "wabt-1.0.39-linux-x64.tar.gz", root,
                     {"/bin/" + f: "wabt-native/bin/" + f for f in
                      ("wasm-strip", "wasm2wat", "wat2wasm", "wasm-validate", "wasm-objdump")})
    shutil.copyfile(HERE / "meter-wat-anonymous.py", root / "meter-wat-anonymous.py")
    print("Cold native inputs staged. No compact HiGHS link or optimization guest has run.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--upstream-tar", type=Path, required=True)
    p.add_argument("--downloads", type=Path, required=True)
    p.add_argument("--public-lx", type=Path)
    p.add_argument("--compile-workbench", type=Path, metavar="FRESH_DIRECTORY")
    a = p.parse_args()
    lock = json.loads((HERE / "public-downloads.json").read_text())["archives"]
    require(sha(a.upstream_tar) == UPSTREAM_TAR, "incorrect immutable upstream source archive")
    missing = [name for name in lock if not (a.downloads / name).is_file()]
    for name, meta in lock.items():
        if name not in missing:
            require(sha(a.downloads / name) == meta["sha256"], "incorrect public input: " + name)
    print(f"Verified {len(lock) - len(missing)}/{len(lock)} public archived inputs.")
    if missing:
        raise SystemExit("Missing pinned downloads: " + ", ".join(missing))
    if a.compile_workbench:
        require(a.public_lx is not None, "cold ODE source checkout is required")
        compile_workbench(a.upstream_tar.resolve(), a.downloads.resolve(), a.public_lx.resolve(),
                          a.compile_workbench.resolve(), lock)


if __name__ == "__main__":
    main()
