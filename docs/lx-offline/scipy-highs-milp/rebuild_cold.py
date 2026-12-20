#!/usr/bin/env python3
"""Audit the retained LX HiGHS workbench, or explicitly rebuild its exact pair.
This recipe never instantiates or runs a WASI guest. No network or Sites actions.
"""
import argparse
import ast
from collections import Counter
from datetime import datetime, timezone
from hashlib import file_digest, sha256
import importlib.util
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import stat
import subprocess
import sys

sys.dont_write_bytecode = True
CAP = 32 * 1024 * 1024
EXPECTED_WASM = "7109a7980aa3450683b28132254628c9957e6d28a7665448d95e8204692a07b6"
EXPECTED_ZIP = "94cc47c737de59e47c282ef0dfd2e9670de01b0641a39cb283cf980c63b8b0ff"
NATIVE_NONDEBUG_TSV = "7583cfa7bf23a8955c8ef0fc8c4d506e5d192bcafd03ecbbb265174b4960d611"
NATIVE_DIAGNOSTIC_CAP = 64 * 1024
NATIVE_MANIFEST = "1347bbc74a5126f8dcb77404f79d48eafb490129ef89d3df19c0ef673141a74a"
THIN_MANIFEST = "a9012b2957c953b3ed4fae0427a4862c9616bf13830ad979263e1371e866f60f"
SDK_MANIFEST = "f77f7d2d4e7368ef063da14de49644383b8c062adcaf86934d84340337060e1c"
HEADER_MANIFEST = "280d5d0873d7fe7b08d9052ebe7b6d6a0b260661f664d0d540888842d15b2116"
DONOR_REGISTRY = "cf12d9e7507dff93fb4ba66a4ce5fcb8c3158f2a4e135af8ecb6b8f4bee5f44b"
NATIVE_REGISTRY = "26a2518d88a390d5bd91c67b18533f6d800df3e3f158368c9f751f208aaa4632"
REBUILD_INPUTS = {
    "libhighs.a": "60514d2b58c512c4695635df7c4711fd2de5d6041c7dda1f0e430bef9d109a9a",
    "_core.cpython-315-wasm32-wasi.so": "74b42609e3638da9ec50006a8ebd2d14bf6600aebd2c4aebb9f76205f4174720",
    "_highs_options.cpython-315-wasm32-wasi.so": "9ba724a14b5d92d912079e6acb30e5e16a4b600a0930931b86e7a4c578b6386e",
}
SDK_TOOLS = {
    "clang": "061f88b9f4c48f3742434c2513d5038ab7fa4dc27abff5cb13b5eaedcb51d6ea",
    "wasm-ld": "ec1daef61bc84256bf7c4a8491b3ea9abcc7163d9aaf6aa8e8bc6faa18f99043",
    "llvm-ar": "aff24388a6589b45837cff1b50c7efaa203efa0e5f1e5f679b70b2d8feded9cf",
    "llvm-nm": "54cfa94e7cbf1e4c13b7be58c4df63c7d1981f69898187f9e289e44ce8f135f0",
    "llvm-cxxfilt": "9704f84b763ccdda256bac044a7507cd06e34dbdb18250175c78cbec943f66b5",
}
WABT_TOOLS = {
    "wasm-strip": "007614e8451b339e3908d9de8858894b57013349e463bcd19893ef4c2d9690e2",
    "wasm2wat": "0665f017ce4c164b2115a487d5b3bf2bf4a466aebc1023db037099e7b6fca2f5",
    "wat2wasm": "d391e7573bc1268dfc54b23312f5fa7950cffa956b16d4cfedb0ae19a09c36b1",
    "wasm-validate": "7b00c92f24233ac8b4a9b5b6415124c2f5464830ee458788c89571dc07f4828c",
    "wasm-objdump": "da2ecdb49478f65a4ccf9165a775e6f63920f5691d7d2242ed54265a1d59224d",
}
PYINITS = ("_core", "_highs_options", "_group_columns", "_csparsetools", "_sparsetools")
OPT_FLAGS = [
    "-Oz", "--enable-mutable-globals", "--enable-sign-ext", "--enable-reference-types",
    "--enable-exception-handling", "--enable-bulk-memory", "--enable-bulk-memory-opt",
    "--enable-multivalue", "--enable-nontrapping-float-to-int", "--enable-simd",
]


def require(ok, why):
    if not ok:
        raise ValueError(why)


