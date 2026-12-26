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
LOCK_SCHEMA = "lx.pyscf-stock-f12-public-preflight/v2"
REPOS = {"pyscf/pyscf", "sunqm/libcint"}
FLAGS = ["--no-default-config", "--target=wasm32-wasip1", "-O2",
         "-DNDEBUG", "-std=gnu11", "-fPIC", "-DWITH_F12",
         "-DMIN_EXPCUTOFF=20", "-DKEEP_GOING"]
LOCK_PIN = "4de30324490f3370f121b8577c736bb9a447b81aba75cdd395a0eac1dc1c5cf8"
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
    require(lock["profile"]["commonFlags"] == FLAGS[:6]
            and lock["profile"]["libcintOnlyFlags"] == FLAGS[6:]
            and lock["profile"]["pyscfExtraFlags"] == [],
            "incorrect project-specific flag profile")
    compile_rows = lock["measuredCompileOnly"]
    expected = [["cint/cint_bas","sunqm/libcint","src/cint_bas.c",1,5],["cint/fblas","sunqm/libcint","src/fblas.c",1,19],["cint/optimizer","sunqm/libcint","src/optimizer.c",1,37],["cint/eigh","sunqm/libcint","src/eigh.c",1,25],["cint/cint1e","sunqm/libcint","src/cint1e.c",2,32],["cint/cint2e","sunqm/libcint","src/cint2e.c",2,35],["cint/g1e","sunqm/libcint","src/g1e.c",2,29],["cint/g2e","sunqm/libcint","src/g2e.c",2,33],["cint/g2c2e","sunqm/libcint","src/g2c2e.c",3,33],["cint/g3c2e","sunqm/libcint","src/g3c2e.c",3,33],["cint/g3c1e","sunqm/libcint","src/g3c1e.c",3,28],["cint/g1e_grids","sunqm/libcint","src/g1e_grids.c",3,30],["cint/fmt","sunqm/libcint","src/fmt.c",4,21],["cint/find_roots","sunqm/libcint","src/find_roots.c",4,15],["cint/rys_roots","sunqm/libcint","src/rys_roots.c",4,37],["cint/cart2sph","sunqm/libcint","src/cart2sph.c",5,28],["cint/rys_wheeler","sunqm/libcint","src/rys_wheeler.c",6,33],["cint/intor1","sunqm/libcint","src/autocode/intor1.c",7,36],["pyscf/npdot","pyscf/pyscf","pyscf/lib/np_helper/npdot.c",8,24],["pyscf/omp_reduce","pyscf/pyscf","pyscf/lib/np_helper/omp_reduce.c",8,22],["pyscf/fill_int2c","pyscf/pyscf","pyscf/lib/gto/fill_int2c.c",8,26],["pyscf/fill_int2e","pyscf/pyscf","pyscf/lib/gto/fill_int2e.c",8,24],["pyscf/pack_tril","pyscf/pyscf","pyscf/lib/np_helper/pack_tril.c",8,23],["pyscf/transpose","pyscf/pyscf","pyscf/lib/np_helper/transpose.c",9,22],["pyscf/np_helper","pyscf/pyscf","pyscf/lib/np_helper/np_helper.c",9,22],["pyscf/fill_nr_s8","pyscf/pyscf","pyscf/lib/vhf/fill_nr_s8.c",9,28],["pyscf/nr_incore","pyscf/pyscf","pyscf/lib/vhf/nr_incore.c",9,28],["pyscf/optimizer","pyscf/pyscf","pyscf/lib/vhf/optimizer.c",9,32],["f12/g2e_f12","sunqm/libcint","src/g2e_f12.c","f12-small2",31],["f12/cint2e_f12","sunqm/libcint","src/cint2e_f12.c","f12-small2",29],["f12/stg_roots","sunqm/libcint","src/stg_roots.c","f12-large1",28]]
    require(len(compile_rows) == 31 and len({r["role"] for r in compile_rows}) == 31
            and sum(r["dependencyCount"] for r in compile_rows) == 848
            and [[r["role"], r["repository"], r["path"], r["group"], r["dependencyCount"]]
                 for r in compile_rows] == expected
            and all(r["compilerRC"] == 0 and r["strictStructuralAccepted"] is True
                    and (r["repository"], r["path"]) in names for r in compile_rows),
            "incorrect measured compile-only roster")
    require(lock["profile"]["stgRootsMeasuredObjectBytes"] == 28543708
            and lock["profile"]["stgRootsObserverSizeCorrection"] == {
                "priorMaximumObjectBytes": 8388608, "correctedMaximumObjectBytes": 67108864,
                "recompiled": False}, "incorrect retained observer correction")
    require(lock["measuredAggregate"] == {
        "stockRoles": 28, "f12Roles": 3, "stockObjectBytes": 1208457,
        "f12ObjectBytes": 28557253, "totalObjectBytes": 29765710,
        "stockDependencyRows": 760, "f12DependencyRows": 88,
        "totalDependencyRows": 848, "stockWarnings": 52, "f12Warnings": 2,
        "totalWarnings": 54, "errors": 0, "strongDefinitions": 555},
        "incorrect aggregate measured evidence")
    require(lock["priorReportedSnapshot"] == {"stockRoles": 12, "f12Roles": 2,
            "dependencyRows": 399}, "incorrect previous snapshot")
    require(len(lock["f12DependencyOnly"]) == 3
            and sum(r["count"] for r in lock["f12DependencyOnly"]) == 88
            and any(r.get("coefficient") == "src/roots_xw.dat"
                    and r["path"] == "src/stg_roots.c"
                    for r in lock["f12DependencyOnly"]),
            "incorrect F12 dependency-only scope")
    require(lock["boundary"] == {
        "generatedConfigRequired": True, "coefficientDataOptionalForSourcePreflight": True,
        "stgRootsCodegenObserved": True, "recipeCompiles": False,
        "fullLink": False, "pythonImport": False,
        "guest": False, "formalSite": False}, "overclaim in boundary")
    return lock


def load_lock():
    recipe = json.loads((BASE / "recipe.json").read_text(encoding="utf-8"))
    with (BASE / "source-lock.json").open("rb") as source:
        b = source.read(25226)
    require(len(b) == 25225, "source lock exact byte length")
    pins = [r["sha256"] for r in recipe["publicInputs"]
            if r["role"] == "selected public source and measured compile-only checklist"]
    require(len(pins) == 1 and pins[0] == LOCK_PIN and hashlib.sha256(b).hexdigest() == LOCK_PIN,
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
                           "reportedCompileOnlyRoles": 31,
                           "reportedCompileOnlyDependencyRows": 848})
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
