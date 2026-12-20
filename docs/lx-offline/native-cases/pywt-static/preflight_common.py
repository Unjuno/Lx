"""Compile the fixed PyWavelets 1.8 c-common object once, from the already verified CI cache."""
import argparse
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path, PurePosixPath
import re
import shlex
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "docs/lx-offline/legacy-native-api-closure/pywt-ci"))
import compile_one as tools
import upstream_source

QUTIP = "4ffd23648ae7b6dd583e9b250347494dd4d3a714f93a68fe3993ea95063cc318"
CLANG = "061f88b9f4c48f3742434c2513d5038ab7fa4dc27abff5cb13b5eaedcb51d6ea"
SCHEMA = "lx.pywt.common-object/v1"
READY = "one_pinned_c_common_object"
OBJECT = "c-common.o"
RECEIPT = "common-receipt.json"
LIMIT = 128 * 1024
COMMON_NAMES = {"size_log2", "dwt_buffer_length", "reconstruction_buffer_length", "idwt_buffer_length",
                "swt_buffer_length", "dwt_max_level", "swt_max_level"}
REQUIRED = {("pywt", "common.c"), ("pywt", "common.h"), ("cp_include", "Python.h"),
            ("cp_include", "structmember.h"), ("cp_target", "pyconfig.h")}
HEX = re.compile(r"[0-9a-f]{64}")


def need(ok, why):
    if not ok:
        raise ValueError(why)


def digest(p):
    with p.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def sdk_root(build):
    return build / "tools" / tools.SDK


def target_flags(build, ext):
    sdk = sdk_root(build)
    target = [sdk / "bin/clang", "--target=wasm32-wasip1", f"--sysroot={sdk / 'share/wasi-sysroot'}"]
    flags = ["-O2", "-DPY_EXTENSION", "-DHAVE_C99_COMPLEX", "-DCYTHON_CCOMPLEX=1",
             "-DNPY_NO_DEPRECATED_API=NPY_1_22_API_VERSION",
             f"-I{build / tools.W}", f"-I{build / tools.CP / 'Include'}", f"-I{build / tools.NPI}",
             f"-I{ext}", f"-I{ext / 'c'}"]
    return target, flags


def abi_view(build):
    lock = ROOT / "docs/lx-offline/qutip-compact/inputs.json"
    need(digest(lock) == QUTIP, "changed target header ABI manifest")
    pins = json.loads(lock.read_bytes())["toolchain"]
    rel = f"tools/{tools.SDK}"
    files = {f"{rel}/bin/clang": CLANG}
    for p in ("bin/clang++", "bin/llvm-nm", "lib/libLLVM.so", "lib/libclang-cpp.so"):
        files[f"{rel}/{p}"] = pins[f"{rel}/{p}"]
    files[tools.W + "/pyconfig.h"] = pins[tools.W + "/pyconfig.h"]
    dirs = [tools.NPI, tools.CP + "/Include", rel + "/share/wasi-sysroot/include", rel + "/lib/clang/23/include"]
    for name, expected in files.items():
        tools.verify_pin(name, expected, digest(build / name))
    for name in dirs:
        tools.verify_pin(name, pins[name], tools.tree_hash(build, name))
    # The fixed cold recipe appends the same flag to the same configuration files.
    configs = {}
    for n in ("clang.cfg", "clang++.cfg"):
        p = sdk_root(build) / "bin" / n
        need("-ffp-contract=off" in p.read_text().splitlines(), "missing expected SDK FP configuration")
        configs[n] = digest(p)
    return {"files": files, "header_trees": {name: pins[name] for name in dirs}, "sdk_configs": configs}


def dep_roots(build, ext):
    sdk = sdk_root(build)
    return {"pywt": ext / "c", "cp_include": build / tools.CP / "Include", "cp_target": build / tools.W,
            "numpy": build / tools.NPI, "sdk_include": sdk / "share/wasi-sysroot/include",
            "clang_include": sdk / "lib/clang/23/include"}


