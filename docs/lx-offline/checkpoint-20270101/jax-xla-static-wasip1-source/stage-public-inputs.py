#!/usr/bin/env python3
"""Inactive public-only staging helper for the selected CP315 aggregate smoke.

Inputs must come from the separately approved exact SDK/source/configure
measurements. This helper never downloads, builds, runs a guest, or claims
actual EH/ABI/fit. Use only fresh generated public staging roots.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import subprocess

JAX_COMMIT = "c8032a9904eeb2410995425f817929f507fe22d5"
SDK_SOURCE_COMMIT = "5a0bf653a1a06e1c18867567c5937006d3394a69"
CP_COMMIT = "5e58eaad7c58df58dfa8ea549c87996e01dd1077"

def require(cond, code):
    if not cond:
        raise RuntimeError(code)

def pin(path):
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            size += len(chunk)
            digest.update(chunk)
    return [size, digest.hexdigest()]

def under(path, root):
    resolved = path.resolve(strict=True)
    require(resolved == root or root in resolved.parents, "path-escape")
    return resolved

def write_new(path, data):
    require(not path.exists() and not path.is_symlink(), "already-present")
    with path.open("xb") as f:
        f.write(data)

def stat_tuple(path):
    st = path.lstat()
    return (st.st_dev, st.st_ino, st.st_mode, st.st_size,
            st.st_mtime_ns, st.st_ctime_ns)

def copy_regular(src, dest):
    require(src.is_file() and not src.is_symlink(), "nonregular-source")
    require(not dest.exists() and not dest.is_symlink(), "existing-output")
    old_stat = stat_tuple(src)
    before = pin(src)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with src.open("rb") as inp, dest.open("xb") as out:
        shutil.copyfileobj(inp, out, length=1024 * 1024)
    require(before == pin(src) == pin(dest) and
            old_stat == stat_tuple(src), "copy-pin")

def load_json(path):
    require(path.is_file() and not path.is_symlink() and
            path.stat().st_size <= 1024 * 1024, "invalid-proof-file")
    return json.loads(path.read_text(encoding="utf-8"))

def q(value):
    return json.dumps(value)

def materialize_toolchain(sdk, proof, config_src, eh_proven):
    sdk = sdk.resolve(strict=True)
    require(eh_proven, "no-separately-qualified-standard-EH")
    # This is a replay of actual selected public tool/metadata evidence, never
    # a claim that the input JSON alone authorizes an EH run.
    defined = {k: proof.get(k) for k in (
        "actualSdkMajor", "actualTargetTriple", "actualTargetPointerBytes",
        "actualWasip1Macro", "actualSDKArchivePin", "actualSDKSourceCommit",
        "actualCompileDriver", "actualLinkDriver",
    )}
    require(defined == {
        "actualSdkMajor": 34,
        "actualTargetTriple": "wasm32-wasip1",
        "actualTargetPointerBytes": 4,
        "actualWasip1Macro": True,
        "actualSDKArchivePin": [192383077, "b761e3a0721dbae9c09a0059e5fdb2bf917d1b4a8a7b430fb3b5aafb0984b2c4"],
        "actualSDKSourceCommit": SDK_SOURCE_COMMIT,
        "actualCompileDriver": "clang++",
        "actualLinkDriver": "clang++",
    }, "sdk-target-proof")
    tools = {
        key: under(sdk / "bin" / name, sdk)
        for key, name in {
            "clang": "clang", "clangxx": "clang++", "ld": "wasm-ld",
            "ar": "llvm-ar", "nm": "llvm-nm", "objdump": "llvm-objdump",
            "strip": "llvm-strip",
        }.items()
    }
    for key, tool in tools.items():
        require(tool.is_file() and proof["actualToolPins"][key] == pin(tool),
                "sdk-tool-pin")
    sysroot = under(sdk / "share" / "wasi-sysroot", sdk)
    includes = [
        str(under(Path(p), sdk)) for p in proof["actualCompilerBuiltinIncludes"]
    ]
    require(includes and len(includes) == len(set(includes)) and
            all(Path(p).is_dir() for p in includes), "sdk-include-list")
    require(pin(config_src) == proof["actualToolchainConfigSourcePin"],
            "config-source-pin")
    write_new(sdk / "WORKSPACE", b'workspace(name = "lx_wasi_sdk34")\n')
    copy_regular(config_src, sdk / "cc_toolchain_config.bzl")

    lines = [
        'load(":cc_toolchain_config.bzl", "lx_wasip1_config")',
        'package(default_visibility = ["//visibility:public"])',
        'filegroup(name = "empty")',
        'filegroup(name = "sdk_files", srcs = glob(["bin/**", "lib/**",'
        ' "share/**", "include/**"], allow_empty = False))',
        'lx_wasip1_config(',
        '    name = "config",',
    ]
    for key, tool in tools.items():
        # Keep normalized actual public paths; never substitute host tools.
        # clang/clang++ driver aliases must be preserved (driver behavior).
        alias = sdk / "bin" / {
            "clang": "clang", "clangxx": "clang++", "ld": "wasm-ld",
            "ar": "llvm-ar", "nm": "llvm-nm", "objdump": "llvm-objdump",
            "strip": "llvm-strip",
        }[key]
        lines.append(f"    {key} = {q(str(alias))},")
    lines.extend([
        f"    sysroot = {q(str(sysroot))},",
        f"    include_dirs = {q(includes)},",
        '    eh_capability_receipt_verified = True,',
        ')',
        'cc_toolchain(',
        '    name = "cc",',
        '    all_files = ":sdk_files",',
        '    compiler_files = ":sdk_files",',
        '    linker_files = ":sdk_files",',
        '    dwp_files = ":empty",',
        '    objcopy_files = ":empty",',
        '    strip_files = ":empty",',
        '    supports_param_files = 1,',
        '    toolchain_config = ":config",',
        '    toolchain_identifier = "lx-wasi-sdk34-p1-static",',
        ')',
        'platform(name = "wasip1", constraint_values = [',
        '    "@platforms//cpu:wasm32", "@platforms//os:wasi",',
        '])',
        'toolchain(',
        '    name = "wasip1_cc",',
        '    exec_compatible_with = ["@platforms//cpu:x86_64",'
        ' "@platforms//os:linux"],',
        '    target_compatible_with = ["@platforms//cpu:wasm32",'
        ' "@platforms//os:wasi"],',
        '    toolchain = ":cc",',
        '    toolchain_type = "@bazel_tools//tools/cpp:toolchain_type",',
        ')',
    ])
    write_new(sdk / "BUILD.bazel", ("\n".join(lines) + "\n").encode())

def stage_cp315(cp_src, cp_build, repo, proof, sdk):
    cp_src = cp_src.resolve(strict=True)
    cp_build = cp_build.resolve(strict=True)
    sdk = sdk.resolve(strict=True)
    require(not repo.exists(), "cp-repo-present")
    require(proof["actualTargetTriple"] == "wasm32-wasip1" and
            proof["actualCPythonCommit"] == CP_COMMIT and
            proof["actualPointerBytes"] == 4 and
            proof["actualStaticTargetArchiveAllObjectMembersWasm32"] is True,
            "cp-target-proof")
    pyconfig = cp_build / "pyconfig.h"
    archive = cp_build / "libpython3.15.a"
    require(pin(pyconfig) == proof["actualTargetPyconfigPin"] and
            pin(archive) == proof["actualTargetArchivePin"], "cp-target-pin")
    require(re.search(r"^#define SIZEOF_VOID_P 4\s*$",
                      pyconfig.read_text(), re.M), "cp-target-ptr")
    patchlevel = (cp_src / "Include/patchlevel.h").read_text()
    for name, v in (("PY_MAJOR_VERSION",3),("PY_MINOR_VERSION",15),
                    ("PY_MICRO_VERSION",2)):
        require(re.search(rf"^#define\s+{name}\s+{v}\s*$", patchlevel, re.M),
                "cp-version")
    with archive.open("rb") as fd:
        require(fd.read(8) == b"!<arch>\n", "cp-archive-magic")
    flags = proof["actualExactTargetLinkFlags"]
    require(isinstance(flags, list) and all(isinstance(x,str) for x in flags),
            "cp-link-flags")
    # No guessing or dropping generated flags. Actual expanded Makefile
    # source witness and final aquery must independently rejoin this list.
    for x in flags:
        require(x and "\x00" not in x and "\n" not in x and
                not any(t in x for t in ("allow-undefined","-shared","-pthread",
                                         "-flto","reactor","--export-all")),
                "unsupported-cp-link-flag")
        if x.startswith("-L/") or x.startswith("/"):
            require(under(Path(x[2:] if x.startswith("-L") else x), sdk),
                    "nonsdk-target-library")
    repo.mkdir()
    count = 0
    for src in sorted((cp_src / "Include").rglob("*.h")):
        rel = src.relative_to(cp_src)
        under(src, cp_src)
        copy_regular(src, repo / rel)
        count += 1
    require(count > 0, "no-cp-headers")
    copy_regular(pyconfig, repo / "pyconfig.h")
    copy_regular(archive, repo / "libpython3.15.a")
    write_new(repo / "WORKSPACE", b'workspace(name = "lx_cp315_wasip1")\n')
    build = (
        'package(default_visibility = ["//visibility:public"])\n'
        'cc_library(name = "python_headers", hdrs = glob(["Include/**/*.h"])'
        ' + ["pyconfig.h"], includes = ["Include", "."])\n'
        'cc_import(name = "python_archive", static_library = "libpython3.15.a")\n'
        'cc_library(name = "python_static", deps = [":python_archive",'
        ' ":python_headers"], linkopts = ' + q(flags) + ')\n'
    )
    write_new(repo / "BUILD.bazel", build.encode())

def load_stock_version_with_one_git(version, jax_src, proof):
    """One actual stock version.py import-time git metadata child.
    A separately selected no-network family guard must attest its actual
    process identity, limits and direct known release. No compile or fallback
    credit. This local child is never a hidden side effect.
    """
    require(proof.get("actualJaxCommit") == JAX_COMMIT and
            proof.get("actualJaxSourceRootVerified") is True,
            "stock-git-source-proof")
    git = Path(proof["actualGitToolPath"])
    require(git.is_absolute() and git.resolve(strict=True) == git and
            git.is_file() and not git.is_symlink() and
            pin(git) == proof["actualGitToolPin"], "stock-git-tool-proof")
    records = []
    invocation_violation = False
    original = subprocess.Popen
    expected_args = ["git","show","-s","--format=%at-%h","HEAD"]
    expected_cwd = version.resolve(strict=True).parent
    require(expected_cwd == jax_src / "jax", "stock-git-cwd")
    class ExactGitProc:
        def __init__(self, p, row):
            self.p = p
            self.row = row
        def communicate(self):
            try:
                out, err = self.p.communicate(timeout=5)
            except subprocess.TimeoutExpired:
                self.row["timeout"] = True
                self.p.kill()
                self.p.communicate(timeout=5)
                self.row["returncode"] = self.p.returncode
                self.row["knownDirectWait"] = self.p.returncode is not None
                raise RuntimeError("stock-git-timeout")
            self.row["returncode"] = self.p.returncode
            self.row["knownDirectWait"] = self.p.returncode is not None
            match = re.fullmatch(rb"[0-9]{1,12}-([0-9a-f]{7,40})\n", out)
            require(self.p.returncode == 0 and len(out) <= 64 and len(err) == 0 and
                    match is not None and JAX_COMMIT.startswith(match[1].decode("ascii")),
                    "stock-git-result")
            self.row["exactCommitPrefix"] = True
            return out, err
    def checked_popen(args, **kw):
        nonlocal invocation_violation
        valid = (not records and args == expected_args and
                set(kw) == {"cwd","stdout","stderr"} and
                Path(kw["cwd"]).resolve(strict=True) == expected_cwd and
                kw["stdout"] == subprocess.PIPE and kw["stderr"] == subprocess.PIPE)
        if not valid:
            invocation_violation = True
            raise RuntimeError("stock-git-invocation")
        row = {"attempted":True,"knownDirectWait":False,"returncode":None,
               "timeout":False,"exactCommitPrefix":False}
        records.append(row)
        # Keep the stock argv and source directory, resolve the verified real
        # Git executable explicitly, and prevent ambient config/replacement.
        env = {"PATH":str(git.parent),"LC_ALL":"C","LANG":"C",
               "GIT_CONFIG_NOSYSTEM":"1","GIT_CONFIG_GLOBAL":"/dev/null",
               "GIT_NO_REPLACE_OBJECTS":"1","GIT_OPTIONAL_LOCKS":"0"}
        return ExactGitProc(original(args, executable=str(git), env=env, **kw),row)
    subprocess.Popen = checked_popen
    try:
        stock = runpy.run_path(str(version))
    finally:
        subprocess.Popen = original
    require(not invocation_violation and records == [{"attempted":True,"knownDirectWait":True,
                         "returncode":0,"timeout":False,"exactCommitPrefix":True}],
            "stock-git-required-actual-release")
    return stock, records[0]

def stage_jaxlib(jax_src, marker, stage, proof):
    jax_src = jax_src.resolve(strict=True)
    require(not stage.exists(), "stage-present")
    init = jax_src / "jaxlib/init.py"
    template = jax_src / "jaxlib/_lx_static_build_feature.py.in"
    version = jax_src / "jax/version.py"
    require(pin(init) == [629,"2a5b37b2bc9802769f45ca43de7cdc1a8b532f0afd2bf9542131ab68f649c4a3"],
            "jax-init-pin")
    require(pin(version) == [6528,"5b03b05c113e81ef27d96dedc567b649e66e1dcfeca954ff41252bf13bcbd852"],
            "jax-version-source-pin")
    require(pin(template) == [196,"de32ce40949d40b8f24d44311587247b8da0c575c1817ae8dad92d438435147d"] and
            marker.is_file() and not marker.is_symlink() and
            pin(marker) == pin(template), "generated-marker-pin")
    stage.mkdir()
    pkg = stage / "jaxlib"
    pkg.mkdir()
    copy_regular(init, pkg / "__init__.py")
    copy_regular(version, pkg / "version.py")
    copy_regular(marker, pkg / "_lx_static_build_feature.py")
    for key in ("WHEEL_VERSION_SUFFIX", "JAX_NIGHTLY", "JAXLIB_NIGHTLY",
                "JAX_CUSTOM_VERSION_SUFFIX", "JAX_RELEASE"):
        os.environ.pop(key, None)
    os.environ["JAXLIB_RELEASE"] = "1"
    os.environ["JAX_GIT_HASH"] = JAX_COMMIT
    stock, git_record = load_stock_version_with_one_git(version, jax_src, proof)
    stock["_write_version"](str(pkg / "version.py"))
    text = (pkg / "version.py").read_text()
    require("_release_version: str = '0.5.3'" in text and
            f"_git_hash: str = '{JAX_COMMIT}'" in text,
            "stock-version-stamp")
    return git_record

def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("toolchain")
    p.add_argument("sdk", type=Path)
    p.add_argument("proof", type=Path)
    p.add_argument("config", type=Path)
    p.add_argument("--eh-proven", action="store_true")
    p = sub.add_parser("cp315")
    p.add_argument("cp_src", type=Path)
    p.add_argument("cp_build", type=Path)
    p.add_argument("repo", type=Path)
    p.add_argument("proof", type=Path)
    p.add_argument("sdk", type=Path)
    p = sub.add_parser("jaxlib")
    p.add_argument("jax_src", type=Path)
    p.add_argument("marker", type=Path)
    p.add_argument("stage", type=Path)
    p.add_argument("proof", type=Path)
    a = parser.parse_args()
    if a.cmd == "toolchain":
        materialize_toolchain(a.sdk, load_json(a.proof), a.config, a.eh_proven)
    elif a.cmd == "cp315":
        stage_cp315(a.cp_src, a.cp_build, a.repo, load_json(a.proof), a.sdk)
    else:
        git_record = stage_jaxlib(a.jax_src, a.marker, a.stage, load_json(a.proof))
        print(json.dumps({"stage":"public-jaxlib-staging","status":"GO",
                          "actualLocalGitMetadataChildren":1,
                          "actualStockGitMetadata":git_record},sort_keys=True))
        return
    print('{"stage":"public-input-staging","status":"GO","actualChildren":0}')

if __name__ == "__main__":
    main()
