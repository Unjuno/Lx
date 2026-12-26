"""Read-only verifier and stock compile-plan projection for ordinary F12-OFF PySCF/libcint.

No download, install, compiler/guest execution, linking, file creation, or Site.
Only explicitly selected operator-provided source/config bytes are read.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import unicodedata

PROFILE_PATH = Path(__file__).with_name("source-profile.json")
PROFILE_PIN = [64798,"55473eb885960c97b9e98e890ce6493ec1781b2095a7f0c683650ab562e2c0bf"]
ABI_PATH = Path(__file__).with_name("abi-frontier.json")
ABI_PIN = [72399,"c50c022f43e9ef96195af9788742966557eb86267846f63a9d2b0125e0747f2c"]
MAX_PROFILE_BYTES = 256 * 1024
MAX_SOURCE_BYTES = 4 * 1024 * 1024
HEX40 = re.compile(r"[0-9a-f]{40}\Z")
HEX64 = re.compile(r"[0-9a-f]{64}\Z")

def require(value, message):
    if not value:
        raise ValueError(message)


def exact_int(value, minimum, maximum):
    return type(value) is int and minimum <= value <= maximum


def unique_pairs(rows):
    result = {}
    for key, value in rows:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def safe_relative(name):
    require(isinstance(name, str) and 0 < len(name.encode("utf-8")) <= 1024
            and unicodedata.normalize("NFC", name) == name
            and "\\" not in name and ":" not in name
            and all(32 <= ord(ch) != 127 for ch in name),
            "unsafe relative pathname")
    parts = name.split("/")
    require(all(p and p not in (".", "..", ".git") and
                len(p.encode("utf-8")) <= 255 for p in parts),
            "unsafe relative pathname component")
    return name


def canonical_dir(path):
    p = Path(path)
    require(p.is_absolute() and p.resolve(strict=True) == p
            and stat.S_ISDIR(p.lstat().st_mode), "absolute canonical directory required")
    return p


def stamp(st):
    return (st.st_dev, st.st_ino, st.st_mode, st.st_uid, st.st_gid,
            st.st_nlink, st.st_size, st.st_mtime_ns, st.st_ctime_ns)


def open_regular(path, expected_size, maximum):
    path = Path(path)
    require(path.is_absolute() and path.resolve(strict=True) == path,
            "canonical regular file required")
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
            and type(expected_size) is int and before.st_size == expected_size
            and 0 <= expected_size <= maximum, "regular exact size/cap")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK)
    try:
        f = os.fdopen(fd, "rb")
    except BaseException:
        os.close(fd)
        raise
    try:
        require(stamp(os.fstat(f.fileno())) == stamp(before), "open metadata changed")
        return f, before
    except BaseException:
        f.close()
        raise


def unchanged(path, f, before):
    require(stamp(os.fstat(f.fileno())) == stamp(before) ==
            stamp(Path(path).lstat()), "same named descriptor metadata changed")


def stream_exact(f, size, keep=False):
    h = hashlib.sha256()
    out = bytearray()
    remaining = size
    while remaining:
        block = f.read(min(1024 * 1024, remaining))
        require(block, "short exact input")
        remaining -= len(block)
        h.update(block)
        if keep:
            out.extend(block)
    require(not f.read(1), "input exceeds exact size")
    return h.hexdigest(), bytes(out) if keep else None


def valid_pin(pin):
    return (isinstance(pin, list) and len(pin) == 2
            and exact_int(pin[0], 1, MAX_SOURCE_BYTES)
            and isinstance(pin[1], str) and HEX64.fullmatch(pin[1]))


def digest_pin(body):
    return [len(body), hashlib.sha256(body).hexdigest()]


def git_digest(body):
    return hashlib.sha1(b"blob " + str(len(body)).encode("ascii") + b"\0" + body).hexdigest()


def read_pinned(path, pin, git=None, keep=False, maximum=MAX_SOURCE_BYTES):
    require(valid_pin(pin), "exact byte/SHA pin")
    f, before = open_regular(path, pin[0], maximum)
    with f:
        sha = hashlib.sha256()
        git_hash = hashlib.sha1(b"blob " + str(pin[0]).encode("ascii") + b"\0")
        body = bytearray()
        remaining = pin[0]
        while remaining:
            block = f.read(min(65536, remaining))
            require(block, "short exact input")
            remaining -= len(block)
            sha.update(block)
            git_hash.update(block)
            if keep:
                body.extend(block)
        require(not f.read(1), "input exceeds exact size")
        unchanged(path, f, before)
    require(sha.hexdigest() == pin[1], "source SHA mismatch")
    if git is not None:
        require(HEX40.fullmatch(git) is not None and git_hash.hexdigest() == git,
                "official Git blob mismatch")
    return bytes(body) if keep else None


def validate_profile(p):
    require(p["schema"] == "lx.pyscf-ordinary-off-public-source-profile/v1"
            and p["target"] == "wasm32-wasip1"
            and p["limits"] == {"compileOnly": True, "link": False, "guest": False,
                                "siteActivation": False}, "exact source-only boundary")
    repos = {"pyscf/pyscf": "acfb757507f6697074cba1999da5376965d3f2d2",
             "sunqm/libcint": "f2331dfb3f95696d07b176fc285d9adcb6490956"}
    require({r["repository"]: r["commit"] for r in p["stockRepositories"]} == repos
            and len(p["stockRepositories"]) == 2, "exact official repositories")
    by_name = {}
    for r in p["sourceRows"]:
        require(set(r) == {"repository", "path", "relative", "kind", "git", "pin"}
                and r["repository"] in repos and valid_pin(r["pin"])
                and HEX40.fullmatch(r["git"]) is not None, "source row")
        name = safe_relative(r["relative"])
        prefix = "pyscf-repo/" if r["repository"] == "pyscf/pyscf" else "libcint/"
        require(name == prefix + safe_relative(r["path"]) and name not in by_name,
                "exact source path/unique")
        by_name[name] = r
    require(len(by_name) == 54 and sum(r["pin"][0] for r in by_name.values()) == 1894139,
            "exact selected 54 source bytes")
    cfg = p["config"]
    require(cfg["withF12"] is False and cfg["options"] == {
        "CACHE_SIZE_I8": False, "CINT_SOVERSION": 6, "CINT_VERSION": "6.1.1",
        "HAVE_EXPL": True, "HAVE_FABSL": "UNSET_BY_STOCK_CMAKE",
        "HAVE_QUADMATH_H": False, "HAVE_SQRTL": True, "I8": False,
        "WITH_RANGE_COULOMB": True, "XCFUN_MAX_DERIV_ORDER": 3}, "stock profile options")
    cm = cfg["cmake"]
    require(cm["repository"] == "sunqm/libcint" and cm["path"] == "CMakeLists.txt"
            and cm["commit"] == repos[cm["repository"]] and valid_pin(cm["pin"])
            and cm["pin"][0] == 8022 and HEX40.fullmatch(cm["git"]), "official CMake pin")
    output_names = set()
    for r in cfg["headers"]:
        prefix = "pyscf-repo/" if r["repository"] == "pyscf/pyscf" else "libcint/"
        src = by_name[prefix + safe_relative(r["template"])]
        name = safe_relative(r["output"])
        require(src["git"] == r["templateGit"] and src["pin"] == r["templatePin"]
                and valid_pin(r["pin"]) and name not in output_names
                and isinstance(r["replacements"], list) and r["replacements"], "header inverse recipe")
        output_names.add(name)
    require(output_names == {"pyscf-repo/pyscf/lib/config.h", "libcint/include/cint.h",
                             "libcint/src/config.h"} and len(cfg["headers"]) == 3
            and sum(r["pin"][0] for r in cfg["headers"]) == 10167, "three stock output pins")
    common = ["${SDK}/bin/clang", "--no-default-config", "--target=wasm32-wasip1",
              "--sysroot=${SDK}/share/wasi-sysroot", "-resource-dir=${SDK}/lib/clang/23",
              "-O2", "-DNDEBUG", "-std=gnu11", "-fPIC"]
    seen = set()
    total_md = 0
    for r in p["roleFlags"]:
        role = safe_relative(r["role"])
        source = safe_relative(r["source"])
        require(role not in seen and source in by_name and by_name[source]["kind"] == "source",
                "exact unique stock role")
        seen.add(role)
        if role.startswith("cint/"):
            flags = ["-I${CONFIG}/libcint/include", "-I${SOURCE}/libcint/src",
                     "-I${CONFIG}/libcint/src", "-DMIN_EXPCUTOFF=20", "-DKEEP_GOING"]
        else:
            require(role.startswith("pyscf/"), "role prefix")
            flags = ["-I${CONFIG}/pyscf-repo/pyscf/lib",
                     "-I${SOURCE}/pyscf-repo/pyscf/lib", "-I${CONFIG}/libcint/include"]
        require(r["flags"] == common + flags, "exact OFF compile flags")
        deps = r["dependencyRows"]
        require(isinstance(deps, list) and len(deps) == r["dependencyCount"]
                and len({tuple(x) for x in deps}) == len(deps), "exact MD role rows")
        for kind, name in deps:
            require(kind in ("source", "config", "sdkSysroot", "sdkResource"),
                    "approved dependency class")
            safe_relative(name)
            if kind == "source":
                require(name in by_name, "selected source dependency only")
            if kind == "config":
                require(name in output_names, "selected config dependency only")
            require(name not in ("libcint/src/g2e_f12.c", "libcint/src/cint2e_f12.c",
                                 "libcint/src/stg_roots.c") and
                    not name.endswith("/roots_xw.dat"), "F12-only role/data excluded")
        total_md += len(deps)
    require(len(seen) == 28 and total_md == 760 and
            sum(role.startswith("cint/") for role in seen) == 18, "28 roles / 760 MD rows")
    require(p["abiFrontierPin"] == ABI_PIN and p["sdk"]["version"] == "34.0"
            and p["sdk"]["bytes"] == 192383077
            and p["sdk"]["sha256"] == "b761e3a0721dbae9c09a0059e5fdb2bf917d1b4a8a7b430fb3b5aafb0984b2c4"
            and p["measuredScope"]["stockRoles"] == p["measuredScope"]["independentlyVerified"] == 28
            and p["measuredScope"]["link"] == p["measuredScope"]["guest"] == 0
            and p["measuredScope"]["objectEquivalenceClaim"] is False, "exact measured boundary")
    return by_name


def validate_abi(a, p):
    require(a["schema"] == "lx.pyscf-ordinary-off-stock28-typed-frontier/v1"
            and a["columns"] == ["role","name","kind","binding","wire","flags","group","relocRefs"],
            "typed frontier schema")
    roles = {r["role"] for r in p["roleFlags"]}
    require(set(a["roles"]) == roles and len(a["roles"]) == 28, "exact role roster")
    definitions = {}
    for row in a["definitionRows"]:
        require(isinstance(row,list) and len(row)==8 and row[0] in roles
                and row[3] == 0 and type(row[2]) is int and type(row[7]) is int
                and row[7]>=0, "actual strong definition row")
        key = (row[2], row[1])
        require(key not in definitions, "duplicate strong definition")
        definitions[key] = row[4]
    internal = 0
    residual = []
    for row in a["undefinedRows"]:
        require(isinstance(row,list) and len(row)==8 and row[0] in roles
                and type(row[2]) is int and type(row[7]) is int and row[7]>=0,
                "actual undefined row")
        key = (row[2],row[1])
        if key in definitions:
            require(definitions[key] == row[4] and row[2] == 0, "exact typed callable join")
            internal += 1
        else:
            residual.append(row)
    require(len(definitions)==508 and len(a["undefinedRows"])==252 and internal==110
            and len(residual)==142 and len({(r[2],r[1]) for r in residual})==38
            and a["totals"]["MD"]==760 and a["totals"]["objects"]==1207433,
            "exact current structural graph")
    return {"D":len(definitions),"U":len(a["undefinedRows"]),
            "internalTyped":internal,"residualRows":len(residual)}


def read_profile():
    require(PROFILE_PIN is not None, "unfrozen profile")
    raw = read_pinned(PROFILE_PATH.absolute(), PROFILE_PIN, keep=True,
                      maximum=MAX_PROFILE_BYTES)
    p = json.loads(raw.decode("utf-8", "strict"), object_pairs_hook=unique_pairs)
    validate_profile(p)
    abi_raw = read_pinned(ABI_PATH.absolute(), ABI_PIN, keep=True,
                          maximum=MAX_PROFILE_BYTES)
    a = json.loads(abi_raw.decode("utf-8", "strict"), object_pairs_hook=unique_pairs)
    validate_abi(a,p)
    return p


def derive_header(body, row):
    require(digest_pin(body) == row["templatePin"] and
            git_digest(body) == row["templateGit"], "official template exact")
    old = body
    for op in row["replacements"]:
        require(set(op) == {"from", "to"}, "replacement pair")
        source, target = op["from"].encode("utf-8"), op["to"].encode("utf-8")
        require(source and target and source != target and old.count(source) == 1,
                "unique stock replacement")
        old = old.replace(source, target, 1)
    require(digest_pin(old) == row["pin"], "generated stock header pin")
    inverse = old
    for op in reversed(row["replacements"]):
        source, target = op["from"].encode("utf-8"), op["to"].encode("utf-8")
        require(inverse.count(target) == 1, "unique inverse replacement")
        inverse = inverse.replace(target, source, 1)
    require(inverse == body, "exact inverse to official template")
    return old


def verify_source(root, p):
    root = canonical_dir(root)
    for r in p["sourceRows"]:
        read_pinned(root / safe_relative(r["relative"]), r["pin"], r["git"])
    cm = p["config"]["cmake"]
    read_pinned(root / "libcint/CMakeLists.txt", cm["pin"], cm["git"])
    return {"selectedFiles": 55, "selectedBytes": 1902161, "allSHAandGit": True}


def verify_config(source, config, p):
    source, config = canonical_dir(source), canonical_dir(config)
    require(source != config, "separate source/config roots")
    for r in p["config"]["headers"]:
        prefix = "pyscf-repo/" if r["repository"] == "pyscf/pyscf" else "libcint/"
        stock = read_pinned(source / (prefix + safe_relative(r["template"])),
                            r["templatePin"], r["templateGit"], keep=True)
        actual = read_pinned(config / safe_relative(r["output"]), r["pin"], keep=True)
        require(derive_header(stock, r) == actual, "exact generated stock header")
    return {"headers": 3, "generatedBytes": 10167, "allExactInverse": True,
            "withF12": False, "noWrite": True}


def project_plan(p, role, stage):
    r = next((r for r in p["roleFlags"] if r["role"] == role), None)
    require(r is not None and stage in ("M", "c"), "exact named role and stage")
    n = role.replace("/", "_")
    src = "${SOURCE}/" + r["source"]
    argv = r["flags"] + (["-M", "-MT", n+".o", src] if stage == "M"
                         else ["-MD", "-MF", "${OUTPUT}/"+n+".d",
                               "-MT", n+".o", "-c", src, "-o", "${OUTPUT}/"+n+".o"])
    return {"role": role, "stage": stage, "argv": argv,
            "expectedDependencyRows": r["dependencyRows"], "execute": False}


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("command", choices=("profile", "verify-source", "verify-config", "plan"))
    cli.add_argument("--source", type=Path)
    cli.add_argument("--config", type=Path)
    cli.add_argument("--role")
    cli.add_argument("--stage", choices=("M", "c"))
    a = cli.parse_args(argv)
    try:
        p = read_profile()
        if a.command == "profile":
            require(not any((a.source,a.config,a.role,a.stage)), "no extra arguments")
            result = {"selectedSourceRows":54,"stockRoles":28,"dependencyRows":760,
                      "withF12":False,"measuredScope":p["measuredScope"]}
        elif a.command == "verify-source":
            require(a.source is not None and not any((a.config,a.role,a.stage)), "source root only")
            result = verify_source(a.source,p)
        elif a.command == "verify-config":
            require(a.source is not None and a.config is not None and not any((a.role,a.stage)),
                    "source/config roots only")
            result = verify_config(a.source,a.config,p)
        else:
            require(a.role and a.stage and not any((a.source,a.config)), "named role and stage only")
            result = project_plan(p,a.role,a.stage)
        print(json.dumps({"ok":True,"result":result,"compiler":0,"link":0,"guest":0,
                          "siteActivation":False},sort_keys=True,allow_nan=False))
        return 0
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(json.dumps({"ok":False,"error":str(exc),"compiler":0,"guest":0},
                         sort_keys=True),file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
