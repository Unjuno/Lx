#!/usr/bin/env python3
"""Verify the fixed public stock PySCF/libcint source scope, without compiling."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys

BASE = Path(__file__).resolve().parent
LOCK_SCHEMA = "lx.pyscf-stock-f12-public-preflight/v1"
REPOS = {"pyscf/pyscf", "sunqm/libcint"}
FLAGS = ["--no-default-config", "--target=wasm32-wasip1", "-O2",
         "-DNDEBUG", "-std=gnu11", "-fPIC", "-DWITH_F12",
         "-DMIN_EXPCUTOFF=20", "-DKEEP_GOING"]
MAX_DATA = 99882018
CHUNK = 1024 * 1024


def require(condition, message):
    if not condition:
        raise ValueError(message)


def safe_parts(relative):
    require(isinstance(relative, str) and len(relative) <= 1024,
            "invalid relative source path")
    parts = relative.split("/")
    require(all(re.fullmatch(r"[A-Za-z0-9_.+-]{1,255}", part)
                and part not in (".", "..") for part in parts),
            "unsafe relative source path")
    return parts


def hex_pin(value, width):
    return isinstance(value, str) and bool(re.fullmatch(
        "[0-9a-f]{" + str(width) + "}", value))


def validate_row(row):
    require(set(row) == {"repository", "path", "kind", "size", "sha256", "git"}
            and row["repository"] in REPOS, "invalid source role")
    safe_parts(row["path"])
    require(type(row["size"]) is int and 0 < row["size"] <= MAX_DATA
            and hex_pin(row["sha256"], 64) and hex_pin(row["git"], 40),
            "invalid source pin")


def validate_lock(lock):
    require(lock["schema"] == LOCK_SCHEMA and set(lock["upstreams"]) == REPOS,
            "invalid upstream roster")
    for row in lock["upstreams"].values():
        require(hex_pin(row["commit"], 40) and hex_pin(row["tree"], 40),
                "invalid immutable upstream identity")
    rows = lock["sources"]
    require(len(rows) == 58, "exact selected public roster size")
    for row in rows:
        validate_row(row)
    names = {(row["repository"], row["path"]) for row in rows}
    require(len(names) == 58 and sum(row["size"] for row in rows) == 101810682,
            "duplicate or incomplete selected source roster")
    data = [row for row in rows if row["kind"] == "coefficient-data"]
    require(len(data) == 1 and data[0]["repository"] == "sunqm/libcint"
            and data[0]["path"] == "src/roots_xw.dat"
            and data[0]["size"] == MAX_DATA, "incorrect coefficient role")
    require(lock["profile"]["target"] == "wasm32-wasip1"
            and lock["profile"]["flags"] == FLAGS, "incorrect target profile")
    compile_rows = lock["measuredCompileOnly"]
    require(len(compile_rows) == 14 and len({r["role"] for r in compile_rows}) == 14
            and sum(r["dependencyCount"] for r in compile_rows) == 399
            and all(r["compilerRC"] == 0 and r["strictStructuralAccepted"] is True
                    and ("sunqm/libcint", r["path"]) in names
                    and r["path"] != "src/stg_roots.c" for r in compile_rows),
            "incorrect measured compile-only roster")
    require(len(lock["f12DependencyOnly"]) == 3
            and sum(r["count"] for r in lock["f12DependencyOnly"]) == 88
            and any(r.get("coefficient") == "src/roots_xw.dat"
                    and r["path"] == "src/stg_roots.c"
                    for r in lock["f12DependencyOnly"]),
            "incorrect F12 dependency-only scope")
    require(lock["boundary"] == {
        "generatedConfigRequired": True, "coefficientDataOptionalForSourcePreflight": True,
        "stgRootsCodegenIncluded": False, "fullLink": False, "pythonImport": False,
        "guest": False, "formalSite": False}, "overclaim in boundary")
    return lock


def load_lock():
    recipe = json.loads((BASE / "recipe.json").read_text(encoding="utf-8"))
    b = (BASE / "source-lock.json").read_bytes()
    pins = [r["sha256"] for r in recipe["publicInputs"]
            if r["role"] == "selected public source and measured compile-only checklist"]
    require(len(pins) == 1 and hashlib.sha256(b).hexdigest() == pins[0],
            "source lock identity mismatch")
    return validate_lock(json.loads(b))


def metadata(z):
    return (z.st_dev, z.st_ino, z.st_mode, z.st_size, z.st_mtime_ns, z.st_ctime_ns)


def verify_row(root, row):
    """One same-FD streaming SHA-256 and Git-blob SHA-1; no writes."""
    validate_row(row)
    root = Path(root)
    require(root.is_absolute() and root.resolve() == root and not root.is_symlink(),
            "use a canonical absolute source root")
    parts = safe_parts(row["path"])
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
    fd = os.open(root, flags)
    leaf = None
    try:
        for part in parts[:-1]:
            nxt = os.open(part, flags, dir_fd=fd)
            os.close(fd)
            fd = nxt
        leaf = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW |
                       os.O_CLOEXEC | os.O_NONBLOCK, dir_fd=fd)
        before = os.fstat(leaf)
        require(stat.S_ISREG(before.st_mode) and before.st_size == row["size"],
                "not the exact regular source size")
        require(metadata(before) == metadata(
            os.stat(parts[-1], dir_fd=fd, follow_symlinks=False)),
            "source metadata mismatch")
        sha = hashlib.sha256()
        git = hashlib.sha1(("blob %d\0" % row["size"]).encode("ascii"))
        left = row["size"]
        while left:
            chunk = os.read(leaf, min(CHUNK, left))
            require(chunk, "short source read")
            left -= len(chunk)
            sha.update(chunk)
            git.update(chunk)
        require(not os.read(leaf, 1) and
                metadata(before) == metadata(os.fstat(leaf)) ==
                metadata(os.stat(parts[-1], dir_fd=fd, follow_symlinks=False)),
                "source changed while reading")
        require(sha.hexdigest() == row["sha256"] and git.hexdigest() == row["git"],
                "source SHA-256 or Git blob mismatch")
        return row["size"]
    finally:
        if leaf is not None:
            os.close(leaf)
        os.close(fd)


def selected(lock, include_coefficient):
    return [r for r in lock["sources"]
            if include_coefficient or r["kind"] != "coefficient-data"]


def run(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("plan", help="validate selected source lock; no source access")
    verify = sub.add_parser("verify", help="read exact selected stock source files")
    verify.add_argument("--pyscf-root", type=Path, required=True)
    verify.add_argument("--libcint-root", type=Path, required=True)
    verify.add_argument("--include-coefficient", action="store_true")
    args = parser.parse_args(argv)
    try:
        lock = load_lock()
        result = {"GO": True, "scope": "source-preflight", "compiled": False,
                  "guest": False, "site": False}
        if args.action == "plan":
            result.update({"selectedWithoutCoefficient": 57,
                           "selectedWithCoefficient": 58,
                           "reportedCompileOnlyRoles": 14,
                           "reportedCompileOnlyDependencyRows": 399})
        else:
            roots = {"pyscf/pyscf": args.pyscf_root,
                     "sunqm/libcint": args.libcint_root}
            rows = selected(lock, args.include_coefficient)
            size = sum(verify_row(roots[row["repository"]], row) for row in rows)
            result.update({"verifiedFiles": len(rows), "verifiedBytes": size,
                           "coefficientVerified": args.include_coefficient})
        print(json.dumps(result, sort_keys=True))
        return 0
    except (OSError, ValueError, KeyError, TypeError) as e:
        print("PySCF stock source preflight HOLD: " + str(e), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(run())