def dependency_path(domain, name, roots):
    q = PurePosixPath(name)
    need(domain in roots and q.parts and not q.is_absolute() and q.as_posix() == name
         and ".." not in q.parts and all(ord(c) > 32 and c != "\\" for c in name),
         "invalid c-common dependency path")
    base = roots[domain].resolve(strict=True)
    p = (base / q).resolve(strict=True)
    need(p.is_relative_to(base) and p.is_file(), "c-common dependency outside fixed tree")
    return p


def capture_dependencies(dep, obj, cwd, roots):
    need(dep.stat().st_size <= LIMIT, "c-common dependency record too large")
    target, sep, body = dep.read_text().replace("\\\n", " ").partition(":")
    need(sep and (cwd / target).resolve() == obj, "wrong c-common dependency target")
    deps = {}
    for name in shlex.split(body):
        path = (cwd / name).resolve(strict=True)
        matches = [(domain, path.relative_to(base.resolve()).as_posix()) for domain, base in roots.items()
                   if path.is_relative_to(base.resolve())]
        need(len(matches) == 1, "c-common dependency outside fixed tree")
        domain, relative = matches[0]
        deps[(domain, relative)] = digest(dependency_path(domain, relative, roots))
    need(REQUIRED <= deps.keys() and len(deps) <= 1024, "incomplete c-common dependencies")
    return [[a, b, d] for (a, b), d in sorted(deps.items())]


def object_info(obj):
    if obj.name == OBJECT:
        need(obj.is_file() and not obj.is_symlink() and 8 <= obj.stat().st_size <= LIMIT,
             "invalid c-common object file")
    raw = obj.read_bytes()
    sections = tools.custom_sections(raw)
    return {"object_bytes": len(raw), "object_sha256": sha256(raw).hexdigest(),
            "linking": "linking" in sections, "reloc_code": "reloc.CODE" in sections}


def admit_object(obj, nm, run, *, report=False):
    info = object_info(obj)
    common = obj.name == OBJECT
    if common and report:
        print(json.dumps({"state": "c_common_section_observation", **info}, sort_keys=True), flush=True)
    # Fixed LLVM 895aa2c writes no CODE relocation section for an empty list.
    # Its object reader uses linking metadata, and rejects malformed v2 indices.
    need(info["linking"] and (common or info["reloc_code"]), f"not a relocatable WASI object: {obj.name}")
    raw = run(nm, "--extern-only", "--defined-only", "--format=posix", obj, cwd=obj.parent, strict=common)
    symbols = raw.decode("ascii")
    if common:
        rows = [l.split() for l in symbols.splitlines() if l.strip()]
        need(len(rows) == len(COMMON_NAMES) and all(len(r) == 4 and r[1] == "T" and all(
             re.fullmatch(r"[0-9a-fA-F]+", s) for s in r[2:]) for r in rows)
             and {r[0] for r in rows} == COMMON_NAMES, "unexpected official c-common symbols")
    return symbols, info


def write_receipt(product, archive_sha, abi, dependencies, info):
    spec = {"schema": SCHEMA, "state": READY, "source_archive_sha256": archive_sha, "abi": abi,
            "dependencies": dependencies, **info}
    with (product / RECEIPT).open("x") as out:
        json.dump(spec, out, sort_keys=True)
        out.write("\n")
    return spec


def require_receipt(product):
    path = product / RECEIPT
    need(product.is_dir() and not product.is_symlink() and path.is_file()
         and not path.is_symlink() and 0 < path.stat().st_size <= LIMIT, "c-common receipt is missing or unsafe")
    spec = json.loads(path.read_bytes())
    info = object_info(product / OBJECT)
    need(type(spec) is dict and spec.keys() == (info.keys() | {"schema", "state", "source_archive_sha256",
         "abi", "dependencies"}) and spec["schema"] == SCHEMA and spec["state"] == READY
         and spec["linking"] is True and type(spec["reloc_code"]) is bool
         and type(spec["object_bytes"]) is int and all(spec[k] == value for k, value in info.items()),
         "c-common receipt does not match its object")
    need(type(spec["source_archive_sha256"]) is str and HEX.fullmatch(spec["source_archive_sha256"])
         and type(spec["abi"]) is dict and type(spec["dependencies"]) is list
         and len(spec["dependencies"]) <= 1024, "invalid c-common receipt provenance")
    return spec


