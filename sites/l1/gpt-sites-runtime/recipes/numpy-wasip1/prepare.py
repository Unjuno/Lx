#!/usr/bin/env python3
"""Offline source/derived-artifact preflight. No subprocess, network or writes."""
import argparse
import hashlib
import json
import os
import posixpath
import re
import stat
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MAX_SOURCE = 2 * 1024 * 1024
MAX_DERIVED = 4 * 1024 * 1024


class Hold(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise Hold(message)


def pin(data):
    return [len(data), hashlib.sha256(data).hexdigest()]


def canonical(path, directory=False):
    p = Path(path).absolute()
    require(p.resolve(strict=True) == p, "noncanonical path: " + p.name)
    mode = p.lstat().st_mode
    require(stat.S_ISDIR(mode) if directory else stat.S_ISREG(mode), "unexpected file kind")
    return p


def relative(root, name):
    require(isinstance(name, str) and not name.startswith("/") and "\\" not in name
            and all(x not in ("", ".", "..") for x in name.split("/")), "unsafe relative path")
    p = root / name
    require(p.resolve(strict=True) == p and root in p.parents, "noncanonical source/output path")
    require(stat.S_ISREG(p.lstat().st_mode), "regular file required")
    return p


def stamp(z):
    return (z.st_dev, z.st_ino, z.st_mode, z.st_uid, z.st_gid,
            z.st_nlink, z.st_size, z.st_mtime_ns, z.st_ctime_ns)


def read_bounded(path, limit):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    try:
        z = os.fstat(fd)
        require(stat.S_ISREG(z.st_mode) and z.st_size <= limit and stamp(z) == stamp(path.lstat()), "file cap/current identity")
        b = bytearray()
        while len(b) < z.st_size:
            q = os.read(fd, min(65536, z.st_size - len(b)))
            require(q, "short file")
            b.extend(q)
        require(os.read(fd, 1) == b"" and stamp(os.fstat(fd)) == stamp(z) == stamp(path.lstat()), "file changed")
        return bytes(b)
    finally:
        os.close(fd)


def checked(root, name, expected, limit=MAX_SOURCE):
    b = read_bounded(relative(root, name), limit)
    require(pin(b) == expected, "pin mismatch: " + name)
    return b


def load_profile():
    p = json.loads((HERE / "profile.json").read_text(encoding="utf-8"))
    require(p["schema"] == "lx.numpy226-wasip1-consumer-header-profile/v1"
            and p["target"] == "wasm32-wasip1" and p["numpyVersion"] == "2.2.6", "profile")
    require(len(p["targetProbe"]["fields"]) == 20 and len(p["installedHeaders"]) == 25
            and len(p["codegenInputs"]) == 59, "profile roster")
    checked(HERE, p["targetProbe"]["source"], p["targetProbe"]["pin"])
    checked(HERE, p["consumer"]["source"], p["consumer"]["pin"])
    return p


def check_archive(profile, archive):
    p = canonical(archive)
    expected = profile["upstream"]["archive"]
    h = hashlib.sha256()
    b = hashlib.blake2b(digest_size=32)
    total = 0
    fd = os.open(p, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    try:
        z = os.fstat(fd)
        require(stat.S_ISREG(z.st_mode) and z.st_size == expected["bytes"]
                and stamp(z) == stamp(p.lstat()), "archive size/current identity")
        while total < z.st_size:
            block = os.read(fd, min(1024 * 1024, z.st_size - total))
            require(block, "short archive")
            total += len(block)
            h.update(block)
            b.update(block)
        require(os.read(fd, 1) == b"" and stamp(os.fstat(fd)) == stamp(z) == stamp(p.lstat()), "archive changed")
    finally:
        os.close(fd)
    require(total == expected["bytes"] and h.hexdigest() == expected["sha256"]
            and b.hexdigest() == expected["blake2b_256"], "archive digest")
    return {"bytes": total, "sha256": h.hexdigest(), "blake2b_256": b.hexdigest()}


def cpu_derivative(stock, profile):
    row = profile["cpuHeader"]
    require(pin(stock) == row["stockPin"], "stock CPU header pin")
    require(hashlib.sha1(b"blob " + str(len(stock)).encode() + b"\0" + stock).hexdigest()
            == row["gitBlobSHA1"], "stock CPU Git identity")
    # Stock branch already identifies Emscripten as WebAssembly.
    # Add a separate genuine WASI branch; do not impersonate Emscripten.
    match = list(re.finditer(rb"(?m)^#elif defined\(__EMSCRIPTEN__\)\n(?:[^\n]*\n){0,4}?    #define NPY_CPU_WASM\n", stock))
    new = row["newBranch"].encode()
    require(len(match) == 1 and new not in stock, "CPU branch anchor")
    i = match[0].end()
    derived = stock[:i] + new + stock[i:]
    require(derived[:i] + derived[i + len(new):] == stock, "CPU inverse")
    require(pin(derived) == row["derivedPin"], "derived CPU pin")
    return derived


def source_preflight(profile, source):
    root = canonical(source, directory=True)
    for row in profile["sourceAnchors"]:
        checked(root, row["path"], row["pin"])
    for name in profile["noticePaths"]:
        relative(root, name)  # notices required, not inferred to match a different release
    cpu_derivative(checked(root, profile["cpuHeader"]["path"], profile["cpuHeader"]["stockPin"]), profile)
    expected = {row["source"] for row in profile["installedHeaders"]} | set(profile["codegenInputs"])
    for name in expected:
        relative(root, name)
    # Reproduce the stock conv_template include closure for .src inputs:
    # only relative existing paths under the official _core/src tree may join.
    include_re = re.compile(r"^#include\s*['\"]([\w\d./\\]+[.]src)['\"]", re.I)
    visited, active, edges = set(), set(), []
    total = 0

    def visit(name):
        nonlocal total
        if name in visited:
            return
        require(name not in active and len(active) < 32 and len(visited) < 128, "recursive source closure bound")
        active.add(name)
        data = read_bounded(relative(root, name), MAX_SOURCE)
        total += len(data)
        require(total <= 24 * 1024 * 1024, "source closure byte cap")
        for line in data.decode("utf-8", "strict").splitlines():
            m = include_re.match(line)
            if not m:
                continue
            rel = m.group(1)
            require(not rel.startswith("/") and "\\" not in rel, "relative .src include required")
            dest = posixpath.normpath(posixpath.join(posixpath.dirname(name), rel))
            require(dest.startswith("numpy/_core/src/") and
                    all(x not in ("", ".", "..") for x in dest.split("/")), ".src include escape")
            path = root / dest
            require(path.resolve() == path, "noncanonical .src path")
            exists = path.exists()
            edges.append({"from": name, "to": dest, "exists": exists})
            require(len(edges) <= 128, ".src edge cap")
            if exists:
                relative(root, dest)
                visit(dest)
        active.remove(name)
        visited.add(name)

    for name in profile["codegenInputs"]:
        if name.endswith((".c.src", ".h.src")):
            visit(name)
    return {"sourceAnchors": len(profile["sourceAnchors"]), "selectedHeaderAndCodegenPaths": len(expected),
            "templateClosureFiles": len(visited), "templateClosureReadBytes": total, "templateEdges": edges,
            "noticePathsPresent": len(profile["noticePaths"]),
            "allExtractedSourceBytesVerified": False}


def parse_probe_ir(ir, profile):
    text = ir.decode("utf-8", "strict")
    triple = re.findall(r'^target triple = "([^"]+)"$', text, re.M)
    layout = re.findall(r'^target datalayout = "([^"]+)"$', text, re.M)
    require(triple == [profile["targetProbe"]["expectedTriple"]] and len(layout) == 1
            and layout[0].startswith("e-") and "p:32:32" in layout[0], "target IR triple/layout")
    rows = re.findall(r"^@lx_numpy_target_values = .*?constant \[20 x i32\] \[(.*?)\]", text, re.M)
    require(len(rows) == 1, "actual target constant row")
    items = rows[0].split(", ")
    require(len(items) == 20 and all(re.fullmatch(r"i32 [0-9]+", x) for x in items), "target constant fields")
    values = dict(zip(profile["targetProbe"]["fields"], [int(x[4:]) for x in items]))
    require(values == profile["targetProbe"]["expectedValues"], "target ABI values differ")
    return values


def render_config(template, values, profile):
    vals = {k: str(v) for k, v in values.items() if k.startswith("NPY_SIZEOF_")}
    vals.update({
        "NPY_HAVE_ENDIAN_H": "1" if values["endian_header"] else None,
        "NPY_NO_SMP": "1" if profile["config"]["disableThreading"] else "0",
        "NPY_VISIBILITY_HIDDEN": '__attribute__((visibility("hidden")))' if values["visibility_hidden"] else "",
        "NPY_ABI_VERSION": profile["config"]["ABI"],
        "NPY_API_VERSION": profile["config"]["API"],
    })
    seen = set()

    def replace(m):
        k = m.group(1)
        require(k in vals and k not in seen, "unexpected/duplicate stock template field")
        seen.add(k)
        v = vals[k]
        return "/* #undef " + k + " */" if v is None else "#define " + k + (" " + v if v else "")

    result = re.sub(r"^#mesondefine ([A-Z_0-9]+)$", replace,
                    template.decode("utf-8", "strict"), flags=re.M).encode()
    require(seen == set(vals) and b"#mesondefine" not in result, "incomplete stock template")
    return result


def render_headers(profile, source, probe_ir):
    root = canonical(source, directory=True)
    values = parse_probe_ir(read_bounded(canonical(probe_ir), MAX_DERIVED), profile)
    template = checked(root, profile["template"],
                       next(x["pin"] for x in profile["sourceAnchors"] if x["path"] == profile["template"]))
    config = render_config(template, values, profile)
    require(pin(config) == profile["config"]["expectedPin"], "rendered profile config pin")
    stock = checked(root, profile["cpuHeader"]["path"], profile["cpuHeader"]["stockPin"])
    cpu = cpu_derivative(stock, profile)
    return {"files": {"include/numpy/_numpyconfig.h": config.decode("utf-8"),
                      "include/numpy/npy_cpu.h": cpu.decode("utf-8")},
            "pins": {"include/numpy/_numpyconfig.h": pin(config), "include/numpy/npy_cpu.h": pin(cpu)},
            "upstreamLicense": profile["upstream"]["license"], "noticePaths": profile["noticePaths"],
            "writePerformed": False, "currentCompilationPerformed": False}


def verify_derived(profile, source, probe_ir, derived, object_path=None):
    root = canonical(source, directory=True)
    out = canonical(derived, directory=True)
    require(root != out and root not in out.parents and out not in root.parents, "source/output overlap")
    values = parse_probe_ir(read_bounded(canonical(probe_ir), MAX_DERIVED), profile)
    template = checked(root, profile["template"],
                       next(x["pin"] for x in profile["sourceAnchors"] if x["path"] == profile["template"]))
    config = render_config(template, values, profile)
    require(pin(config) == profile["config"]["expectedPin"], "rendered profile config pin")
    require(checked(out, "include/numpy/_numpyconfig.h", profile["config"]["expectedPin"]) == config,
            "derived config content")
    stock = checked(root, profile["cpuHeader"]["path"], profile["cpuHeader"]["stockPin"])
    cpu = cpu_derivative(stock, profile)
    require(checked(out, "include/numpy/npy_cpu.h", profile["cpuHeader"]["derivedPin"])
            == cpu, "CPU derivative content")
    installed_bytes = 0
    expected_headers = {"include/numpy/_numpyconfig.h"}
    for row in profile["installedHeaders"]:
        src, dest = row["source"], row["dest"]
        require(src.startswith("numpy/_core/include/numpy/") and dest.startswith("include/numpy/"),
                "stock header namespace")
        data = cpu if src == profile["cpuHeader"]["path"] else read_bounded(relative(root, src), MAX_SOURCE)
        installed_bytes += len(data)
        require(installed_bytes <= 16 * 1024 * 1024 and dest not in expected_headers, "stock header aggregate/roster")
        expected_headers.add(dest)
        if src == profile["cpuHeader"]["path"]:
            require(dest == "include/numpy/npy_cpu.h", "CPU derivative destination")
        else:
            require(checked(out, dest, pin(data)) == data, "installed stock header copy: " + dest)
    for name, expected in profile["generatedAPI"].items():
        b = checked(out, "generated/" + name, expected)
        if name.endswith(".h"):
            dest = "include/numpy/" + name
            require(dest not in expected_headers, "generated header duplicates stock")
            expected_headers.add(dest)
            require(checked(out, dest, expected) == b, "generated header copy")
    include_root = canonical(out / "include", directory=True)
    expected_dirs = {"include"}
    for p in expected_headers:
        d = posixpath.dirname(p)
        while d:
            expected_dirs.add(d)
            d = posixpath.dirname(d)
    seen_files, seen_dirs = set(), set()
    for rt, ds, fs in os.walk(include_root, followlinks=False):
        p = Path(rt)
        rel = p.relative_to(out).as_posix()
        require(rel in expected_dirs and p.resolve(strict=True) == p, "derived include directory roster")
        seen_dirs.add(rel)
        for name in ds:
            require(stat.S_ISDIR((p / name).lstat().st_mode), "derived include symlink/special directory")
        for name in fs:
            f = p / name
            relfile = f.relative_to(out).as_posix()
            require(relfile in expected_headers and stat.S_ISREG(f.lstat().st_mode), "unexpected derived include file")
            seen_files.add(relfile)
    require(seen_files == expected_headers and seen_dirs == expected_dirs, "derived include namespace incomplete")
    object_exact = False
    if object_path is not None:
        b = read_bounded(canonical(object_path), MAX_DERIVED)
        require(b[:8] == b"\x00asm\x01\x00\x00\x00", "not a Wasm object")
        require(pin(b) == profile["consumer"]["expectedObjectPin"],
                "different consumer object: new independent typed proof required")
        object_exact = True
    return {"targetValues": values, "configPin": pin(config), "generatedAPIExact": True,
            "cpuInverseVerified": True, "installedStockHeadersVerifiedAgainstSuppliedSource": True,
            "installedStockHeaderCount": len(profile["installedHeaders"]), "installedStockHeaderBytes": installed_bytes,
            "derivedIncludeNamespaceFiles": len(expected_headers), "exactPreviouslyTypedConsumerObject": object_exact,
            "currentCompilationPerformed": False, "sameAttemptCustodyProven": False,
            "targetRuntimeImport": False, "fullNumPyBuild": False, "link": False, "guest": False}


def plan(profile):
    driver = ["<sdk>/bin/clang-23", "--target=wasm32-wasip1", "--no-default-config",
              "--sysroot=<sdk>/share/wasi-sysroot", "-resource-dir", "<sdk>/lib/clang/23",
              "-I", "<cpython-target-config>", "-I", "<cpython-source>/Include"]
    return {
        "target": profile["target"], "stages": [
            {"role": "target-abi-probe", "argv": driver + ["-x", "c", "-S", "-emit-llvm", "-O0",
                "-Werror=attributes", "-MD", "-MF", "<probe>.d", "<recipe>/probe.c", "-o", "<probe>.ll"]},
            {"role": "selected-source-copy", "sourceInputs": profile["codegenInputs"],
             "headerCopy": profile["installedHeaders"], "baseSelectedPaths": 88,
             "noticePaths": profile["noticePaths"], "recursiveTemplateIncludes": True},
            {"role": "target-public-config", "template": profile["template"], "actualProbeRequired": True,
             "cpuDerivative": "genuine WASI branch, exact inverse, no Emscripten impersonation"},
            {"role": "stock-multiarray-codegen", "argv": ["<host-python3.13>", "-E", "-B", "-S",
                "<selected-src>/numpy/_core/code_generators/generate_numpy_api.py", "-o", "<generated>"]},
            {"role": "stock-ufunc-codegen", "argv": ["<host-python3.13>", "-E", "-B", "-S",
                "<selected-src>/numpy/_core/code_generators/generate_ufunc_api.py", "-o", "<generated>"]},
            {"role": "target-consumer-compile-only", "argv": driver + ["-I", "<derived>/include", "-x", "c",
                "-O0", "-Werror=implicit-function-declaration", "-Werror=incompatible-pointer-types",
                "-MD", "-MF", "<consumer>.d", "-c", "<recipe>/consumer.c", "-o", "<consumer>.o"]},
        ], "automaticExecution": False, "runtimeImport": False, "fullNumPyBuild": False,
        "link": False, "guest": False, "siteActivation": False,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="action", required=True)
    sub.add_parser("plan")
    sp = sub.add_parser("preflight")
    sp.add_argument("--archive", required=True)
    sp.add_argument("--source", required=True)
    rh = sub.add_parser("render-headers")
    rh.add_argument("--source", required=True)
    rh.add_argument("--probe-ir", required=True)
    vd = sub.add_parser("verify-derived")
    vd.add_argument("--source", required=True)
    vd.add_argument("--probe-ir", required=True)
    vd.add_argument("--derived", required=True)
    vd.add_argument("--consumer-object")
    args = ap.parse_args(argv)
    try:
        p = load_profile()
        if args.action == "plan":
            result = plan(p)
        elif args.action == "preflight":
            result = {"archive": check_archive(p, args.archive), "source": source_preflight(p, args.source),
                      "currentCompilationPerformed": False}
        elif args.action == "render-headers":
            result = render_headers(p, args.source, args.probe_ir)
        else:
            result = verify_derived(p, args.source, args.probe_ir, args.derived, args.consumer_object)
        print(json.dumps({"GO": True, "result": result}, sort_keys=True, ensure_ascii=True))
        return 0
    except (Hold, OSError, UnicodeError, KeyError, TypeError, ValueError) as e:
        print(json.dumps({"GO": False, "reason": str(e)}, ensure_ascii=True), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
