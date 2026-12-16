"""Read-only QuTiP compact startup input audit (not linker/load admission)."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys

SDK, SCIPY, BLAS = "llvm_nm", "scipy_blas", "openblas"
COMPACT = {"base", "convert", "dispatch"}
PINS = {
    SDK: "54cfa94e7cbf1e4c13b7be58c4df63c7d1981f69898187f9e289e44ce8f135f0",
    SCIPY: "6ad0b24b6f928a701167ae0169ca1cd45a1737d13bbf882dfe29b66f04327d37",
    BLAS: "81d7c1f41050e67a6751631d4052991e82eea64bd6771d0288a4edb5165bc234",
}
WASM = b"\0asm\x01\0\0\0"
AR = b"!<arch>\n"
UNDEFINED = {"U", "v", "w"}  # GNU unique "u" is defined.
NON_STRONG = UNDEFINED | {"V", "W", "C", "u"}
VALID_TYPES = NON_STRONG | set("ABDGIRSTN")
MEMBER = "meson-generated_cython_blas.c.o"


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def exact(path, pin, limit):
    check(re.fullmatch(r"[a-f0-9]{64}", pin) is not None, "invalid SHA-256")
    check(path.is_file() and 0 < path.stat().st_size <= limit, "missing/oversize " + path.name)
    data = path.read_bytes()
    check(len(data) <= limit and sha256(data).hexdigest() == pin, "digest mismatch " + path.name)
    return data


def leb(data, p, end):
    value = 0
    for shift in range(0, 35, 7):
        check(p < end, "truncated wasm LEB")
        byte = data[p]
        p += 1
        value |= (byte & 127) << shift
        if not byte & 128:
            check(value <= 0xffffffff, "oversize wasm LEB")
            return value, p
    raise ValueError("oversize wasm LEB")


def wasm_object(data):
    check(data.startswith(WASM), "not a wasm v1 binary")
    pos, names = 8, set()
    while pos < len(data):
        kind = data[pos]
        size, pos = leb(data, pos + 1, len(data))
        end = pos + size
        check(end <= len(data), "truncated wasm section")
        if kind == 0:
            n, i = leb(data, pos, end)
            check(i + n <= end, "truncated wasm custom name")
            names.add(data[i:i+n])
        pos = end
    check({b"linking", b"reloc.CODE"} <= names, "not a code-relocatable wasm object")


def rows(output, prefix, archive):
    result = defaultdict(list)
    for line in output.splitlines():
        check(line.startswith(prefix), "unexpected llvm-nm path")
        name, sep, body = line[len(prefix):].partition(": ")
        assert_prefix = bool(re.fullmatch(r"\[[^\[\]\r\n]+\]", name)) if archive else name == ""
        fields = body.split()
        check(bool(sep) and assert_prefix and len(fields) == 4, "unexpected llvm-nm row")
        symbol, kind, *values = fields
        check(kind in VALID_TYPES and all(re.fullmatch(r"[a-fA-F0-9]+", v) for v in values),
              "unknown llvm-nm symbol encoding")
        result[symbol].append((name[1:-1] if archive else "", kind))
    check(bool(result), "no external symbols")
    return result


def nm(tool, path, archive):
    run = subprocess.run(
        [str(tool), "-A", "-P", "--extern-only", "--no-demangle", str(path)],
        check=True, capture_output=True, text=True, encoding="utf-8", timeout=15,
        env={"LC_ALL": "C"},
    )
    check(len(run.stdout) <= 16 * 1024 * 1024, "oversize symbol stream")
    allowed = re.compile(re.escape(str(path)) + r"\[[^\[\]\r\n]+\]: no symbols")
    check(all(archive and allowed.fullmatch(line) for line in run.stderr.splitlines()),
          "llvm-nm diagnostics")
    return rows(run.stdout, str(path), archive), len(run.stderr.splitlines())


def strong(symbol_rows):
    return [member for member, kind in symbol_rows if kind not in NON_STRONG]


def initialize(symbols, name, member):
    inits = {s: strong(records) for s, records in symbols.items()
             if s.startswith("PyInit_") and strong(records)}
    check(inits == {"PyInit_" + name: [member]}, "missing/duplicate/unexpected initializer " + name)
    check((member, "T") in symbols["PyInit_" + name], "initializer is not text")


def summarize_direct(symbols_by_label):
    providers = defaultdict(list)
    for name, symbols in symbols_by_label.items():
        for symbol, records in symbols.items():
            providers[symbol].extend(name for _ in strong(records))
    return {key: value for key, value in sorted(providers.items()) if len(value) > 1}


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        check(key not in result, "duplicate manifest key " + key)
        result[key] = value
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", help="JSON input manifest, or - for stdin")
    args = parser.parse_args()
    source = Path(args.manifest).resolve()
    root = Path.cwd() if args.manifest == "-" else source.parent
    if args.manifest == "-":
        raw = sys.stdin.buffer.read(65537)
    else:
        with source.open("rb") as stream:
            raw = stream.read(65537)
    check(len(raw) <= 65536, "oversize manifest")
    plan = json.loads(raw, object_pairs_hook=unique_keys)
    profile = plan["profile"]
    check(profile in {"compact", "provider-only"} and
          {"profile", SDK, "objects"} <= plan.keys() <= {"profile", SDK, "objects", SCIPY, BLAS},
          "unexpected manifest")
    check((SCIPY in plan) == (BLAS in plan), "BLAS providers must be paired")
    check(profile != "provider-only" or SCIPY in plan, "provide BLAS archive pair")
    entries = plan["objects"]
    check(isinstance(entries, dict) and entries.keys() == (COMPACT if profile == "compact" else set()),
          "provide exactly the inputs for the named profile")
    tool = (root / plan[SDK]).resolve()
    limit = 64 * 1024 * 1024
    exact(tool, PINS[SDK], limit)

    def scan_archive(key):
        archive = (root / plan[key]).resolve()
        data = exact(archive, PINS[key], limit)
        check(data.startswith(AR), "not a normal ar archive: " + archive.name)
        result, ignored = nm(tool, archive, True)
        exact(archive, PINS[key], limit)
        return result, {"bytes": len(data), "sha256": PINS[key], "no_symbol_members": ignored}

    scipy, blas, chains = {}, {}, {}
    scipy_stats = blas_stats = None
    if SCIPY in plan:
        scipy, scipy_stats = scan_archive(SCIPY)
        blas, blas_stats = scan_archive(BLAS)
        initialize(scipy, "cython_blas", MEMBER)
        check({member for items in scipy.values() for member, _ in items} == {MEMBER},
              "unexpected SciPy archive member")
        for symbol in ("zcopy", "zaxpy", "zswap"):
            wrapper, kernel = symbol + "_", symbol + "_k"
            check(scipy.get(wrapper) == [(MEMBER, "U")], "wrong SciPy BLAS reference " + wrapper)
            check(strong(blas.get(wrapper, [])) == [symbol + ".o"]
                  and (symbol + ".o", "U") in blas.get(kernel, [])
                  and strong(blas.get(kernel, [])) == [kernel + ".o"],
                  "BLAS wrapper/kernel mismatch " + symbol)
            chains[symbol] = [MEMBER, symbol + ".o", kernel + ".o"]

    direct, direct_stats, missing = {}, {}, []
    for name, spec in sorted(entries.items()):
        check(spec.keys() == {"path", "sha256"}, "invalid object manifest entry " + name)
        path, pin = (root / spec["path"]).resolve(), spec["sha256"]
        check(re.fullmatch(r"[a-f0-9]{64}", pin) is not None, "invalid pin for " + name)
        if not path.is_file():
            missing.append(name)
            continue
        data = exact(path, pin, 8 * 1024 * 1024)
        wasm_object(data)
        syms, _ = nm(tool, path, False)
        exact(path, pin, 8 * 1024 * 1024)
        initialize(syms, name, "")
        direct[name] = syms
        direct_stats[name] = {"bytes": len(data), "sha256": pin,
                              "_idxint_size": syms.get("_idxint_size", []),
                              "external_names": len(syms)}
    collisions = summarize_direct(direct)
    required = {name for table in direct.values() for name, records in table.items()
                if any(kind == "U" for _, kind in records)}
    provided = {name for table in direct.values() for name, records in table.items()
                if any(kind not in UNDEFINED for _, kind in records)}
    # These are only potential providers in archives, not a simulated link.
    scipy_undefined = {s for s, imports in scipy.items() if any(t == "U" for _, t in imports)}
    archive_hits = {s: strong(blas.get(s, [])) for s in scipy_undefined}
    report = {
        "scope": "static scan; no link, capsule load, import or guest",
        "profile": profile, "missing_qutip_objects": missing,
        "status": ("strong_collision" if collisions else "missing_objects" if missing else
                   "objects_scanned" if direct else "provider_only"),
        "symbol_reader_sha256": PINS[SDK],
        "scipy_blas": scipy_stats, "openblas": blas_stats,
        "observed_blas_chains": chains, "direct_qutip_objects": direct_stats,
        "strong_duplicate_definitions": collisions,
        "strong_undefined_outside_direct_inputs": sorted(required - provided),
        "scipy_strong_undefined": len(scipy_undefined),
        "scipy_undefined_one_openblas_provider": sum(len(x) == 1 for x in archive_hits.values()),
        "scipy_undefined_without_openblas_provider_count": sum(not x for x in archive_hits.values()),
    }
    print(json.dumps(report, sort_keys=True, indent=2))
    return 1 if collisions or missing else 0


if __name__ == "__main__":
    raise SystemExit(main())
