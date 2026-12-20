"""One static PyWavelets 1.8.0 extension group, after the exact public reference."""
import argparse
import ast
from copy import copy
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import sys
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cold_old1d_ci import HIGH, ROOT, digest, need, verify_reference
from closure_plan import MODULES, PROVIDERS, audit
from preflight_common import abi_view, admit_object, consume_common, dep_roots, target_flags


QUTIP_LOCK = "4ffd23648ae7b6dd583e9b250347494dd4d3a714f93a68fe3993ea95063cc318"
SOURCE_PIN = "f3800245754840adc143cbc29534a1b8fc4b8cff6e9d403326bd52b7bb5c35aa"


def registration(existing, config):
    setup = set(re.findall(r"\bPyInit_\w+\s*(?=\()", config + existing))
    names = {f"PyInit_{m}" for m in MODULES}
    need(not (names & {s.strip() for s in setup}), "PyWavelets initializer already registered in the reference")
    declarations, wrappers, entries = [], [], []
    for i, name in enumerate(MODULES, start=57):
        dotted = f"pywt._extensions.{name}"
        declarations.append(f"extern PyObject *PyInit_{name}(void);\n")
        wrappers.append(
            f'static PyObject *ctx_{i}(void)\n{{\n'
            f'    const char *old = _PyImport_SwapPackageContext("{dotted}");\n'
            f'    PyObject *m = PyInit_{name}();\n'
            f'    _PyImport_SwapPackageContext(old);\n'
            f'    return m;\n'
            f'}}\n\n'
        )
        entries.append(f'    PyImport_AppendInittab("{dotted}", ctx_{i});\n')
    for marker, addition in (("\n/* Each init function runs", "".join(declarations)),
                             ("static int registered = 0;", "".join(wrappers))):
        need(existing.count(marker) == 1, "unexpected proven baseline registry template")
        existing = existing.replace(marker, addition + marker)
    last = '    PyImport_AppendInittab("scipy.optimize._highspy._highs_options", ctx_56);\n'
    need(existing.count(last) == 1, "last proven baseline entry does not match")
    return existing.replace(last, last + "".join(entries))


def overlay(base, source, dest):
    pkg = source / "pywt"
    files = sorted(pkg.glob("*.py")) + [pkg / "_extensions/__init__.py"]
    files.extend(sorted(p for p in (pkg / "data").rglob("*") if p.is_file() and
                        not p.is_symlink() and "__pycache__" not in p.parts))
    items = [(f, f.relative_to(source).as_posix()) for f in files]
    items.append((source / "LICENSE", "pywt/LICENSE.txt"))
    with ZipFile(base) as original:
        names = original.namelist()
        extra = [n for _, n in items]
        need(len(extra) == len(set(extra)) and not set(names).intersection(extra)
             and {"pywt/version.py", "pywt/_c99_config.py", "pywt/_multilevel.py",
                  "pywt/_extensions/__init__.py", "pywt/data/__init__.py"}.issubset(extra),
             "incomplete or overlapping official Python package")
        shutil.copyfile(base, dest)
        with ZipFile(dest, "a") as z:
            for f, n in items:
                need(f.is_file() and not f.is_symlink() and f.resolve().is_relative_to(source),
                     "unsafe package file")
                info = ZipInfo(n)
                info.create_system = 3
                info.external_attr = 0o644 << 16
                z.writestr(info, f.read_bytes(), compress_type=ZIP_DEFLATED, compresslevel=6)
        with ZipFile(dest) as z:
            need(z.namelist() == names + extra and z.testzip() is None
                 and all(z.read(n) == original.read(n) for n in names)
                 and all(z.read(n) == f.read_bytes() for f, n in items),
                 "Python ZIP did not preserve the reference or exact overlay")
    return len(items)


def checked_common_member(member, expected_digest, expected_size):
    need(len(member) == expected_size and sha256(member).hexdigest() == expected_digest,
         "archive c-common bytes differ from the single admitted object")


