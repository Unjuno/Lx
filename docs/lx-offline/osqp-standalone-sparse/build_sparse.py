"""Serial standalone OSQP+QDLDL wasm32 build. No downloads, guest execution or fallback.

python build_solver.py SOURCE_ROOT WASI_SDK_ROOT OUTPUT_DIR [--build]
SOURCE_ROOT has osqp/ (236713ce9a56c182ac3230d52108f952afce1523) and
qdldl/ (138fdac58b9cd1c4137ff1b99152c8108a6cff5b) source checkouts.
A supplied local source snapshot JSON may be used in place of SOURCE_ROOT.
"""
from hashlib import sha256
from pathlib import Path
import json
import re
import subprocess
import sys
import time

SOURCE_SHA = "1439287c8396c3ca3dc34f7d0bc39516aef4f59b4a569ce434955ffd7ebb9fc6"
FIXTURE_SHA = "84ad9982199b6b31b96cff62df9a18cba8bd70366f6e069f784af25f33cad1e8"
TOOLS = {
    "clang": "061f88b9f4c48f3742434c2513d5038ab7fa4dc27abff5cb13b5eaedcb51d6ea",
    "wasm-ld": "ec1daef61bc84256bf7c4a8491b3ea9abcc7163d9aaf6aa8e8bc6faa18f99043",
    "llvm-ar": "aff24388a6589b45837cff1b50c7efaa203efa0e5f1e5f679b70b2d8feded9cf",
    "llvm-nm": "54cfa94e7cbf1e4c13b7be58c4df63c7d1981f69898187f9e289e44ce8f135f0",
}
NAMES = """osqp/LICENSE
osqp/algebra/_common/csc_math.c
osqp/algebra/_common/csc_math.h
osqp/algebra/_common/csc_utils.c
osqp/algebra/_common/csc_utils.h
osqp/algebra/_common/kkt.c
osqp/algebra/_common/kkt.h
osqp/algebra/_common/lin_sys/qdldl/amd/LICENSE
osqp/algebra/_common/lin_sys/qdldl/amd/include/SuiteSparse_config.h
osqp/algebra/_common/lin_sys/qdldl/amd/include/amd.h
osqp/algebra/_common/lin_sys/qdldl/amd/include/amd_internal.h
osqp/algebra/_common/lin_sys/qdldl/amd/src/SuiteSparse_config.c
osqp/algebra/_common/lin_sys/qdldl/amd/src/amd_1.c
osqp/algebra/_common/lin_sys/qdldl/amd/src/amd_2.c
osqp/algebra/_common/lin_sys/qdldl/amd/src/amd_aat.c
osqp/algebra/_common/lin_sys/qdldl/amd/src/amd_control.c
osqp/algebra/_common/lin_sys/qdldl/amd/src/amd_defaults.c
osqp/algebra/_common/lin_sys/qdldl/amd/src/amd_info.c
osqp/algebra/_common/lin_sys/qdldl/amd/src/amd_order.c
osqp/algebra/_common/lin_sys/qdldl/amd/src/amd_post_tree.c
osqp/algebra/_common/lin_sys/qdldl/amd/src/amd_postorder.c
osqp/algebra/_common/lin_sys/qdldl/amd/src/amd_preprocess.c
osqp/algebra/_common/lin_sys/qdldl/amd/src/amd_valid.c
osqp/algebra/_common/lin_sys/qdldl/qdldl.cmake
osqp/algebra/_common/lin_sys/qdldl/qdldl_interface.c
osqp/algebra/_common/lin_sys/qdldl/qdldl_interface.h
osqp/algebra/builtin/CMakeLists.txt
osqp/algebra/builtin/algebra_impl.h
osqp/algebra/builtin/algebra_libs.c
osqp/algebra/builtin/matrix.c
osqp/algebra/builtin/vector.c
osqp/configure/osqp_configure.h.in
osqp/include/private/algebra_matrix.h
osqp/include/private/algebra_vector.h
osqp/include/private/auxil.h
osqp/include/private/codegen.h
osqp/include/private/derivative.h
osqp/include/private/error.h
osqp/include/private/glob_opts.h
osqp/include/private/interrupt.h
osqp/include/private/lin_alg.h
osqp/include/private/polish.h
osqp/include/private/printing.h
osqp/include/private/profilers.h
osqp/include/private/scaling.h
osqp/include/private/timing.h
osqp/include/private/types.h
osqp/include/private/util.h
osqp/include/private/version.h
osqp/include/public/osqp.h
osqp/include/public/osqp_api_constants.h
osqp/include/public/osqp_api_functions.h
osqp/include/public/osqp_api_types.h
osqp/include/public/osqp_api_utils.h
osqp/include/public/osqp_export_define.h
osqp/src/CMakeLists.txt
osqp/src/auxil.c
osqp/src/codegen.c
osqp/src/derivative.c
osqp/src/error.c
osqp/src/osqp_api.c
osqp/src/polish.c
osqp/src/scaling.c
osqp/src/util.c
qdldl/CMakeLists.txt
qdldl/LICENSE
qdldl/configure/qdldl_types.h.in
qdldl/configure/qdldl_version.h.in
qdldl/include/qdldl.h
qdldl/src/qdldl.c""".splitlines()
FLAGS = ["--target=wasm32-wasip1", "-Oz", "-std=c11", "-ffunction-sections",
         "-fdata-sections", "-DNTIMER", "-DNPRINT", "-fno-color-diagnostics"]