def sha(p):
    with Path(p).open("rb") as f:
        return file_digest(f, "sha256").hexdigest()


def pin(p, value):
    require(sha(p) == value, f"unexpected SHA-256: {p.name}")
    return p


def manifest(files, root):
    rows = []
    for p in sorted(set(Path(x).resolve() for x in files)):
        rows.append(f"{p.relative_to(root).as_posix()}\t{p.stat().st_size}\t{sha(p)}\n")
    return sha256("".join(rows).encode()).hexdigest()


def run(*args, cwd, input=None, log=None, strict=False):
    r = subprocess.run(
        list(map(str, args)), cwd=cwd, input=input, stdin=subprocess.DEVNULL if input is None else None,
        capture_output=True, timeout=900,
        env={**os.environ, "BINARYEN_CORES": "2"},
    )
    msg = r.stdout + r.stderr
    if log is not None:
        log.write_bytes(msg)
    if r.returncode != 0 or (strict and re.search(rb"(?i)warning:|error:|signature mismatch|duplicate symbol", msg)):
        raise RuntimeError(f"{Path(args[0]).name} exit {r.returncode}: {msg[-500:].decode(errors='replace')}")
    return r.stdout


def module(name, source):
    spec = importlib.util.spec_from_file_location(name, source)
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


def registry(source):
    s = source.read_text(encoding="ascii")
    declarations, wrappers, registrations = [], [], []
    for n, name in enumerate(PYINITS[:2], 55):
        dotted = f"scipy.optimize._highspy.{name}"
        declarations.append(f"extern PyObject *PyInit_{name}(void);\n")
        wrappers.append(
            f'static PyObject *ctx_{n}(void)\n{{\n'
            f'    const char *old = _PyImport_SwapPackageContext("{dotted}");\n'
            f'    PyObject *m = PyInit_{name}();\n'
            '    _PyImport_SwapPackageContext(old);\n    return m;\n}\n\n'
        )
        registrations.append(f'    PyImport_AppendInittab("{dotted}", ctx_{n});\n')
    for label, rows in [
        ("\n/* Each init function runs", declarations), ("static int registered = 0;", wrappers),
    ]:
        require(s.count(label) == 1, "unexpected registry template")
        s = s.replace(label, "".join(rows) + label)
    last = '    PyImport_AppendInittab("scipy.special.cython_special", ctx_54);\n'
    require(s.count(last) == 1, "unexpected final registry entry")
    s = s.replace(last, last + "".join(registrations))
    require(sha256(s.encode()).hexdigest() == NATIVE_REGISTRY, "unexpected 57-module registry")
    return s


def _native_diagnostic_rows(data):
    require(len(data) <= NATIVE_DIAGNOSTIC_CAP and (not data or data.endswith(b"\n")),
            "invalid native diagnostic size or terminator")
    rows = {}
    for line in data.decode("utf-8").split("\n")[:-1]:
        path, identity = line.split("\t")
        require(path.isprintable() and "\\" not in path and
                not any(part in ("", ".", "..") for part in path.split("/")) and path not in rows,
                "invalid native diagnostic path")
        require(re.fullmatch(r"(?:wasm-nondebug|archive-nondebug|empty):[0-9a-f]{64}", identity),
                "invalid native diagnostic identity")
        rows[path] = identity
    return rows


