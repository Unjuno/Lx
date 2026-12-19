"""One public-input WASI _pywt object, only in the explicitly selected GitHub CI job."""

import argparse
from hashlib import file_digest, sha1
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tarfile
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
import zipfile


HERE = Path(__file__).resolve().parent
LXO = HERE.parents[1]
UPSTREAM = "7fbabcec286837441dfa7a4ea160ee4bba7777b8"
SDK = "wasi-sdk-34.0-x86_64-linux"
CP = "Python-3.15.2"
NP = "numpy-2.5.4"
W = CP + "/cross-build/wasm32-wasip1"
NPI = "numpy-install/usr/local/lib/python3.15/site-packages/numpy/_core/include"
PYWT = "pywavelets-1.8.0"
PYX = "3ffe41359f5404b35741aa8f872672b3fd4bcde9"
HOSTS = {"github.com", "release-assets.githubusercontent.com", "objects.githubusercontent.com",
         "www.python.org", "files.pythonhosted.org"}
MIB = 1 << 20
LIMIT = 350 * MIB


def need(ok, message):
    if not ok:
        raise ValueError(message)


def digest(p):
    with p.open("rb") as f:
        return file_digest(f, "sha256").hexdigest()


def allowed(url):
    p = urlsplit(url)
    return p.scheme == "https" and p.hostname in HOSTS and not p.username and not p.password


class PublicRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        need(allowed(newurl), "non-public release redirect")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def subset():
    lock = LXO / "scipy-highs-milp/public-downloads.json"
    need(digest(lock) == "301ec5e88e402f7408ce62789b74fdaa1d98a7da06102616e9cb8dd39d48a34e",
         "wrong existing public download lock")
    value = json.loads(lock.read_bytes())
    need(value["upstream_commit"] == UPSTREAM, "unexpected public build recipe")
    items = value["archives"]
    prefixes = (SDK + ".tar.gz", "cpython-3.15.2+20261026-x86_64-", CP + ".tar.xz",
                NP + ".tar.gz", "cython-3.3.0-cp315-", "ninja-1.13.2-py3-none-",
                "pkgconf-3.0.7.post0-py3-none-")
    selected = {}
    for prefix in prefixes:
        matches = [name for name in items if name.startswith(prefix)]
        need(len(matches) == 1, f"expected one locked input: {prefix}")
        name = matches[0]
        selected[name] = items[name]
    selected[PYWT + ".tar.gz"] = {
        "url": "https://files.pythonhosted.org/packages/48/45/"
               "bfaaab38545a33a9f06c61211fc3bea2e23e8a8e00fedeb8e57feda722ff/pywavelets-1.8.0.tar.gz",
        "sha256": "f3800245754840adc143cbc29534a1b8fc4b8cff6e9d403326bd52b7bb5c35aa",
    }
    return selected


def fetch(directory):
    opener, total = build_opener(PublicRedirect()), 0
    out = {}
    for name, pin in subset().items():
        url = pin["url"]
        need(Path(name).name == name and allowed(url) and re.fullmatch("[0-9a-f]{64}", pin["sha256"]),
             "unsafe public download pin")
        path = directory / name
        need(not path.exists(), f"will not overwrite or refetch {name}")
        with opener.open(Request(url, headers={"User-Agent": "LX-PyWavelets-CI"}), timeout=60) as r:
            with path.open("xb") as f:
                while data := r.read(MIB):
                    total += len(data)
                    need(total <= LIMIT, "350 MiB archive budget exceeded")
                    f.write(data)
        need(digest(path) == pin["sha256"], f"archive hash mismatch: {name}")
        print(f"asset {name} {path.stat().st_size}B {pin['sha256']}", flush=True)
        out[name] = path
    return out


def execute(args, cwd, env, timeout=120, **options):
    return subprocess.run(list(map(str, args)), cwd=cwd, env=env, timeout=timeout, check=True, **options)


def unpack(path, dst):
    with tarfile.open(path) as f:
        f.extractall(dst, filter="data")