INCLUDES = ["generated", "osqp/include/public", "osqp/include/private", "osqp/algebra/builtin",
            "osqp/algebra/_common", "osqp/algebra/_common/lin_sys/qdldl",
            "osqp/algebra/_common/lin_sys/qdldl/amd/include", "qdldl/include"]


def digest(data):
    return sha256(data).hexdigest()


def prepare(base):
    if base.is_file():
        staged = json.loads(base.read_text())
        files = {k: staged[k]["body"].encode() for k in NAMES}
    else:
        files = {k: (base / k).read_bytes() for k in NAMES}
    h = sha256()
    for name, raw in sorted(files.items()):
        h.update(name.encode() + b"\0" + sha256(raw).digest())
    if h.hexdigest() != SOURCE_SHA:
        raise ValueError("pinned source set differs")
    enabled = {"OSQP_ALGEBRA_BUILTIN", "OSQP_CODEGEN", "OSQP_ENABLE_DERIVATIVES"}
    cfg = re.sub(r"^#cmakedefine (\w+).*", lambda m: "#define " + m[1] if m[1] in enabled else "",
                 files["osqp/configure/osqp_configure.h.in"].decode(), flags=re.M)
    files["generated/osqp_configure.h"] = cfg.encode()
    values = dict(INT_TYPE="int", FLOAT_TYPE="double", BOOL_TYPE="unsigned char",
                  INT_TYPE_MAX="INT_MAX", VERSION_MAJOR="0", VERSION_MINOR="1", VERSION_PATCH="8")
    for key in ("qdldl_types.h", "qdldl_version.h"):
        template = files["qdldl/configure/" + key + ".in"].decode()
        out = re.sub(r"@QDLDL_(\w+)@", lambda m: values[m[1]], template)
        out = re.sub(r"^#cmakedefine QDLDL_(FLOAT|LONG)\s*$", "", out, flags=re.M)
        if "#cmakedefine" in out or "@QDLDL_" in out:
            raise ValueError("unresolved QDLDL configuration")
        files["generated/" + key] = out.encode()
    fixture = Path(__file__).with_name("solve_sparse_qp.c").read_bytes()
    if digest(fixture) != FIXTURE_SHA:
        raise ValueError("QP fixture differs")
    files["solve_sparse_qp.c"] = fixture
    return files


def main(base, sdk, out, build):
    files = prepare(base)
    bin_dir = sdk.resolve() / "bin"
    for name, expected in TOOLS.items():
        if digest((bin_dir / name).read_bytes()) != expected:
            raise ValueError(f"wrong tool: {name}")
    sources = [n for n in NAMES if n.endswith(".c")]
    receipt = dict(sources_sha256=SOURCE_SHA, fixture_sha256=FIXTURE_SHA, units=len(sources),
                   config={n: digest(b) for n,b in files.items() if n.startswith("generated/")})
    if not build:
        print(json.dumps(receipt))
        return
    out.mkdir(exist_ok=False)
    for n, raw in files.items():
        target = out / n
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)

    def run(tool, *args):
        mem = int(next(line.split()[1] for line in Path("/proc/meminfo").read_text().splitlines() if line.startswith("MemAvailable:")))*1024
        if mem < 4*1024**3 or __import__("shutil").disk_usage(out).free < 512*1024**2:
            raise RuntimeError("resource floor")
        return subprocess.run([bin_dir / tool, *args], cwd=out, timeout=40,
                              check=True, stdout=subprocess.PIPE).stdout

    start = time.monotonic()
    flags = FLAGS + ["-I" + p for p in INCLUDES]
    objects = []
    for n in sources:
        obj = Path(n).stem + ".o"
        if obj in objects:
            raise ValueError(obj)
        run("clang", *flags, "-c", n, "-o", obj)
        objects.append(obj)
    archive = "libosqp-qdldl.a"
    run("llvm-ar", "rcsD", archive, *objects)
    if digest((out / archive).read_bytes()) != "d872c46f12992ff77f15f2eff478647526a217e28b5b0b938b07aef3ac697c3c":
        raise ValueError("rebuilt archive differs")
    defined = run("llvm-nm", "--defined-only", archive).decode().split()
    symbols = ["osqp_setup", "osqp_solve", "osqp_cleanup", "QDLDL_factor", "QDLDL_solve"]
    if any(s not in defined for s in symbols):
        raise ValueError("missing solver symbol")
    wasm = "solve_sparse_qp.wasm"
    run("clang", *flags, "solve_sparse_qp.c", archive, "-lm", "-Wl,--gc-sections",
        "-Wl,--strip-all", "-Wl,--max-memory=100663296", "-o", wasm)
    receipt.update(defined=symbols, elapsed_s=time.monotonic()-start)
    for name in (archive, wasm):
        data = (out / name).read_bytes()
        receipt[name] = {"sha256": digest(data), "bytes": len(data)}
    payload = json.dumps(receipt, indent=2) + "\n"
    (out / "build-result.json").write_text(payload)
    print(payload)


if __name__ == "__main__":
    if len(sys.argv) not in (4, 5) or (len(sys.argv) == 5 and sys.argv[4] != "--build"):
        sys.exit(__doc__)
    main(*map(Path, sys.argv[1:4]), len(sys.argv) == 5)