def build(bench, baseline, source_tar, out, preflight_common):
    # Check the entire local derived pair again before creating the new build directory.
    verify_reference(baseline)
    need(digest(source_tar) == SOURCE_PIN, "unexpected PyWavelets sdist")
    cap = 32 << 20
    need(shutil.disk_usage(out.parent).free >= 5 * (1 << 28), "no space for new metering intermediates")
    sys.path.insert(0, str(ROOT / "docs/lx-offline/legacy-native-api-closure/pywt-ci"))
    import compile_one as tools
    sys.path.insert(0, str(HIGH))
    import normalize_native as norm
    import rebuild_cold as ref

    u = bench / "upstream-src"
    b = u / "build"
    cp = b / tools.W
    sdk = b / "tools" / tools.SDK
    cc = sdk / "bin/clang"
    wabt = bench / "wabt-native/bin"
    numpy_headers = b / tools.NPI
    np = b / tools.NP
    host = b / "tools/python/bin/python3.15"
    pylib = b / "tools/pylib"
    py_config = ROOT / "docs/lx-offline/qutip-compact/inputs.json"
    need(digest(py_config) == QUTIP_LOCK, "changed public target header manifest")
    pins = json.loads(py_config.read_bytes())["toolchain"]
    tools.verify_pin("target pyconfig.h", pins[tools.W + "/pyconfig.h"], digest(cp / "pyconfig.h"))
    tools.verify_pin("target NumPy include tree", pins[tools.NPI], tools.tree_hash(b, tools.NPI))
    # Same vetted compile driver and numerical ABI as #202, plus the fully audited link inputs.
    for name in ("tools/python/bin/python3.15", "tools/python/lib/libpython3.15.so.1.0",
                 "tools/pylib/cython.py"):
        tools.verify_pin(name, pins[name], digest(b / name))
    need(digest(cc) == ref.SDK_TOOLS["clang"], "unexpected SDK compiler")

    out.mkdir()
    tools.unpack(source_tar, out)
    pw = out / tools.PYWT
    ext = pw / "pywt/_extensions"
    env = {**os.environ, "PYTHONPATH": str(pylib), "SOURCE_DATE_EPOCH": "1767225600"}
    target, compiler_args = target_flags(b, ext)
    common, verified_receipt = consume_common(preflight_common, digest(source_tar), abi_view(b), dep_roots(b, ext))
    common_sha, common_bytes = verified_receipt["object_sha256"], verified_receipt["object_bytes"]
    print(json.dumps({"state": "consumed_same_c_common_object", "object_sha256": common_sha,
                      "object_bytes": common_bytes, "c_common_recompiled": False},
                     sort_keys=True), flush=True)
    ref.run(*target, "-fsyntax-only", "-x", "c", "-", cwd=pw,
            input=b"#include <complex.h>\ncomplex float z;\n", strict=True)
    for old, new, subst in ((ext / "config.pxi.in", ext / "config.pxi", {"@have_c99_complex_cy@": "1"}),
                           (pw / "pywt/_c99_config.py.in", pw / "pywt/_c99_config.py",
                            {"@have_c99_complex@": "True"})):
        data = old.read_text()
        for a, z in subst.items():
            need(data.count(a) == 1, "unexpected official configuration input")
            data = data.replace(a, z)
        # Configure only the isolated work tree after the public tar SHA gate.
        new.write_text(data)
    ref.run(host, "-IB", pw / "util/version_utils.py", "--source-root", pw, cwd=pw, strict=True)

    objects = []
    for name in MODULES:
        src, c = ext / (name + ".pyx"), out / (name + ".c")
        need(src.is_file(), f"missing official Cython source: {name}")
        tools.execute([host, pylib / "cython.py", "-3", "--fast-fail", "-Xfreethreading_compatible=True",
                       "--module-name", "pywt._extensions." + name, "-I", np, "-I", pw, "-o", c, src],
                      pw, env, timeout=90)
        obj, dep = out / (name + ".o"), out / (name + ".d")
        ref.run(*target, "-std=c17", *compiler_args, "-MD", "-MF", dep, "-c", c, "-o", obj, cwd=pw)
        tag, sep, deps = dep.read_text().replace("\\\n", " ").partition(":")
        found = {Path(x).resolve(strict=True) for x in shlex.split(deps)}
        required = {b / tools.CP / "Include/Python.h", cp / "pyconfig.h", numpy_headers / "numpy/_numpyconfig.h"}
        need(sep and Path(tag).resolve() == obj and required <= found and all(
            f == c or any(f.is_relative_to(k) for k in (b / tools.CP / "Include", cp, numpy_headers, ext, sdk))
            for f in found), f"wrong compiler inputs for {name}")
        objects.append(obj)
    providers = []
    for name in PROVIDERS:
        if name == "common":
            providers.append(common)  # Same physical early object: no additional common.c compiler invocation.
            continue
        obj = out / ("c-" + name + ".o")
        ref.run(*target, "-std=gnu17", *compiler_args, "-c", ext / "c" / (name + ".c"), "-o", obj, cwd=pw)
        providers.append(obj)

    records = {}
    for obj in objects + providers:
        records[obj.name], evidence = admit_object(obj, sdk / "bin/llvm-nm", ref.run)
        print(f"{obj.name} {evidence['object_bytes']} bytes SHA-256 {evidence['object_sha256']}", flush=True)
    config = (cp / "Modules/config.c").read_text()
    original_registry = (baseline / "inittab.c").read_text()
    need(digest(baseline / "inittab.c") == ref.NATIVE_REGISTRY, "changed reference registry")
    audit(records, config + original_registry)
    lib = out / "libpywt-wt.a"
    ar = sdk / "bin/llvm-ar"
    ref.run(ar, "rcD", lib, *providers, cwd=out)
    need(ref.run(ar, "t", lib, cwd=out).decode().splitlines() == [p.name for p in providers],
         "wrong provider archive order or membership")
    checked_common_member(ref.run(ar, "p", lib, "c-common.o", cwd=out), common_sha, common_bytes)
    print(json.dumps({"state": "common_archive_member_verified", "sha256": common_sha,
                      "bytes": common_bytes}, sort_keys=True), flush=True)

    reg, reg_obj = out / "inittab.c", out / "inittab.o"
    reg.write_text(registration(original_registry, config))
    ref.run(cc, "-O3", "-std=c11", "-Werror=implicit-function-declaration", "-fvisibility=hidden",
            "-DPy_BUILD_CORE_BUILTIN", "-I" + str(cp), "-I" + str(b / tools.CP / "Include"),
            "-c", reg, "-o", reg_obj, cwd=u, strict=True)
    raw, stripped, optimized = (out / n for n in ("raw.wasm", "stripped.wasm", "opt.wasm"))
    highs = b / "scipy-build/scipy/optimize/_highspy"
    already = [ref.pin(highs / name, ref.REBUILD_INPUTS[name])
               for name in ("_core.cpython-315-wasm32-wasi.so",
                            "_highs_options.cpython-315-wasm32-wasi.so", "libhighs.a")]
    cmd = norm.read_plan(HIGH / "native_link_argv.json", u)
    cmd[cmd.index("-o") + 1] = str(raw)
    i = cmd.index("Modules/inittab.o")
    cmd[i:i+1] = list(map(str, [reg_obj, *already, *objects, lib]))
    mapfile = out / "link.map"
    cmd.insert(1, "-Wl,-Map=" + str(mapfile))
    # No output or linking if a prerequisite cannot meet the profile cap.
    zipped = out / "pywt-stdlib.zip"
    nfiles = overlay(baseline / "highs-stdlib.zip", pw, zipped)
    need(zipped.stat().st_size < cap, "PyWavelets Python ZIP exceeds 32 MiB")
    summary = {"state": "one_pywt_link_started", "baseline_wasm": digest(baseline / "highs-metered.wasm"),
               "baseline_zip": digest(baseline / "highs-stdlib.zip"), "pywavelets_objects": 4,
               "wavelet_c_providers": 5, "guest_instances": 0}
    print(json.dumps(summary, sort_keys=True), flush=True)
    ref.run(*cmd, cwd=cp, log=out / "link.log", strict=True)
    linked = mapfile.read_text()
    need("libpywt-wt.a(c-common.o)" in linked, "link map did not retain the verified c-common archive member")
    summary.update(c_common_archive_member_sha256=common_sha, c_common_link_map_verified=True)
    need(all(re.search(r"\bPyInit_" + n + r"\b", linked) for n in MODULES + ref.PYINITS), "link map missing provider")
    ref.run(wabt / "wasm-strip", raw, "-o", stripped, cwd=out)
    optimizer = ref.pin(bench / "binaryen-native-133/wasm-opt",
                        "8f25e9fd5db0fc5f210003aaa432922feb2e52d309e430def2f929e34da9466b")
    ref.run(optimizer, stripped, *ref.OPT_FLAGS, "-o", optimized, cwd=out, strict=True)
    reference = ref.abi(wabt, baseline / "highs-metered.wasm", out)
    need(ref.abi(wabt, optimized, out) == (reference[0], reference[1] - {("global", "__l1_remaining")}),
         "new link changed the reference typed WASI ABI")
    wat, metered_wat, final = (out / x for x in ("new.wat", "new-metered.wat", "pywt-metered.wasm"))
    meter = ref.pin(bench / "meter-wat-anonymous.py",
                    "de214b5d87e5417ac125d0aec8a3e9cc00e3c0970fea64447596d29bb1fd4503")
    ref.run(wabt / "wasm2wat", "--enable-all", optimized, "-o", wat, cwd=out)
    counts = ast.literal_eval(ref.run(sys.executable, "-IB", meter, wat, metered_wat, cwd=out).decode())
    need(set(counts) == {"functions", "loop_headers"} and all(isinstance(n, int) and n > 500 for n in counts.values()),
         "invalid metering coverage")
    ref.run(wabt / "wat2wasm", "--enable-all", metered_wat, "-o", final, cwd=out)
    ref.run(wabt / "wasm-validate", "--enable-all", final, cwd=out)
    need(ref.abi(wabt, final, out) == reference and final.stat().st_size < cap,
         "metered candidate fails the exact import/export/memory ABI or 32 MiB cap")
    with (out / "link-evidence.json").open("x") as f:
        summary.update(state="metered_and_validated_no_guest", wasm_sha256=digest(final),
                       zip_sha256=digest(zipped), package_files=nfiles, metering=counts)
        json.dump(summary, f, sort_keys=True)
    print(json.dumps(summary, sort_keys=True), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for n in ("workbench", "baseline", "archive", "output"):
        p.add_argument(n, type=Path)
    p.add_argument("--preflight-common", type=Path, required=True)
    a = p.parse_args()
    build(*(x.resolve() for x in (a.workbench, a.baseline, a.archive, a.output, a.preflight_common)))