def consume_common(product, archive_sha, abi, roots):
    spec = require_receipt(product)
    need(spec["source_archive_sha256"] == archive_sha, "c-common source archive differs")
    need(spec["abi"] == abi, "c-common preflight and cold target ABI differ")
    seen = set()
    for row in spec["dependencies"]:
        need(type(row) is list and len(row) == 3 and all(type(x) is str for x in row),
             "invalid c-common dependency receipt row")
        domain, name, pin = row
        key = (domain, name)
        need(key not in seen and HEX.fullmatch(pin)
             and digest(dependency_path(domain, name, roots)) == pin, "c-common dependency bytes differ")
        seen.add(key)
    need(REQUIRED <= seen, "incomplete c-common dependency receipt")
    return product / OBJECT, spec


def read_inputs(cache):
    slots = {}
    for name, pin in tools.subset().items():  # Original #202 public lock, not its network downloader.
        p = cache / name
        need(p.is_file() and not p.is_symlink() and digest(p) == pin["sha256"],
             f"missing or changed fixed preflight input: {name}")
        slots[name] = p
    receipt, leaves = upstream_source.official(cache / upstream_source.NAME)
    need(receipt == json.loads((cache / upstream_source.RECEIPT).read_bytes()),
         "preflight did not receive the already-admitted Wasiverse transport")
    return slots, leaves


def stage_recipes(up, leaves):
    for key, (mode, body) in sorted(leaves.items()):
        if key.split("/", 1)[0] not in ("scripts", "recipes"):
            continue
        need(mode in (b"100644", b"100755"), "unexpected link in fixed recipe input")
        path = up / key
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(body)
        path.chmod(0o755 if mode == b"100755" else 0o644)


def stage_wheels(pick, pylib):
    for tag in ("cython", "ninja", "pkgconf"):
        with ZipFile(pick(tag + "-")) as z:
            if tag == "cython":
                for name in z.namelist():
                    q = PurePosixPath(name)
                    need(not q.is_absolute() and ".." not in q.parts and "\\" not in name, "unsafe Cython wheel path")
                z.extractall(pylib)
            else:
                rows = [n for n in z.infolist() if n.filename.rsplit("/", 1)[-1] == tag and not n.is_dir()]
                need(len(rows) == 1, f"missing unique fixed {tag} tool")
                dst = pylib / ("bin/ninja" if tag == "ninja" else "pkgconf/.bin/pkgconf")
                dst.parent.mkdir(parents=True, exist_ok=True)
                with dst.open("xb") as fp:
                    fp.write(z.read(rows[0]))
                dst.chmod(0o755)


