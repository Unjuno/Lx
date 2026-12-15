"""Rebuild a pinned OSQP Python binding translation unit, optionally check its WASI syntax.

python osqp_syntax.py OSQP_PYTHON_ROOT OSQP_C_ROOT LX_BUILD_ROOT [--check]
Requires local pinned source trees and the recorded cross-build layout. No network.
Only the supplied SDK compiler is invoked, and only with --check. No link or solve.
"""
from hashlib import sha1, sha256
import json
from pathlib import Path
import re
import subprocess
import sys

RECEIPT = json.loads(Path(__file__).with_name("osqp-syntax.json").read_text())


def translation_unit(python_root, c_root):
    files = {}
    for name, pin in RECEIPT["source_blobs"].items():
        base = python_root if name == "src/bindings.cpp.in" else c_root
        raw = (base / name).read_bytes()
        if sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() != pin:
            raise ValueError(f"Git blob differs: {name}")
        files[Path(name).name] = raw.decode()
    enabled = {"OSQP_ALGEBRA_BUILTIN", "OSQP_CODEGEN", "OSQP_ENABLE_DERIVATIVES"}
    cfg = re.sub(r"^#cmakedefine (\w+).*",
                 lambda m: "#define " + m[1] if m[1] in enabled else "",
                 files["osqp_configure.h.in"], flags=re.M)
    if sha256(cfg.encode()).hexdigest() != RECEIPT["config_sha256"]:
        raise ValueError("configuration differs")
    files["osqp_configure.h"] = cfg

    def expand(name):
        def include(m):
            return f'\n#line 1 "{m[1]}"\n' + expand(m[1]) + '\n'
        return re.sub(r'^#\s*include "(osqp[\w.]+)"\s*$', include, files[name], flags=re.M)

    cpp = expand("bindings.cpp.in").replace("@OSQP_EXT_MODULE_NAME@", "ext_builtin")
    cpp += ("\nstatic_assert(sizeof(void*)==4);\nstatic_assert(sizeof(OSQPInt)==4);"
            "\nstatic_assert(sizeof(OSQPFloat)==8);\n")
    if sha256(cpp.encode()).hexdigest() != RECEIPT["cpp_sha256"]:
        raise ValueError("translation unit differs")
    return cpp


def verify_tools(root):
    for name, pin in RECEIPT["host_files"].items():
        if sha256((root / name).read_bytes()).hexdigest() != pin:
            raise ValueError(f"tool or header differs: {name}")


if __name__ == "__main__":
    if len(sys.argv) not in (4, 5) or (len(sys.argv) == 5 and sys.argv[4] != "--check"):
        sys.exit(__doc__)
    py, c, sdk = map(Path, sys.argv[1:4])
    unit = translation_unit(py, c)
    verify_tools(sdk)
    print("translation_unit_sha256", sha256(unit.encode()).hexdigest())
    if len(sys.argv) == 5:
        args = [
            "tools/wasi-sdk-34.0-x86_64-linux/bin/clang++", "--target=wasm32-wasip1",
            "-std=c++17", "-fsyntax-only", "-ferror-limit=5", "-fno-color-diagnostics",
            "-fwasm-exceptions", "-fexceptions", "-D_WASI_EMULATED_SIGNAL",
            "-D_WASI_EMULATED_GETPID", "-D_WASI_EMULATED_PROCESS_CLOCKS",
            "-I./scipy-tools/pybind11/pybind11/include", "-I./Python-3.15.2/Include",
            "-I./Python-3.15.2/cross-build/wasm32-wasip1", "-x", "c++", "-",
        ]
        subprocess.run(args, cwd=sdk, input=unit, text=True, check=True, timeout=45)
