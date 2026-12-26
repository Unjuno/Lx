#!/usr/bin/env python3
"""Offline selected-source preflight for the bounded LX IREE VMVX profile.

No download, compiler, linker, installer, native runner, or guest is invoked.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import stat
import sys

PROFILE_PATH = Path(__file__).with_name("source-profile.json")
SOURCE_COMMIT = "358baa59dcf3a94ae3314e18828f9bc5de56fbf6"
PROFILE_PIN = [22076,"ab91120a66219563922d67c151820aad7a331f34a40965f36772d41fd6756b64"]
PATHS = {
    "tools/CMakeLists.txt",
    "build_tools/cmake/wasm32_wasi.cmake",
    "runtime/src/iree/base/internal/dynamic_library_posix.c",
    "runtime/src/iree/tooling/context_util.c",
    "runtime/src/iree/tooling/device_util.c",
    "runtime/src/iree/hal/utils/mpi_channel_provider.c",
    "runtime/src/iree/io/file_contents.c",
    "runtime/src/iree/hal/drivers/local_sync/sync_device.c",
}
MAX_PROFILE = 256 * 1024
MAX_SOURCE = 128 * 1024
MAX_TOTAL = 512 * 1024


def require(condition, message):
    if not condition:
        raise ValueError(message)


def packed(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"),
                       ensure_ascii=False) + "\n").encode("utf-8")


def pin(data):
    return [len(data), hashlib.sha256(data).hexdigest()]


def git_blob(data):
    return hashlib.sha1(("blob %d\0" % len(data)).encode("ascii") + data).hexdigest()


def valid_pin(value):
    return (isinstance(value, list) and len(value) == 2
            and type(value[0]) is int and 0 < value[0] <= MAX_SOURCE
            and isinstance(value[1], str) and len(value[1]) == 64
            and all(c in "0123456789abcdef" for c in value[1]))


def stamp(st):
    return (st.st_dev, st.st_ino, st.st_mode, st.st_nlink, st.st_size,
            st.st_mtime_ns, st.st_ctime_ns)


def regular_read(path, limit, expected=None):
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1,
            "not an ordinary unaliased file")
    require(0 < before.st_size <= limit, "bounded file size")
    if expected:
        require(before.st_size == expected[0], "expected exact length")
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
                 | getattr(os, "O_NONBLOCK", 0))
    try:
        st = os.fstat(fd)
        require(stamp(st) == stamp(before), "same open file")
        data = bytearray()
        while len(data) < st.st_size:
            part = os.read(fd, min(65536, st.st_size - len(data)))
            require(part, "short file")
            data.extend(part)
        require(not os.read(fd, 1), "file grew")
        require(stamp(os.fstat(fd)) == stamp(st) == stamp(path.lstat()),
                "file changed during read")
    finally:
        os.close(fd)
    data = bytes(data)
    if expected:
        require(pin(data) == expected, "exact SHA-256 mismatch")
    return data


def canonical_dir(raw):
    p = Path(raw).absolute()
    require(p.is_dir() and not p.is_symlink() and p.resolve() == p,
            "canonical directory required")
    return p


def selected_path(root, relative):
    p = PurePosixPath(relative)
    require(not p.is_absolute() and str(p) == relative and
            all(x not in ("", ".", "..") for x in p.parts),
            "unsafe source path")
    out = root
    for part in p.parts:
        out = out / part
        require(not out.is_symlink(), "source symlink not allowed")
    require(out.resolve() == out and out.is_relative_to(root),
            "source outside verified directory")
    return out


def validate_profile(doc):
    require(isinstance(doc, dict) and doc.get("schema") ==
            "lx.iree-vmvx-wasip1-source-profile/v1", "profile schema")
    require(doc.get("sourceCommit") == SOURCE_COMMIT, "source commit")
    rows = doc.get("files")
    require(isinstance(rows, list) and len(rows) == len(PATHS),
            "selected source roster")
    require({r.get("path") for r in rows} == PATHS, "selected source paths")
    for row in rows:
        require(set(row) == {"path", "stockPin", "stockGit", "steps"},
                "source role shape")
        require(valid_pin(row["stockPin"]) and isinstance(row["stockGit"], str)
                and len(row["stockGit"]) == 40 and
                all(c in "0123456789abcdef" for c in row["stockGit"]),
                "stock SHA-256/Git identity")
        steps = row["steps"]
        require(isinstance(steps, list) and 1 <= len(steps) <= 2,
                "ordered patch steps")
        previous = row["stockPin"]
        for step in steps:
            require(set(step) == {"id", "before", "after", "anchors"}
                    and isinstance(step["id"], str) and step["id"],
                    "step shape")
            require(step["before"] == previous and valid_pin(step["after"]),
                    "patch chain continuity")
            anchors = step["anchors"]
            require(isinstance(anchors, list) and 1 <= len(anchors) <= 16,
                    "bounded anchor roster")
            for pair in anchors:
                require(isinstance(pair, list) and len(pair) == 2 and
                        all(isinstance(s, str) and s for s in pair) and
                        pair[0] != pair[1], "nonempty changed anchor")
            previous = step["after"]
    require(sum(r["stockPin"][0] for r in rows) <= MAX_TOTAL and
            sum(r["steps"][-1]["after"][0] for r in rows) <= MAX_TOTAL,
            "bounded selected source bytes")
    return rows


def load_profile():
    return validate_profile(json.loads(regular_read(PROFILE_PATH,
                                                    MAX_PROFILE, PROFILE_PIN)))


def replace_unique(data, pairs, reverse=False):
    for before, after in reversed(pairs) if reverse else pairs:
        if reverse:
            before, after = after, before
        a, b = before.encode("utf-8"), after.encode("utf-8")
        require(a and data.count(a) == 1, "missing or ambiguous patch anchor")
        data = data.replace(a, b, 1)
    return data


def apply_role(stock, row):
    require(pin(stock) == row["stockPin"] and
            git_blob(stock) == row["stockGit"], "stock bytes/Git mismatch")
    data = stock
    for step in row["steps"]:
        require(pin(data) == step["before"], "step input mismatch")
        result = replace_unique(data, step["anchors"])
        require(pin(result) == step["after"], "step output mismatch")
        require(replace_unique(result, step["anchors"], True) == data,
                "step inverse mismatch")
        data = result
    require(invert_role(data, row) == stock, "whole inverse mismatch")
    return data


def invert_role(data, row):
    for step in reversed(row["steps"]):
        require(pin(data) == step["after"], "derived step mismatch")
        data = replace_unique(data, step["anchors"], True)
        require(pin(data) == step["before"], "inverse output mismatch")
    require(pin(data) == row["stockPin"] and git_blob(data) == row["stockGit"],
            "inverse stock SHA/Git mismatch")
    return data


def inspect(root, rows, derived=False):
    root = canonical_dir(root)
    output = {}
    for row in rows:
        path = selected_path(root, row["path"])
        if derived:
            observed = regular_read(path, MAX_SOURCE, row["steps"][-1]["after"])
            stock = invert_role(observed, row)
            require(apply_role(stock, row) == observed, "derived forward mismatch")
            output[row["path"]] = observed
        else:
            stock = regular_read(path, MAX_SOURCE, row["stockPin"])
            output[row["path"]] = apply_role(stock, row)
    return output


def receipt(rows, output, mode):
    return {
        "schema": "lx.iree-vmvx-wasip1-source-preflight-receipt/v1",
        "sourceCommit": SOURCE_COMMIT,
        "operation": mode,
        "selectedSources": len(rows),
        "stockBytes": sum(r["stockPin"][0] for r in rows),
        "derivedBytes": sum(len(x) for x in output.values()),
        "files": [{"path": r["path"], "stock": r["stockPin"],
                   "stockGit": r["stockGit"],
                   "derived": pin(output[r["path"]]),
                   "steps": [s["id"] for s in r["steps"]],
                   "inverseVerified": True} for r in rows],
        "wholeSourceTreeVerified": False,
        "runtimeBuilt": False,
        "strictLinkVerified": False,
        "guestExecuted": False,
        "formalSitePASS": False,
    }


def fresh_path(raw):
    path = Path(raw).absolute()
    parent = canonical_dir(path.parent)
    require(path.parent == parent and not os.path.lexists(path),
            "fresh output in existing canonical parent required")
    return path


def write_new(path, data):
    with path.open("xb") as fp:
        fp.write(data)
        fp.flush()
        os.fsync(fp.fileno())
    require(regular_read(path, max(len(data), 1), pin(data)) == data,
            "fresh output readback")


def stage(source, out, rows):
    source = canonical_dir(source)
    out = fresh_path(out)
    require(not out.is_relative_to(source), "do not write into source")
    derived = inspect(source, rows)
    out.mkdir(mode=0o700)
    for name, data in derived.items():
        leaf = out / name
        leaf.parent.mkdir(parents=True, exist_ok=True)
        write_new(leaf, data)
    result = receipt(rows, derived, "stage-sparse-only")
    write_new(out / "profile-receipt.json", packed(result))
    return result


def cmake_path(raw):
    value = str(raw)
    require(value.startswith("/") and all(ord(c) >= 32 for c in value)
            and not any(c in value for c in ('"', ';', '$', '\\', '\n', '\r'))
            and '..' not in PurePosixPath(value).parts,
            "unsafe POSIX CMake path")
    return value


def render_wrapper(sdk, toolchain):
    sdk = cmake_path(sdk)
    toolchain = cmake_path(toolchain)
    return (
        "# Fixed offline SDK34 wrapper; propagate the explicit root into CMake try_compile.\n"
        'if(NOT DEFINED IREE_WASI_SDK_ROOT OR NOT "${IREE_WASI_SDK_ROOT}" STREQUAL "' +
        sdk + '")\n'
        '  message(FATAL_ERROR "LX offline SDK34 root absent or changed")\n'
        'endif()\n'
        'if(NOT IS_DIRECTORY "${IREE_WASI_SDK_ROOT}/lib/clang/23/include" OR NOT IS_DIRECTORY "${IREE_WASI_SDK_ROOT}/share/wasi-sysroot")\n'
        '  message(FATAL_ERROR "LX offline SDK34 resource or sysroot absent")\n'
        'endif()\n'
        'list(APPEND CMAKE_TRY_COMPILE_PLATFORM_VARIABLES IREE_WASI_SDK_ROOT)\n'
        'list(REMOVE_DUPLICATES CMAKE_TRY_COMPILE_PLATFORM_VARIABLES)\n'
        'include("' + toolchain + '")\n'
    ).encode("utf-8")


def wrapper(sdk, toolchain, out, rows):
    sdk = canonical_dir(sdk)
    for suffix in ("lib/clang/23/include", "share/wasi-sysroot"):
        canonical_dir(sdk / suffix)
    toolchain = Path(toolchain).absolute()
    require(toolchain.resolve() == toolchain and not toolchain.is_symlink(),
            "canonical derived toolchain required")
    row = next(r for r in rows if r["path"] == "build_tools/cmake/wasm32_wasi.cmake")
    data = regular_read(toolchain, MAX_SOURCE, row["steps"][-1]["after"])
    require(apply_role(invert_role(data, row), row) == data,
            "exact derived toolchain")
    out = fresh_path(out)
    wrapped = render_wrapper(sdk, toolchain)
    write_new(out, wrapped)
    return {"wrapper": pin(wrapped), "sourceCommit": SOURCE_COMMIT,
            "cmakeExecuted": False, "guestExecuted": False,
            "formalSitePASS": False}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="mode", required=True)
    for name in ("verify", "verify-derived", "stage"):
        a = sub.add_parser(name)
        a.add_argument("--source", required=True)
        if name == "stage":
            a.add_argument("--out", required=True)
    a = sub.add_parser("wrapper")
    a.add_argument("--sdk", required=True)
    a.add_argument("--toolchain", required=True)
    a.add_argument("--out", required=True)
    args = p.parse_args(argv)
    try:
        rows = load_profile()
        if args.mode == "wrapper":
            result = wrapper(args.sdk, args.toolchain, args.out, rows)
        elif args.mode == "stage":
            result = stage(args.source, args.out, rows)
        else:
            result = receipt(rows, inspect(args.source, rows,
                                          args.mode == "verify-derived"),
                             args.mode)
        print(packed(result).decode("utf-8"), end="")
        return 0
    except (OSError, ValueError, KeyError, TypeError, UnicodeError) as e:
        print("LX IREE source preflight HOLD: " + str(e), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