def stage_headers(room, cache):
    files, leaves = read_inputs(cache)
    up = room / "upstream-src"
    stage_recipes(up, leaves)
    del leaves

    def pick(prefix):
        hits = [p for n, p in files.items() if n.startswith(prefix)]
        need(len(hits) == 1, "ambiguous fixed preflight input")
        return hits[0]

    b = up / "build"
    t = b / "tools"
    pylib = t / "pylib"
    (pylib / "bin").mkdir(parents=True)
    for prefix, directory in ((tools.SDK, t), ("cpython-3.15.2+", t), (tools.CP + ".tar.", b),
                              (tools.NP + ".tar.", b), (tools.PYWT + ".tar.", room)):
        tools.unpack(pick(prefix), directory)
    stage_wheels(pick, pylib)
    cp, np, sdk = b / tools.CP, b / tools.NP, sdk_root(b)
    host = t / "python/bin/python3.15"
    lock = ROOT / "docs/lx-offline/qutip-compact/inputs.json"
    need(digest(lock) == QUTIP, "changed header toolchain lock")
    pins = json.loads(lock.read_bytes())["toolchain"]
    rel = "tools/" + tools.SDK
    for n in ("tools/python/bin/python3.15", "tools/python/lib/libpython3.15.so.1.0", "tools/pylib/cython.py",
              rel + "/bin/clang++", rel + "/bin/llvm-nm", rel + "/lib/libLLVM.so", rel + "/lib/libclang-cpp.so"):
        tools.verify_pin(n, pins[n], digest(b / n))
    tools.verify_pin("clang", CLANG, digest(sdk / "bin/clang"))
    for tree in (rel + "/share/wasi-sysroot/include", rel + "/lib/clang/23/include"):
        tools.verify_pin(tree, pins[tree], tools.tree_hash(b, tree))
    for n in ("clang.cfg", "clang++.cfg"):
        f = sdk / "bin" / n
        if "-ffp-contract=off" not in f.read_text().splitlines():
            with f.open("a") as fp:
                fp.write("\n-ffp-contract=off\n")
    cy = pylib / "bin/cython"
    cy.write_text(f"#!/bin/sh\nexec {shlex.quote(str(host))} {shlex.quote(str(pylib / 'cython.py'))} \"$@\"\n")
    cy.chmod(0o755)
    env = {"PATH": str(pylib / "bin") + ":/usr/bin:/bin", "HOME": str(room), "LANG": "C", "LC_ALL": "C",
           "TZ": "UTC", "TERM": "dumb", "SOURCE_DATE_EPOCH": "1767225600", "PYTHONHASHSEED": "0",
           "PYTHONDONTWRITEBYTECODE": "1", "UV_OFFLINE": "1", "PIP_NO_INDEX": "1", "WASI_SDK_PATH": str(sdk),
           "PYTHONPATH": str(pylib), "MAKEFLAGS": "-j2"}
    for source in (cp, np):
        tools.execute(["sh", up / "scripts/steps/apply_patches.sh", source,
                       up / "recipes/patches" / source.name], up, env)
    tools.verify_pin("CPython Include", pins[tools.CP + "/Include"], tools.tree_hash(b, tools.CP + "/Include"))

    print("c-common preflight: fixed CPython target configure; no Python target executable", flush=True)
    triple = tools.execute([host, "-IB", "-c",
        "import sys,sysconfig; assert sys.version_info[:3]==(3,15,2); print(sysconfig.get_config_var('BUILD_GNU_TYPE'))"],
        cp, env, capture_output=True, text=True).stdout.strip()
    need(re.fullmatch(r"x86_64-[a-z0-9_-]+", triple), "unexpected CPython build host")
    bridge = cp / "cross-build" / triple
    bridge.mkdir(parents=True)
    (bridge / "python").symlink_to(host)
    with (cp / "Modules/Setup.local").open("xb") as f:
        f.write(b"# Generated by Platforms/WASI .\n# Required to statically build extension modules.")
    tools.execute([host, "Platforms/WASI", "configure-host", "--host-runner=/bin/false", "--",
                   "--disable-test-modules", "--with-hash-algorithm=siphash13"],
                  cp, {**env, "PYTHONPATH": str(cp / "Lib")}, timeout=90)
    tools.execute(["make", "pybuilddir.txt"], b / tools.W, env)
    need(not (b / tools.W / "python.wasm").exists(), "unexpected target Python build")
    tools.verify_pin("target pyconfig.h", pins[tools.W + "/pyconfig.h"], digest(b / tools.W / "pyconfig.h"))

    print("c-common preflight: fixed NumPy include layout; no BLAS, extension or guest", flush=True)
    cross = b / "wasi-numpy.cross"
    cross.write_text((up / "recipes/wasi-numpy.cross").read_text().replace("@ROOT@", str(up)).replace("@SDK@", tools.SDK))
    npb = b / "numpy-build"
    empty = room / "pkgconf-empty"
    empty.mkdir()
    tools.execute([host, np / "vendored-meson/meson/meson.py", "setup", npb, "--wrap-mode=nodownload",
                   "--cross-file", cross, "--buildtype=release", "-Dblas=none", "-Dlapack=none",
                   "-Dallow-noblas=true", "-Duse-ilp64=false", "-Ddisable-optimization=true",
                   "-Ddisable-threading=true", "-Ddisable-highway=true", "-Ddisable-intel-sort=true",
                   "-Ddisable-svml=true", "-Dtest-simd=BASELINE"], np,
                  {**env, "PKG_CONFIG_PATH": "", "PKG_CONFIG_LIBDIR": str(empty)}, timeout=90)
    tools.execute([pylib / "bin/ninja", "-C", npb, "-j2", "numpy/_core/__multiarray_api.h",
                   "numpy/_core/__ufunc_api.h"], np, env)
    tools.numpy_headers(json.loads((npb / "meson-info/intro-install_plan.json").read_bytes()), npb, np, b / tools.NPI)
    return b, room / tools.PYWT, pick(tools.PYWT + ".tar.")