def tree_hash(root, rel):
    from hashlib import sha256
    h = sha256()
    for p in sorted((root / rel).rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts:
            need(p.resolve().is_relative_to(root), "a verified file escaped its tree")
            h.update(p.relative_to(root).as_posix().encode() + b"\0" + digest(p).encode() + b"\n")
    return h.hexdigest()


def verify_pin(name, expected, observed):
    if observed != expected:
        print(json.dumps({"status": "blocked_target_pin_mismatch", "asset": name,
                          "expected": expected, "observed": observed}, sort_keys=True), flush=True)
        raise ValueError(f"target ABI input differs: {name}")


def custom_sections(data):
    def u32(i, stop):
        value = 0
        for shift in range(0, 35, 7):
            need(i < stop, "truncated WASM LEB128")
            b = data[i]
            i += 1
            value |= (b & 127) << shift
            if b < 128:
                need(value <= 0xffffffff, "oversize WASM LEB128")
                return value, i
        raise ValueError("invalid WASM LEB128")

    need(data.startswith(b"\0asm\x01\0\0\0"), "wrong WASM object header")
    i, names = 8, set()
    while i < len(data):
        tag = data[i]
        size, start = u32(i + 1, len(data))
        i = start + size
        need(i <= len(data), "truncated WASM section")
        if tag == 0:
            length, start = u32(start, i)
            need(start + length <= i, "truncated WASM custom name")
            names.add(data[start:start + length].decode("utf-8"))
    return names


def numpy_headers(plan, build, source, dst):
    """Use the official Meson install plan but only copy actual include files."""
    count = 0
    for group in plan.values():
        for origin, spec in group.items():
            name = spec["destination"]
            mark = "/numpy/_core/include/"
            if mark not in name:
                continue
            tail = Path(name.split(mark, 1)[1])
            need(tail.parts and not tail.is_absolute() and ".." not in tail.parts, "bad header destination")
            source_file = Path(origin).resolve(strict=True)
            need(any(source_file.is_relative_to(p) for p in (build, source)), "non-target include source")
            dest = dst / tail
            dest.parent.mkdir(parents=True, exist_ok=True)
            with source_file.open("rb") as fp, dest.open("xb") as out:
                shutil.copyfileobj(fp, out)
            count += 1
    need(count >= 3, "incomplete header install plan")


def stage(checkout, work):
    env = {"PATH": "/usr/bin:/bin", "HOME": str(work), "LANG": "C", "LC_ALL": "C", "TZ": "UTC",
           "TERM": "dumb", "SOURCE_DATE_EPOCH": "1767225600", "PYTHONHASHSEED": "0",
           "PYTHONDONTWRITEBYTECODE": "1", "UV_OFFLINE": "1"}
    need(execute(["git", "rev-parse", "HEAD"], checkout, env, capture_output=True, text=True)
         .stdout.strip() == UPSTREAM, "wrong wasiverse revision")
    up = work / "wasiverse"
    up.mkdir()
    snapshot = work / "wasiverse.tar"
    with snapshot.open("xb") as fp:
        execute(["git", "archive", UPSTREAM], checkout, env, stdout=fp)
    unpack(snapshot, up)
    dl = work / "public"
    dl.mkdir()
    files = fetch(dl)
    b = up / "build"
    tools, pylib = b / "tools", b / "tools/pylib"
    (pylib / "bin").mkdir(parents=True)
    pick = lambda prefix: next(p for name, p in files.items() if name.startswith(prefix))
    for prefix, directory in [(SDK, tools), ("cpython-3.15.2+", tools),
                              (CP, b), (NP, b), (PYWT, work)]:
        unpack(pick(prefix), directory)
    for prefix in ("cython-", "ninja-", "pkgconf-"):
        with zipfile.ZipFile(pick(prefix)) as whl:
            if prefix == "cython-":
                for m in whl.namelist():
                    need(not Path(m).is_absolute() and ".." not in Path(m).parts, "bad Cython wheel member")
                whl.extractall(pylib)
            else:
                binary = prefix[:-1]
                matches = [m for m in whl.namelist() if m.rsplit("/", 1)[-1] == binary]
                need(len(matches) == 1, f"missing or ambiguous {binary} wheel binary")
                placed = pylib / ("bin/ninja" if binary == "ninja" else "pkgconf/.bin/pkgconf")
                placed.parent.mkdir(parents=True, exist_ok=True)
                placed.write_bytes(whl.read(matches[0]))
                placed.chmod(0o755)

    cp, np, sdk = b / CP, b / NP, tools / SDK
    host, clang, nm = tools / "python/bin/python3.15", sdk / "bin/clang", sdk / "bin/llvm-nm"
    env["PATH"] = str(pylib / "bin") + ":" + env["PATH"]
    env["PYTHONPATH"], env["WASI_SDK_PATH"] = str(pylib), str(sdk)
    launcher = pylib / "bin/cython"
    launcher.write_text(f"#!/bin/sh\nexec {shlex.quote(str(host))} {shlex.quote(str(pylib / 'cython.py'))} \"$@\"\n")
    launcher.chmod(0o755)
    for toolcfg in ("clang.cfg", "clang++.cfg"):
        cfg = sdk / "bin" / toolcfg
        if "-ffp-contract=off" not in cfg.read_text().splitlines():
            with cfg.open("a") as fp:
                fp.write("\n-ffp-contract=off\n")
    patch = up / "scripts/steps/apply_patches.sh"
    for tree in (cp, np):
        execute(["sh", patch, tree, up / "recipes/patches" / tree.name], up, env)
    ref = LXO / "qutip-compact/inputs.json"
    need(digest(ref) == "4ffd23648ae7b6dd583e9b250347494dd4d3a714f93a68fe3993ea95063cc318",
         "wrong public native compatibility manifest")
    pins = json.loads(ref.read_bytes())["toolchain"]
    for rel in ("tools/python/bin/python3.15", "tools/python/lib/libpython3.15.so.1.0",
                "tools/pylib/cython.py", f"tools/{SDK}/bin/clang++", f"tools/{SDK}/bin/llvm-nm"):
        need(digest(b / rel) == pins[rel], f"toolchain mismatch: {rel}")
    for rel in (CP + "/Include", f"tools/{SDK}/share/wasi-sysroot/include",
                f"tools/{SDK}/lib/clang/23/include"):
        need(tree_hash(b, rel) == pins[rel], f"header tree mismatch: {rel}")

    print("stage configure-cpython-target; no target Python build or execution", flush=True)
    args = [host, "-IB", "-c", "import sys,sysconfig; assert sys.version_info[:3]==(3,15,2);"
            "print(sysconfig.get_config_var('BUILD_GNU_TYPE'))"]
    triple = execute(args, cp, env, capture_output=True, text=True).stdout.strip()
    need(re.fullmatch(r"x86_64-[a-z0-9_-]+", triple) and triple != "wasm32-wasip1", "unexpected build triple")
    bridge = cp / "cross-build" / triple
    bridge.mkdir(parents=True)
    (bridge / "python").symlink_to(host)
    setup = cp / "Modules/Setup.local"
    need(not setup.exists(), "unexpected preexisting Setup.local")
    setup.write_bytes(b"# Generated by Platforms/WASI .\n# Required to statically build extension modules.")
    execute([host, "Platforms/WASI", "configure-host", "--host-runner=/bin/false", "--",
             "--disable-test-modules", "--with-hash-algorithm=siphash13"], cp,
            {**env, "PYTHONPATH": str(cp / "Lib")}, timeout=240)
    execute(["make", "pybuilddir.txt"], b / W, env)
    config = b / W / "pyconfig.h"
    verify_pin("target pyconfig.h", pins[W + "/pyconfig.h"],
               digest(config) if config.is_file() else "missing")
    need(not (b / W / "python.wasm").exists(), "unexpected target Python build")

    print("stage generate-original-numpy-headers; no BLAS or extension build", flush=True)
    cross = b / "wasi-numpy.cross"
    cross.write_text((up / "recipes/wasi-numpy.cross").read_text()
                     .replace("@ROOT@", str(up)).replace("@SDK@", SDK))
    npb = b / "numpy-build"
    empty = work / "pkgconf-empty"
    empty.mkdir()
    env["PKG_CONFIG_PATH"], env["PKG_CONFIG_LIBDIR"] = "", str(empty)
    execute([host, np / "vendored-meson/meson/meson.py", "setup", npb, "--wrap-mode=nodownload",
             "--cross-file", cross, "--buildtype=release", "-Dblas=none", "-Dlapack=none",
             "-Dallow-noblas=true", "-Duse-ilp64=false", "-Ddisable-optimization=true",
             "-Ddisable-threading=true", "-Ddisable-highway=true", "-Ddisable-intel-sort=true",
             "-Ddisable-svml=true", "-Dtest-simd=BASELINE"], np, env, timeout=240)
    execute([pylib / "bin/ninja", "-C", npb, "numpy/_core/__multiarray_api.h",
             "numpy/_core/__ufunc_api.h"], np, env)
    numpy_headers(json.loads((npb / "meson-info/intro-install_plan.json").read_bytes()), npb, np, b / NPI)
    verify_pin("target NumPy include tree", pins[NPI], tree_hash(b, NPI))

    print("stage genuinely compile one unchanged PyWavelets _pywt native module", flush=True)
    pw = work / PYWT
    ext = pw / "pywt/_extensions"
    source = ext / "_pywt.pyx"
    raw = source.read_bytes()
    need(sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest() == PYX, "wrong original _pywt.pyx")
    flags = [clang, "--target=wasm32-wasip1", f"--sysroot={sdk / 'share/wasi-sysroot'}"]
    execute(flags + ["-fsyntax-only", "-x", "c", "-"], pw, env, input="#include <complex.h>\ncomplex float z;\n", text=True)
    (ext / "config.pxi").write_text((ext / "config.pxi.in").read_text().replace("@have_c99_complex_cy@", "1"))
    c, obj, dep = work / "_pywt.c", work / "_pywt.o", work / "_pywt.d"
    execute([host, pylib / "cython.py", "-3", "--fast-fail", "-Xfreethreading_compatible=True",
             "--module-name", "pywt._extensions._pywt", "-I", np, "-I", pw, "-o", c, source], pw, env)
    execute(flags + ["-O2", "-std=c17", "-DPY_EXTENSION", "-DHAVE_C99_COMPLEX", "-DCYTHON_CCOMPLEX=1",
                      "-DNPY_NO_DEPRECATED_API=NPY_1_22_API_VERSION",
                      f"-I{b / W}", f"-I{cp / 'Include'}", f"-I{b / NPI}", f"-I{ext}", f"-I{ext / 'c'}",
                      "-MD", "-MF", dep, "-c", c, "-o", obj], pw, env)
    target, sep, dep_list = dep.read_text().replace("\\\n", " ").partition(":")
    need(sep and Path(target).resolve() == obj, "bad compiler dependency record")
    paths = {Path(x).resolve(strict=True) for x in shlex.split(dep_list)}
    required = {cp / "Include/Python.h", b / W / "pyconfig.h", b / NPI / "numpy/_numpyconfig.h"}
    need(required.issubset(paths) and all(p == c or any(p.is_relative_to(x) for x in
         (cp / "Include", b / W, b / NPI, ext / "c", sdk)) for p in paths), "wrong compiler include inputs")
    symbols = execute([nm, "--defined-only", "--format=posix", obj], work, env, capture_output=True, text=True).stdout
    inits = [l.split()[:2] for l in symbols.splitlines() if l.split() and l.split()[0].startswith("PyInit_")]
    data = obj.read_bytes()
    need({"linking", "reloc.CODE"} <= custom_sections(data), "not a relocatable WASM code object")
    need(inits == [["PyInit__pywt", "T"]], "missing strong _pywt initializer")
    print(json.dumps({"status": "one_target_object", "bytes": len(data), "sha256": digest(obj),
                      "pyconfig_sha256": pins[W + "/pyconfig.h"], "numpy_include_tree_sha256": pins[NPI],
                      "init": "PyInit__pywt", "pywt_links": 0, "wasi_guests": 0, "sites_calls": 0}, sort_keys=True))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--plan", action="store_true", help="report the selected pinned asset metadata, no network")
    p.add_argument("--wasiverse", type=Path)
    p.add_argument("--output", type=Path)
    args = p.parse_args()
    if args.plan:
        print(json.dumps({"archives": subset(), "max_archive_bytes": LIMIT}, indent=2))
        return
    need(os.environ.get("GITHUB_ACTIONS") == "true", "native build is only enabled in GitHub CI")
    need(args.wasiverse and args.output, "supply pinned wasiverse checkout and a fresh output")
    root = args.output.resolve()
    need(" " not in str(root) and shutil.disk_usage(root.parent).free >= 5 << 30, "insufficient clean work space")
    root.mkdir(exist_ok=False)
    stage(args.wasiverse.resolve(strict=True), root)


if __name__ == "__main__":
    main()