def _native_diagnostic(actual, public_reference, source_count):
    fd = os.open(public_reference, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    try:
        require(stat.S_ISREG(os.fstat(fd).st_mode), "invalid native diagnostic reference file")
        with open(fd, "rb", closefd=False) as stream:
            reference = stream.read(NATIVE_DIAGNOSTIC_CAP + 1)
    finally:
        os.close(fd)
    require(sha256(reference).hexdigest() == NATIVE_NONDEBUG_TSV,
            "invalid native diagnostic reference pin")
    # The number of generated rows must still be the number of source inputs.
    require(len(actual) <= NATIVE_DIAGNOSTIC_CAP and actual.count(b"\n") == source_count,
            "invalid native diagnostic record boundaries")
    expected, observed = _native_diagnostic_rows(reference), _native_diagnostic_rows(actual)
    # Output paths come only from the pinned public reference, never the observation.
    return {
        "changed_observed": [[p, observed[p].split(":", 1)[1]] for p in expected
                             if p in observed and observed[p] != expected[p]],
        "missing_expected": [[p, expected[p].split(":", 1)[1]] for p in expected if p not in observed],
        "unknown_count": len(observed.keys() - expected.keys()),
    }


def verify_cold_native_inputs(actual, public_reference, source_count):
    matches = sha256(actual).hexdigest() == NATIVE_NONDEBUG_TSV
    if not matches:
        # Best-effort diagnostics must not alter the gate or expose a raw error.
        try:
            fallback = 'native-input-diagnostic {"state":"unavailable"}'
            try:
                message = "native-input-diagnostic " + json.dumps(
                    _native_diagnostic(actual, public_reference, source_count),
                    separators=(",", ":"), ensure_ascii=True)
                if len(message) + 1 > NATIVE_DIAGNOSTIC_CAP:
                    message = fallback
            except (OSError, ValueError):
                message = fallback
            print(message, flush=True)
        except Exception:
            pass
    require(matches, "source-built executable/native relocations differ from verified inputs")


def check_archive_inputs(args, root, upstream, cp, sdk, bin_, policy, cold=False):
    b = upstream / "build"
    if cold:
        normalizer = module("normalize_native", pin(Path(__file__).with_name("normalize_native.py"),
                            "b70eb3e1c37e0c84842a15b45d8d3329c0505ec891c4c34ee79f84d5abdc29f1"))
        cmd = normalizer.read_plan(args, upstream)
        files = normalizer.native_inputs(cmd, upstream)
        actual = "".join(f"{f.relative_to(upstream).as_posix()}\t{normalizer.native_hash(f, bin_ / 'llvm-ar', upstream)}\n"
                         for f in files)
        verify_cold_native_inputs(actual.encode(), Path(__file__).with_name("native_inputs_nondebug.tsv"), len(files))
    else:
        prior_cmd = shlex.split(args.read_text().splitlines()[-1])
        old_root = Path(prior_cmd[0]).parents[4]
        require(old_root.name == "upstream-src", "unexpected build-log layout")
        cmd = [str(upstream / Path(x).relative_to(old_root)) if x.startswith("/") else x for x in prior_cmd]
    require(Path(cmd[0]) == bin_ / "clang" and cmd.count("-o") == 1 and
            cmd[cmd.index("-o") + 1] == "python.wasm", "unexpected retained link")
    require("-Wl,--max-memory=100663296" in cmd and "-Wl,--initial-memory=41943040" in cmd and
            not any(x.startswith("@") or "--allow-undefined" in x for x in cmd), "unsafe retained link")
    objs = [(cp / x).resolve() for x in cmd if x.endswith((".o", ".a")) and x != "Modules/inittab.o"]
    require(len(objs) == len(set(objs)) == 312 and (cold or manifest(objs, upstream) == NATIVE_MANIFEST),
            "original link inputs changed")
    headers = run(bin_ / "clang", "-M", "-std=c11", "-DPy_BUILD_CORE_BUILTIN", "-I" + str(cp),
                  "-I" + str(b / "Python-3.15.2/Include"), "-x", "c", "-",
                  input=b"#include <Python.h>\n", cwd=upstream)
    deps = [Path(x) for x in shlex.split(headers.decode().replace("\\\n", " ")) if x.startswith("/")]
    require(len(deps) == 201 and manifest(deps, upstream) == HEADER_MANIFEST, "compile headers changed")
    ar = bin_ / "llvm-ar"

    def archive_members(p):
        return [Path(x).resolve() for x in run(ar, "t", p, cwd=upstream).decode().splitlines()]

    thin = []
    for p in objs:
        with p.open("rb") as f:
            if f.read(8) == b"!<thin>\n":
                thin.extend(archive_members(p))
    require(len(thin) == 212 and (cold or manifest(thin, upstream) == THIN_MANIFEST), "original thin members changed")
    sysroot = sdk / "share/wasi-sysroot/lib/wasm32-wasip1"
    libnames = dict.fromkeys([x[2:] for x in cmd if x.startswith("-l")] + ["c"])
    sdklibs = [
        next(p / f"lib{x}.a" for p in (sysroot / "eh", sysroot) if (p / f"lib{x}.a").is_file())
        for x in libnames
    ] + [sysroot / "crt1-command.o", sdk / "lib/clang/23/lib/wasm32-unknown-wasip1/libclang_rt.builtins.a"]
    require(len(sdklibs) == 15 and manifest(sdklibs, upstream) == SDK_MANIFEST, "SDK link libraries changed")

    h = b / "scipy-build/scipy/optimize/_highspy"
    options, core = [
        pin(h / f, REBUILD_INPUTS[f]) for f in ("_highs_options.cpython-315-wasm32-wasi.so",
                                                 "_core.cpython-315-wasm32-wasi.so")
    ]
    lib = pin(h / "libhighs.a", REBUILD_INPUTS["libhighs.a"])
    members = archive_members(lib)
    require(len(members) == len(set(members)) == 176 and sum(x.stat().st_size for x in members) == 8249402 and
            all(x.is_relative_to(h / "libhighs.a.p") for x in members), "unexpected HiGHS thin archive")
    require(sha256("".join(sha(x) + "\n" for x in members).encode()).hexdigest() ==
            "5ec50fc7b44c0fcc383638c97bc69d0dfb981691516a7b350905a8500fb7b534",
            "HiGHS archive member bytes changed")
    for p, value in (
        (core, "2afaced258b5387f9cd6796854850b66ca228361806fe9c99573b427ef902721"),
        (options, "456b3a5fdfbd6615514e3575a8f1e6f2dbb684990a3399e307dad5f88784123d"),
    ):
        names = run(ar, "t", p, cwd=upstream).decode().splitlines()
        require(len(names) == 1 and "/" not in names[0] and
                sha256(run(ar, "p", p, names[0], cwd=upstream)).hexdigest() == value,
                f"changed binding object: {p.name}")
    original = [x for x in dict.fromkeys(cmd) if x.startswith(str(b) + os.sep) and x.endswith(".a")]
    added = [core, options, lib]
    archives = original + list(map(str, added))
    require(len(original) == 69 and len(archives) == 72, "unexpected duplicate-gate input set")
    weak = module("weak_duplicates", pin(upstream / "scripts/weak_duplicates.py",
                 "11248f9e5ee9b28fd3bf323975e5233ecd48b747c67aa947937fead7b4cc6dd7"))
    definitions = []
    for p in archives:
        nm = run(bin_ / "llvm-nm", "-A", "-P", "-g", "--defined-only", p, cwd=upstream)
        definitions += [(p, n, k) for _, n, k in weak.parse_nm(nm.decode())]
    unique_weak = sorted({n for _, n, k in definitions if k in weak.WEAK_TYPES})
    demangled = weak.demangle(str(bin_ / "llvm-cxxfilt"), unique_weak)
    allowed = weak.read_allowed(policy)
    bad, stale = weak.findings(definitions, demangled, allowed)
    require(not bad and len(stale) == 9 and len(unique_weak) == 13670, "weak-symbol gate changed or failed")
    retained = list(dict.fromkeys(p for p in allowed if p not in set(stale)))
    require(weak.findings(definitions, demangled, retained) == ([], []), "strict duplicate gate failed")
    strong = Counter(n for _, n, k in definitions if k == "T")
    require(all(strong["PyInit_" + n] == 1 for n in PYINITS), "incorrect binding/sparse provider")
    return cmd, added


def abi(wabt, p, root):
    def rows(s):
        return re.findall(r"^ - (.+)$", run(wabt / "wasm-objdump", "-x", "-j", s, p, cwd=root).decode(), re.M)
    require(rows("Memory") == ["memory[0] pages: initial=640 max=1536"], "memory ABI changed")
    sections = run(wabt / "wasm-objdump", "-h", p, cwd=root).decode()
    require(not re.search(r"^\s*Start\s", sections, re.M), "unexpected WASM start section")
    rules = dict(re.findall(r"^ - type\[(\d+)\] (.+)$", run(wabt / "wasm-objdump", "-x", "-j", "Type", p, cwd=root).decode(), re.M))
    imports = set()
    for row in rows("Import"):
        m = re.fullmatch(r"func\[\d+\] sig=(\d+) <[^>]+> <- wasi_snapshot_preview1\.([A-Za-z_0-9]+)", row)
        require(m is not None, "unexpected WASI import")
        imports.add((m[2], rules[m[1]]))
    require(len(imports) == 42, "unexpected import count")
    exports = {(x.split("[", 1)[0], x.rsplit(' -> "', 1)[1][:-1]) for x in rows("Export")}
    return imports, exports


def preflight_storage(out, wat_parent, workbench):
    """Refuse low space before the first native link. Neither directory is created here."""
    require(not out.is_relative_to(workbench), "output must be outside the retained inputs")
    require(out.parent.is_dir() and not out.exists() and not out.is_symlink(), "output must be a fresh directory")
    if wat_parent is None:
        scratch = out
        scratch_parent = out.parent
    else:
        scratch_parent = wat_parent.resolve()
        require(scratch_parent.is_dir() and not scratch_parent.is_relative_to(workbench),
                "WAT scratch parent must exist outside the retained inputs")
        scratch = scratch_parent / (out.name + ".wat-scratch")
        require(scratch != out and not scratch.exists() and not scratch.is_symlink(), "WAT scratch must be fresh")
    same = out.parent.stat().st_dev == scratch_parent.stat().st_dev
    gib = 1024 * 1024 * 1024
    if same:
        require(shutil.disk_usage(out.parent).free >= 5 * gib // 4,
                "at least 1.25 GiB free required for result and WAT intermediates on one filesystem")
    else:
        require(shutil.disk_usage(out.parent).free >= gib // 4,
                "at least 256 MiB free required for native results")
        require(shutil.disk_usage(scratch_parent).free >= gib,
                "at least 1 GiB free required for WAT intermediates")
    return scratch


def write_synced(path, data):
    with path.open("xb") as fp:
        fp.write(data)
        fp.flush()
        os.fsync(fp.fileno())


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("workbench", type=Path, help="relocatable retained ml-wasi-preflight tree")
    p.add_argument("--rebuild", metavar="FRESH_DIR", type=Path, help="otherwise audit only")
    p.add_argument("--wat-parent", metavar="EXISTING_SCRATCH", type=Path,
                   help="place the two large WAT intermediates on a separate scratch filesystem")
    p.add_argument("--cold-pins", action="store_true", help="compare source-built inputs excluding only DWARF metadata")
    cfg = p.parse_args()
    root = cfg.workbench.resolve()
    upstream = root / "upstream-src"
    b = upstream / "build"
    d = b / "l1-scipy-link"
    cp = b / "Python-3.15.2/cross-build/wasm32-wasip1"
    sdk = b / "tools/wasi-sdk-34.0-x86_64-linux"
    bin_ = sdk / "bin"
    wabt = root / "wabt-native/bin"
    for n, value in SDK_TOOLS.items():
        pin(bin_ / n, value)
    for n, value in WABT_TOOLS.items():
        pin(wabt / n, value)
    log = Path(__file__).resolve().with_name("native_link_argv.json") if cfg.cold_pins else pin(
        d / "build.log", "1f2856864edf3d87cea744a2ed207b50205c828c101ae1ab1ea32e7dbb1dc040")
    policy = pin(d / "weak-allow-union.txt", "67c2536259dfe7321602bb3b081b89c39e3e275c5772c6afcee5928bc2851c3f")
    reg = registry(pin(d / "inittab.c", DONOR_REGISTRY))
    script = pin(Path(__file__).resolve().with_name("build_overlay.py"),
                 "d736b71179239fb633969387ae5c389fb63b429c2fc3adea22ecf37b9fae912c")
    optimizer = pin(root / "binaryen-native-133/wasm-opt", "8f25e9fd5db0fc5f210003aaa432922feb2e52d309e430def2f929e34da9466b")
    meter = pin(root / "meter-wat-anonymous.py", "de214b5d87e5417ac125d0aec8a3e9cc00e3c0970fea64447596d29bb1fd4503")
    donor = pin(root / "l1-scipy-ode.metered.wasm", "fc6351db24627f44399f1565612c1ee4438c9241468026a4c73372dfb347a096")
    donor_imports, donor_exports = abi(wabt, donor, root)
    require(donor_exports == {("func", "_start"), ("memory", "memory"), ("global", "__l1_remaining")},
            "unexpected ODE exports")
    cmd, added = check_archive_inputs(log, root, upstream, cp, sdk, bin_, policy, cfg.cold_pins)
    zipbytes = module("highs_zip", script).build((root / "research-integrated-scipy-ode.zip.gz").read_bytes(),
                                                b / "scipy-1.18.1")
    require(len(zipbytes) == 15134095 and len(zipbytes) < CAP and
            sha256(zipbytes).hexdigest() == EXPECTED_ZIP, "ZIP candidate does not match")
    print("Input audit passed: 312 original inputs, 212 thin members, 15 SDK libraries, "
          "201 headers, 176 HiGHS members, 72 duplicate-gate archives, exact Python ZIP.", flush=True)
    if cfg.rebuild is None:
        require(cfg.wat_parent is None, "--wat-parent requires --rebuild")
        print("No native output generated and no WASI guest started.")
        return
    out = cfg.rebuild.resolve()
    scratch = preflight_storage(out, cfg.wat_parent, root)
    out.mkdir()
    journal = {"state": "started", "utc": datetime.now(timezone.utc).isoformat(),
               "native_links": 0, "guest_instances": 0}
    write_synced(out / "started.json", (json.dumps(journal, indent=2) + "\n").encode())
    try:
        if scratch != out:
            scratch.mkdir()
        # Save and verify the exact ZIP before starting any native work. An
        # allocation failure then does not discard an expensive native link.
        staging = out / "highs-stdlib.zip.partial"
        zip_dest = out / "highs-stdlib.zip"
        write_synced(staging, zipbytes)
        pin(staging, EXPECTED_ZIP)
        os.replace(staging, zip_dest)
        c = out / "inittab.c"
        o = out / "inittab.o"
        c.write_text(reg)
        run(bin_ / "clang", "-O3", "-std=c11", "-Werror=implicit-function-declaration", "-fvisibility=hidden",
            "-DPy_BUILD_CORE_BUILTIN", "-I" + str(cp), "-I" + str(b / "Python-3.15.2/Include"),
            "-c", c, "-o", o, cwd=upstream, log=out / "registry-compile.log", strict=True)
        raw, trimmed, optimized = (out / n for n in ("raw.wasm", "stripped.wasm", "opt.wasm"))
        mapfile = out / "link.map"
        cmd[cmd.index("-o") + 1] = str(raw)
        i = cmd.index("Modules/inittab.o")
        cmd[i:i + 1] = [str(o), *map(str, added)]
        cmd.insert(1, "-Wl,-Map=" + str(mapfile))
        journal["native_links"] = 1
        run(*cmd, cwd=cp, log=out / "link.log", strict=True)
        linked = mapfile.read_text()
        require(all(re.search(r"\bPyInit_" + n + r"\b", linked) for n in PYINITS), "native provider absent in map")
        run(wabt / "wasm-strip", raw, "-o", trimmed, cwd=root)
        pin(trimmed, "75a0c8e47fe40cf901c748c713dca3497abe47bdf34f3562e9809e5ddcc9373a")
        run(optimizer, trimmed, *OPT_FLAGS, "-o", optimized, cwd=root, log=out / "optimization.log", strict=True)
        pin(optimized, "579f852342b8cf55acacea0c77811248c252243831b52878225988f5fa3920c0")
        require(abi(wabt, optimized, root) == (donor_imports, donor_exports - {("global", "__l1_remaining")}),
                "generated optimized module changed the donor ABI")
        wat, metered = (scratch / n for n in ("unmetered.wat", "metered.wat"))
        final = out / "highs-metered.wasm"
        run(wabt / "wasm2wat", "--enable-all", optimized, "-o", wat, cwd=root)
        counts = ast.literal_eval(run(sys.executable, "-BI", meter, wat, metered, cwd=root).decode())
        require(counts == {"functions": 32755, "loop_headers": 70176}, "metering coverage differs")
        run(wabt / "wat2wasm", "--enable-all", metered, "-o", final, cwd=root)
        run(wabt / "wasm-validate", "--enable-all", final, cwd=root)
        require(abi(wabt, final, root) == (donor_imports, donor_exports), "generated metered module changed donor ABI")
        require(final.stat().st_size == 31880986 and final.stat().st_size < CAP,
                "metered candidate size does not match/admit")
        pin(final, EXPECTED_WASM)
        pin(zip_dest, EXPECTED_ZIP)
        journal.update(state="built-validated-no-guest", wasm_sha256=EXPECTED_WASM, zip_sha256=EXPECTED_ZIP,
                       memory_max_mib=96, exact_donor_imports=True, **counts)
    except Exception as exc:
        journal.update(state="blocked", failure=f"{type(exc).__name__}: {exc}")
        raise
    finally:
        journal["ended_utc"] = datetime.now(timezone.utc).isoformat()
        write_synced(out / "terminal.json", (json.dumps(journal, indent=2) + "\n").encode())
    print("Exact rebuilt runtime pair validated. No guest started.")


if __name__ == "__main__":
    main()