def strict_run(*args, cwd, strict):
    p = subprocess.run(list(map(str, args)), cwd=cwd, stdin=subprocess.DEVNULL,
                       capture_output=True, timeout=30)
    need(p.returncode == 0 and (not strict or not re.search(rb"(?i)warning:|error:", p.stdout + p.stderr)),
         f"{Path(args[0]).name} failed (code={p.returncode}, diagnostic_sha256={sha256(p.stderr).hexdigest()})")
    return p.stdout


def require_scope():
    need(1 <= len(os.sched_getaffinity(0)) <= 2, "preflight CPU affinity was not applied")
    net = {l.split(":", 1)[0].strip() for l in Path("/proc/net/dev").read_text().splitlines()[2:]}
    need(net <= {"lo"}, "preflight requires offline network namespace")
    c = next(line[3:] for line in Path("/proc/self/cgroup").read_text().splitlines() if line.startswith("0::"))
    g = Path("/sys/fs/cgroup") / c.lstrip("/")
    need((g / "memory.max").read_text().strip() == str(8 * (1 << 30))
         and (g / "memory.swap.max").read_text().strip() == "0", "preflight cgroup limit was not applied")


def prepare(cache, product):
    require_scope()  # Outer phase also checks the other network namespace and the job hard deadline.
    need(cache != product and not product.is_relative_to(cache), "preflight product must be separate from cache")
    product.mkdir(mode=0o700)
    with TemporaryDirectory(prefix="common-headers-", dir=product.parent) as tmp:
        build, pw, tar = stage_headers(Path(tmp), cache)
        ext = pw / "pywt/_extensions"
        abi = abi_view(build)
        target, flags = target_flags(build, ext)
        src, obj, dep = ext / "c/common.c", product / OBJECT, Path(tmp) / "c-common.d"
        strict_run(*target, "-std=gnu17", *flags, "-MD", "-MF", dep, "-c", src, "-o", obj, cwd=pw, strict=False)
        deps = capture_dependencies(dep, obj, pw, dep_roots(build, ext))
        _, info = admit_object(obj, sdk_root(build) / "bin/llvm-nm", strict_run, report=True)
        archive_sha = digest(tar)
    # A successful receipt exists only once the unique build and its cleanup have completed.
    write_receipt(product, archive_sha, abi, deps, info)
    require_receipt(product)
    print(json.dumps({"state": READY, **info, "header_dependencies": len(deps), "source_archive_sha256": archive_sha,
                      "target_pyconfig_sha256": abi["files"][tools.W + "/pyconfig.h"],
                      "numpy_include_tree_sha256": abi["header_trees"][tools.NPI],
                      "pywavelets_target_objects_compiled": 1, "pywavelets_final_link_count": 0, "wasi_guest_count": 0},
                     sort_keys=True), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("cache", type=Path)
    p.add_argument("product", type=Path)
    args = p.parse_args()
    prepare(args.cache.resolve(strict=True), args.product.resolve())


if __name__ == "__main__":
    main()
