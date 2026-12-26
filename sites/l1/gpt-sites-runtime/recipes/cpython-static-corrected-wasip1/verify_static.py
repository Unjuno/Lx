"""Read-only corrected stock CPython WASIp1 profile companion.

No download, extraction, compiler, make, target link, package import, or guest.
This is a source-preflight plan and selected generated-output verifier only.
"""
import argparse
from pathlib import Path
import hashlib
import json
import os
import re
import stat
import sys

PROFILE = Path(__file__).with_name("profile.json")
MAX_PROFILE = 128 * 1024
HEX64 = re.compile(r"[0-9a-f]{64}\Z")
VAR = re.compile(r"\$\(([A-Z][A-Z0-9_]*)\)")
OBJ = re.compile(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*\.o\Z")


def require(v, message):
    if not v:
        raise ValueError(message)


def stamp(z):
    return (z.st_dev, z.st_ino, z.st_mode, z.st_uid, z.st_gid, z.st_nlink,
            z.st_size, z.st_mtime_ns, z.st_ctime_ns)


def safe_object(p):
    require(isinstance(p, str) and OBJ.fullmatch(p) and
            all(x not in ("", ".", "..") for x in p.split("/")), "object role path")
    return p


def canonical_dir(p):
    p = Path(p)
    require(p.is_absolute() and p.resolve(strict=True) == p and
            stat.S_ISDIR(p.lstat().st_mode), "canonical directory")
    return p


def open_regular(p, cap):
    p = Path(p)
    require(p.is_absolute() and p.resolve(strict=True) == p, "canonical file")
    z = p.lstat()
    require(stat.S_ISREG(z.st_mode) and z.st_nlink == 1 and
            0 <= z.st_size <= cap, "bounded regular file")
    fd = os.open(p, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK)
    try:
        f = os.fdopen(fd, "rb")
    except BaseException:
        os.close(fd)
        raise
    try:
        require(stamp(os.fstat(f.fileno())) == stamp(z), "same descriptor precheck")
        return f, z
    except BaseException:
        f.close()
        raise


def unchanged(p, f, z):
    require(stamp(os.fstat(f.fileno())) == stamp(z) == stamp(Path(p).lstat()),
            "selected file metadata changed")


def read_small(p, cap, tail=None):
    f, z = open_regular(p, cap)
    with f:
        amount = z.st_size if tail is None else min(z.st_size, tail)
        if tail is not None:
            f.seek(z.st_size - amount)
        body = f.read(amount)
        require(len(body) == amount and not f.read(1), "exact selected extent")
        unchanged(p, f, z)
    return body.decode("utf-8", "strict")


def unique_pairs(rows):
    result = {}
    for k, v in rows:
        require(k not in result, "duplicate profile key")
        result[k] = v
    return result


def validate_profile(p):
    require(p["schema"] == "lx.cpython-static-corrected-provider/v2"
            and p["source"]["version"] == "3.13.18"
            and p["source"]["officialGit"]["commit"] ==
                 "0d4bd512fc429e3d4eacdd113c975e161f21644d"
            and p["toolchain"]["target"] == "wasm32-wasip1"
            and p["configure"]["cache"] == {
                "ac_cv_func_dlopen": "no", "ac_cv_lib_dl_dlopen": "no"},
            "fixed corrected stock profile")
    require(p["source"]["archive"]["bytes"] == 23243936 and
            p["source"]["archive"]["sha256"] ==
                "abb0102e6d4ae027509bcb82327d9dd85515b44a3ba8ad538cfc5e9847029f68"
            and p["toolchain"]["archive"]["bytes"] == 192383077
            and p["toolchain"]["archive"]["sha256"] ==
                "b761e3a0721dbae9c09a0059e5fdb2bf917d1b4a8a7b430fb3b5aafb0984b2c4",
            "fixed public release pins")
    b = p["build"]
    targets = ["libpython3.13.a", "Modules/_decimal/libmpdec/libmpdec.a",
               "Modules/_hacl/libHacl_Hash_SHA2.a", "Modules/expat/libexpat.a"]
    require(b["argv"] == ["/usr/bin/make", "-j2", *targets]
            and [r["path"] for r in b["archives"]] == targets
            and b["noTargetExe"] is True and b["noInstall"] is True,
            "four static targets only")
    require([r["measuredMembers"] for r in b["archives"]] == [289, 14, 1, 4]
            and sum(r["measuredBytes"] for r in b["archives"]) == 44862454,
            "measured archive summary")
    for row in b["archives"]:
        objs = b["objectRoles"][row["objectVariable"]]
        require(len(objs) == row["measuredMembers"] and len(set(objs)) == len(objs),
                "exact ordered stock roles")
        for name in objs:
            safe_object(name)
    objs = b["objectRoles"]["LIBRARY_OBJS"]
    require("Python/dynload_stub.o" in objs and "Python/dynload_shlib.o" not in objs,
            "stock static dynamic-loader stub")
    e = p["measured"]
    require(e["corrected"]["typedStructural"]["queryNames"] == 385
            and len(e["freshConsumer"]["roles"]) == 8
            and e["freshConsumer"]["remaining119Equivalence"] is False
            and e["targetInterpreterLink"] is False and e["guest"] is False
            and e["formalSite"] is False, "evidence boundary")
    return p


def read_profile():
    raw = read_small(PROFILE.absolute(), MAX_PROFILE).encode("utf-8")
    require(len(raw) == 25702 and hashlib.sha256(raw).hexdigest() ==
            "a38423e5e278493f39774e14817430e535a6647d6a34f0add6ad300fe1147e2e", "exact immutable public profile bytes")
    return validate_profile(json.loads(raw.decode("utf-8"), object_pairs_hook=unique_pairs))


def plan(p):
    # Placeholders are literal documentation, not executed shell substitutions.
    cc = ("${SDK}/bin/clang-23 --target=wasm32-wasip1 "
          "--sysroot=${SDK}/share/wasi-sysroot --no-default-config")
    env = {"PATH": "${SDK}/bin:/usr/bin:/bin", "HOME": "/nonexistent",
           "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "TZ": "UTC",
           "PYTHONDONTWRITEBYTECODE": "1", "PYTHONNOUSERSITE": "1",
           "CC": cc, "CPP": cc + " -E", "PKG_CONFIG_PATH": "",
           "PKG_CONFIG_LIBDIR": ("${SDK}/share/wasi-sysroot/lib/pkgconfig:"
                                 "${SDK}/share/wasi-sysroot/share/pkgconfig"),
           "CONFIG_SITE": "${SOURCE}/Tools/wasm/config.site-wasm32-wasi",
           "HOSTRUNNER": "/usr/bin/false", **p["configure"]["cache"]}
    return {"configureArgv": ["${SOURCE}/configure", "--host=wasm32-wasip1",
                              "--build=x86_64-pc-linux-gnu",
                              "--with-build-python=${HOST_PYTHON}"],
            "configureEnv": env, "buildArgv": p["build"]["argv"],
            "buildEnv": {k: v for k, v in env.items() if k not in p["configure"]["cache"]},
            "cwd": "${FRESH_BUILD}", "hostLibeditIfNeeded": "explicit independently verified native loader directory",
            "sourceMaterialPreflight": "existing cpython-wasip1 recipe",
            "compiler": 0, "make": 0, "link": 0, "guest": 0, "siteActivation": False}


def assignments(text, keys):
    # Literal assignments only. No make execution, functions, includes, or
    # evaluation of arbitrary shell expressions. Non-selected lines ignored.
    rows = {}
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        s = lines[i]
        i += 1
        m = re.match(r"^([A-Z][A-Z0-9_]*)[ \t]*=[ \t]*(.*)$", s)
        if not m or m[1] not in keys:
            continue
        k, value = m[1], m[2]
        while value.endswith("\\"):
            require(i < len(lines), "truncated literal continuation")
            value = value[:-1] + " " + lines[i].strip()
            i += 1
        require(k not in rows and len(value) <= 128 * 1024, "one bounded literal assignment")
        rows[k] = " ".join(value.split())
    return rows


def expand_objects(rows, key, allowed, seen=(), memo=None):
    require(key in allowed and key in rows and key not in seen and
            len(seen) < 16, "literal object graph reference")
    if memo is None:
        memo = {}
    if key in memo:
        return memo[key]
    raw = rows[key]
    require(len(raw) <= 128 * 1024, "literal size cap")
    parts = []
    total = 0
    def add(text):
        nonlocal total
        require(total + len(text) <= 128 * 1024, "literal expansion cap")
        total += len(text)
        parts.append(text)
    pos = 0
    for match in VAR.finditer(raw):
        add(raw[pos:match.start()])
        add(expand_objects(rows, match[1], allowed, seen + (key,), memo))
        pos = match.end()
    add(raw[pos:])
    value = "".join(parts)
    require("$" not in value, "unsupported Make expression")
    memo[key] = value
    return value

def verify_config_text(p, make, pyconfig, log_tail):
    cfg = p["configure"]
    b = p["build"]
    need = set(cfg["makefile"]) | set(b["objectVars"])
    rows = assignments(make, need)
    require(set(rows) == need, "all selected literal Makefile variables")
    for k, v in cfg["makefile"].items():
        require(rows[k] == v, "corrected Makefile literal mismatch: " + k)
    for a in b["archives"]:
        k = a["objectVariable"]
        names = expand_objects(rows, k, set(b["objectVars"])).split()
        require(all(safe_object(n) == n for n in names) and
                names == b["objectRoles"][k], "ordered generated object graph: " + k)
    for k, v in cfg["macros"]["defined"].items():
        pat = re.compile(r"^\s*#\s*define\s+" + re.escape(k) + r"\s+([^\s]+)\s*$", re.M)
        require(pat.findall(pyconfig) == [v], "target macro mismatch: " + k)
    for k in cfg["macros"]["undefined"]:
        require(not re.search(r"^\s*#\s*define\s+" + re.escape(k) + r"\b", pyconfig, re.M)
                and (re.search(r"/\*\s*#\s*undef\s+" + re.escape(k) + r"\s*\*/", pyconfig) or
                     re.search(r"^\s*#\s*undef\s+" + re.escape(k) + r"\b", pyconfig, re.M)),
                "expected undefined macro: " + k)
    for k, v in cfg["cache"].items():
        require(re.findall(r"^" + re.escape(k) + r"=(.*)$", log_tail, re.M) == [v],
                "actual configure cache observation: " + k)
    return {"correctedConfig": True, "archiveTargets": len(b["archives"]),
            "stockObjectRoles": sum(len(b["objectRoles"][r["objectVariable"]]) for r in b["archives"]),
            "dynamicLoading": False, "makeExecution": 0, "compiler": 0}


def verify_anchors(p, source_root, sdk_root):
    roots = ((canonical_dir(source_root), p["source"]["anchors"]),
             (canonical_dir(sdk_root), p["toolchain"]["anchors"]))
    require(roots[0][0] != roots[1][0], "distinct source and SDK roots")
    checked = 0
    total = 0
    for root, anchors in roots:
        for name, pin in anchors.items():
            require(isinstance(name, str) and
                    all(part not in ("", ".", "..") for part in name.split("/"))
                    and isinstance(pin["bytes"], int) and 0 <= pin["bytes"] <= 8 * 1024 * 1024
                    and HEX64.fullmatch(pin["sha256"]), "exact selected public anchor")
            path = root / name
            f, z = open_regular(path, pin["bytes"])
            with f:
                require(z.st_size == pin["bytes"], "anchor size")
                h = hashlib.sha256()
                left = z.st_size
                while left:
                    block = f.read(min(left, 1024 * 1024))
                    require(block, "short selected public anchor")
                    left -= len(block)
                    h.update(block)
                require(not f.read(1) and h.hexdigest() == pin["sha256"], "anchor SHA")
                unchanged(path, f, z)
            checked += 1
            total += pin["bytes"]
    return {"selectedPublicAnchors": checked, "selectedBytes": total,
            "fullArchiveOrTreeProof": False, "sourceExecution": 0}


def verify_configured(p, root):
    root = canonical_dir(root)
    lim = p["build"]["limits"]
    make = read_small(root / "Makefile", lim["generatedMakefile"])
    header = read_small(root / "pyconfig.h", lim["generatedPyconfig"])
    tail = read_small(root / "config.log", 64 * 1024 * 1024, lim["configLogTail"])
    return verify_config_text(p, make, header, tail)


def inspect_archive(path, expected, index_count, cap):
    f, st = open_regular(path, cap)
    h = hashlib.sha256()
    pos = 0
    offsets, names = [], []
    index = None
    longs = None
    def take(n, keep=True):
        nonlocal pos
        require(0 <= n <= st.st_size - pos, "archive extent")
        out = bytearray()
        left = n
        while left:
            b = f.read(min(left, 1024 * 1024))
            require(b, "short archive body")
            h.update(b)
            left -= len(b)
            pos += len(b)
            if keep:
                out.extend(b)
        return bytes(out)
    with f:
        require(take(8) == b"!<arch>\n", "ordinary GNU archive")
        while pos < st.st_size:
            offset = pos
            hdr = take(60)
            require(hdr[58:60] == b"`\n" and hdr[48:58].strip().isdigit(), "GNU header")
            n = int(hdr[48:58].strip())
            name = hdr[:16].decode("ascii", "strict").strip()
            require(n <= st.st_size - pos, "GNU member extent")
            if name == "/":
                require(index is None and 4 <= n <= 16 * 1024 * 1024, "one bounded GNU index")
                buf = take(n)
                cnt = int.from_bytes(buf[:4], "big")
                require(cnt == index_count and 4 + cnt * 4 <= n, "known index count/range")
                ids = [int.from_bytes(buf[4 + i * 4:8 + i * 4], "big") for i in range(cnt)]
                raw = buf[4 + cnt * 4:].split(b"\0", cnt)
                require(len(raw) == cnt + 1 and all(raw[:cnt]) and not raw[cnt].strip(b"\0"), "bounded exact index names")
                symbols = [v.decode("utf-8", "strict") for v in raw[:cnt]]
                index = (ids, symbols)
            elif name == "//":
                require(longs is None and n <= 1024 * 1024, "one bounded long-name table")
                longs = take(n)
            else:
                if name.startswith("/"):
                    require(longs is not None and name[1:].isdigit(), "long name reference")
                    i = int(name[1:])
                    j = longs.find(b"/\n", i)
                    require(0 <= i < j and (i == 0 or longs[i-2:i] == b"/\n"), "actual long name entry boundary")
                    name = longs[i:j].decode("ascii", "strict")
                else:
                    require(name.endswith("/"), "short GNU member")
                    name = name[:-1]
                require(len(names) < len(expected) and name == expected[len(names)],
                        "exact next ordered member before body")
                require(n >= 8 and take(8) == b"\0asm\x01\0\0\0", "Wasm member magic")
                take(n - 8, False)
                names.append(name)
                offsets.append(offset)
            if n & 1:
                require(take(1) == b"\n", "GNU archive padding")
        offset_set = set(offsets)
        require(pos == st.st_size and not f.read(1) and index is not None and
                all(i in offset_set for i in index[0]), "current GNU index member ownership")
        require(names == expected and len(index[1]) == index_count, "ordered member/index profile")
        unchanged(path, f, st)
    return {"bytes": pos, "sha256": h.hexdigest(), "members": len(names),
            "gnuIndexRows": len(index[1]), "duplicateBasenames": len(names) - len(set(names)),
            "dlIndexNames": sum(n in {"dlopen", "dlerror", "dlsym", "dlclose"} for n in index[1]),
            "structuralMagicOnly": True, "typedABI": False, "actualLink": False}


def verify_archives(p, root):
    root = canonical_dir(root)
    b = p["build"]
    lim = b["limits"]
    total = 0
    records = []
    for r in b["archives"]:
        expected = [Path(n).name for n in b["objectRoles"][r["objectVariable"]]]
        result = inspect_archive(root / r["path"], expected, r["measuredIndexRows"],
                                 min(lim["archiveEach"], lim["archiveAggregate"] - total))
        total += result["bytes"]
        records.append({"role": r["path"], **result})
    return {"archives": records, "selectedBytes": total, "actualLink": False,
            "typedABI": False, "guest": 0, "siteActivation": False}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("command", choices=("plan", "anchors", "configured", "archive-structure"))
    p.add_argument("--build-root", type=Path)
    p.add_argument("--source-root", type=Path)
    p.add_argument("--sdk-root", type=Path)
    args = p.parse_args(argv)
    try:
        profile = read_profile()
        if args.command == "plan":
            require(args.build_root is None and args.source_root is None and args.sdk_root is None, "plan reads no build material")
            result = plan(profile)
        elif args.command == "anchors":
            require(args.build_root is None and args.source_root is not None and args.sdk_root is not None,
                    "exact source and SDK roots")
            result = verify_anchors(profile, args.source_root, args.sdk_root)
        else:
            require(args.build_root is not None and args.source_root is None and args.sdk_root is None, "one explicit build root")
            result = verify_configured(profile, args.build_root) if args.command == "configured" else verify_archives(profile, args.build_root)
        print(json.dumps({"ok": True, "result": result, "compiler": 0, "make": 0,
                          "link": 0, "guest": 0, "siteActivation": False},
                         sort_keys=True, allow_nan=False))
        return 0
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(json.dumps({"ok": False, "error": str(exc), "compiler": 0, "make": 0,
                          "link": 0, "guest": 0}, sort_keys=True), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
