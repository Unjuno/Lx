"""Stage an isolated CPython/WASI + upstream OSQP binding candidate; no guest launch.

python link_python.py OSQP_PYTHON_ROOT OSQP_BUILD LX_BUILD_ROOT OUT [--link]
OSQP_BUILD is the output of build_solver.py. LX_BUILD_ROOT must have
the recorded Sparse cross-link objects and donor toolchain. No network.
"""
import hashlib
import json
import shlex
import subprocess
import sys
from pathlib import Path

from osqp_syntax import translation_unit, verify_tools

RECIPE = "ed21e20d72e93d0bc0064d39c61932a00f34d604ccfedf7c25b53474a884fc79"
OBJECTS = "75fcadb63eb921db03b4ff239f566f34072e08b94dfe2a39d3d881f787f0488e"
TABLE = "cf12d9e7507dff93fb4ba66a4ce5fcb8c3158f2a4e135af8ecb6b8f4bee5f44b"
OSQP = "d872c46f12992ff77f15f2eff478647526a217e28b5b0b938b07aef3ac697c3c"
LINKER = "ec1daef61bc84256bf7c4a8491b3ea9abcc7163d9aaf6aa8e8bc6faa18f99043"
SDK = "tools/wasi-sdk-34.0-x86_64-linux/bin"
CROSS = "Python-3.15.2/cross-build/wasm32-wasip1"

REGISTER = """
extern PyObject *PyInit_ext_builtin(void);
static PyObject *ctx_osqp_builtin(void)
{
    const char *old = _PyImport_SwapPackageContext("osqp.ext_builtin");
    PyObject *module = PyInit_ext_builtin();
    _PyImport_SwapPackageContext(old);
    return module;
}
__attribute__((constructor)) static void register_osqp_builtin(void)
{
    if (PyImport_AppendInittab("osqp.ext_builtin", ctx_osqp_builtin) < 0)
        abort();
}
"""


def sha(data):
    return hashlib.sha256(data).hexdigest()


def resolve_recipe(root):
    # Never pass shell text from a log to a shell. Require the exact normalized
    # argument vector and exact objects before launching any tool.
    log = (root / "l1-scipy-link/build.log").read_text()
    line = [l for l in log.splitlines() if " -o python.wasm " in l][-1]
    clang = "/" + SDK + "/clang"
    prefix, sep, _ = line.partition(clang)
    if not sep or not prefix.startswith("/"):
        raise ValueError("missing original toolchain path")
    args = shlex.split(line.replace(prefix, "$ROOT"))
    if sha(json.dumps(args, separators=(",", ":")).encode()) != RECIPE:
        raise ValueError("unexpected Sparse link recipe")
    check = hashlib.sha256()
    count = 0
    for value in args:
        if value.endswith((".o", ".a")) and value != "Modules/inittab.o":
            body = (root / CROSS / value.replace("$ROOT", str(root))).read_bytes()
            check.update(value.encode() + b"\0" + hashlib.sha256(body).digest())
            count += 1
    if count != 312 or check.hexdigest() != OBJECTS:
        raise ValueError("Sparse input objects differ")
    return [v.replace("$ROOT", str(root)) for v in args]


def main(source, solver, root, out, link):
    verify_tools(root)
    if sha((root / SDK / "wasm-ld").read_bytes()) != LINKER:
        raise ValueError("linker differs")
    archive = solver / "libosqp-qdldl.a"
    if sha(archive.read_bytes()) != OSQP:
        raise ValueError("C archive differs")
    table = (root / "l1-scipy-link/inittab.c").read_bytes()
    if sha(table) != TABLE:
        raise ValueError("wrong inittab")
    table += REGISTER.encode()
    cpp = translation_unit(source, solver / "osqp").encode()
    args = resolve_recipe(root)
    stamp = dict(recipe_sha256=RECIPE, inputs_sha256=OBJECTS, archive_sha256=OSQP,
                 binding_sha256=sha(cpp), table_sha256=sha(table))
    print(json.dumps(stamp), flush=True)
    if not link:
        return
    out.mkdir(exist_ok=False)
    (out / "binding.cpp").write_bytes(cpp)
    (out / "register.c").write_bytes(table)
    flags = ["--target=wasm32-wasip1", "-Oz", "-DNDEBUG", "-ffunction-sections",
             "-fdata-sections", "-fvisibility=hidden", "-fno-color-diagnostics",
             "-fwasm-exceptions", "-D_WASI_EMULATED_SIGNAL", "-D_WASI_EMULATED_GETPID",
             "-D_WASI_EMULATED_PROCESS_CLOCKS", "-I" + str(root / "Python-3.15.2/Include"),
             "-I" + str(root / CROSS)]
    cxx = [root / SDK / "clang++", *flags, "-std=c++17", "-fexceptions",
           "-I" + str(root / "scipy-tools/pybind11/pybind11/include"),
           "-c", "binding.cpp", "-o", "binding.o"]
    cc = [root / SDK / "clang", *flags, "-std=c11", "-c", "register.c", "-o", "register.o"]
    target = out / "python-osqp.wasm"
    args[args.index("python.wasm")] = str(target)
    idx = args.index("Modules/inittab.o")
    args[idx:idx+1] = [str(out / "register.o"), str(out / "binding.o"), str(archive)]
    args += ["-Wl,--strip-all", "-Wl,--threads=1"]
    for name, argv, cwd in [("binding", cxx, out), ("registration", cc, out),
                            ("link", args, root / CROSS)]:
        proc = subprocess.run(argv, cwd=cwd, capture_output=True, timeout=120)
        stamp[name] = dict(exit_code=proc.returncode,
                           stderr_bytes=len(proc.stderr), stdout_bytes=len(proc.stdout))
        if proc.returncode:
            (out / (name + ".stderr")).write_bytes(proc.stderr)
            print(proc.stderr[:1500].decode(errors="replace"), file=sys.stderr)
            break
    else:
        bitcode = target.read_bytes()
        stamp["module_sha256"] = sha(bitcode)
        stamp["module_bytes"] = len(bitcode)
    payload = json.dumps(stamp, indent=2) + "\n"
    (out / "python-link-result.json").write_text(payload)
    print(payload)
    if "module_sha256" not in stamp:
        sys.exit(1)


if __name__ == "__main__":
    if len(sys.argv) not in (5, 6) or (len(sys.argv) == 6 and sys.argv[5] != "--link"):
        sys.exit(__doc__)
    main(*(Path(x).resolve() for x in sys.argv[1:5]), len(sys.argv) == 6)
