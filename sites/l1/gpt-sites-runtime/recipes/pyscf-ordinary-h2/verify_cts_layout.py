#!/usr/bin/env python3
"""Verify the exact CTS header and a supplied WASIp1 Clang layout dump.

This is a read-only comparison, not a compiler runner or a provenance check.
The supplied dump must come from the documented target/compiler invocation.
No native object, linkage, import, or runtime behavior is verified here.
"""
import argparse
import hashlib
import json
import os
import re
import stat
import sys
from pathlib import Path

HEADER_PIN = [2677, "d17e0c6145e699887ad303eee443413480c36ebf4a9541856884746c6387d144"]
MAX_LAYOUT = 1 << 20
EXPECTED = {
    "ffi_type": (12, 4, (
        ("size", 0, "size_t", None),
        ("alignment", 4, "unsigned short", None),
        ("type", 6, "unsigned short", None),
        ("elements", 8, "struct _ffi_type **", None),
    )),
    "ffi_cif": (28, 4, (
        ("abi", 0, "ffi_abi", None),
        ("nargs", 4, "unsigned int", None),
        ("arg_types", 8, "ffi_type **", None),
        ("rtype", 12, "ffi_type *", None),
        ("shape", 16, "unsigned int", None),
        ("return_kind", 20, "unsigned char", None),
        ("argument_kind", 21, "unsigned char[5]", 5),
    )),
}
MARKER = "*** Dumping AST Record Layout"
SIZE = re.compile(r"^\s*\|\s*\[sizeof=(\d+),\s*align=(\d+)\]\s*$")
FIELD = re.compile(r"^(.*?)\s+([A-Za-z_][A-Za-z_0-9]*)$")

def _stamp(s):
    return (s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_gid,
            s.st_nlink, s.st_size, s.st_mtime_ns, s.st_ctime_ns)

def read_regular(path, cap):
    """Read one bounded regular file through directory descriptors; no symlinks."""
    if cap < 0:
        raise ValueError("invalid input bound")
    parts = Path(os.path.abspath(os.fspath(path))).parts
    if len(parts) < 2:
        raise ValueError("input must be a file")
    od = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC
    d = os.open(parts[0], od)
    try:
        for part in parts[1:-1]:
            new = os.open(part, od, dir_fd=d)
            os.close(d)
            d = new
        name = parts[-1]
        f = os.open(name, flags, dir_fd=d)
        try:
            initial = os.fstat(f)
            if (not stat.S_ISREG(initial.st_mode) or initial.st_nlink != 1
                    or initial.st_size > cap
                    or _stamp(initial) != _stamp(os.stat(name, dir_fd=d, follow_symlinks=False))):
                raise ValueError("input not a bounded stable regular file")
            data = os.pread(f, initial.st_size + 1, 0)
            if (len(data) != initial.st_size or _stamp(initial) != _stamp(os.fstat(f))
                    or _stamp(initial) != _stamp(os.stat(name, dir_fd=d, follow_symlinks=False))):
                raise ValueError("input changed during read")
            return data
        finally:
            os.close(f)
    finally:
        os.close(d)

def check_header(data, expected=HEADER_PIN):
    if [len(data), hashlib.sha256(data).hexdigest()] != expected:
        raise ValueError("header pin mismatch")

def _record(block):
    direct = []
    kind = None
    size = align = None
    malformed = False
    for line in block.splitlines():
        match = SIZE.fullmatch(line)
        if match:
            if size is not None:
                malformed = True
            size, align = map(int, match.groups())
            continue
        if "|" not in line:
            continue
        left, sep, right = line.partition("|")
        right = right[1:] if right.startswith(" ") else right
        if not right.strip():
            continue
        leading = len(right) - len(right.lstrip(" "))
        if kind is None:
            kind = right.strip()
            if left.strip() != "0":
                malformed = True
            continue
        # Clang prints two additional spaces for direct members, four or more
        # for nested member details. Only direct fields determine this layout.
        if leading != 2:
            continue
        desc = right.strip()
        field = FIELD.fullmatch(desc)
        if not left.strip().isdigit() or not field:
            malformed = True
            continue
        dtype, name = field.groups()
        dtype = re.sub(r"\s+", " ", dtype.strip())
        dtype = re.sub(r"\s*\[\s*(\d+)\s*\]", r"[\1]", dtype)
        array = re.search(r"\[(\d+)\]$", dtype)
        direct.append((name, int(left.strip()), dtype,
                       int(array.group(1)) if array else None))
    return kind, size, align, tuple(direct), malformed

def verify_layout_dump(data):
    """Compare the supplied dump with the two measured target record layouts."""
    if not 0 < len(data) <= MAX_LAYOUT:
        raise ValueError("layout dump is empty or exceeds bound")
    try:
        text = data.decode("utf-8", "strict")
    except UnicodeDecodeError:
        raise ValueError("layout dump is not UTF-8") from None
    records = [_record(block) for block in text.split(MARKER)[1:]]
    out = {}
    for key, (size, align, fields) in EXPECTED.items():
        names = [f[0] for f in fields]
        candidates = [(kind, sz, al, direct, malformed)
                      for kind, sz, al, direct, malformed in records
                      if [v[0] for v in direct] == names]
        if len(candidates) != 1:
            raise ValueError(f"{key}: missing or ambiguous direct field set")
        kind, sz, al, direct, malformed = candidates[0]
        if (malformed or not kind or not kind.startswith("struct ")
                or sz != size or al != align or direct != fields):
            raise ValueError(f"{key}: record layout mismatch")
        out[key] = {
            "size": sz,
            "align": al,
            "members": [{"name": name, "offset": off, "type": dtype,
                         "arrayLength": array} for name, off, dtype, array in direct],
        }
    return out

def compare(header, dump, expected_header=HEADER_PIN):
    """Authenticate the named header and compare only the supplied dump."""
    check_header(header, expected_header)
    return {
        "schema": "lx.pyscf.cts-layout-comparison/v1",
        "GO": True,
        "headerPin": expected_header,
        "layoutDumpPin": [len(dump), hashlib.sha256(dump).hexdigest()],
        "expectedTarget": "wasm32-wasip1",
        "layout": verify_layout_dump(dump),
        "suppliedDumpProvenanceVerified": False,
        "newObjectDwarfVerified": False,
        "nativeLinkVerified": False,
        "runtimeVerified": False,
    }

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--header", required=True, help="exact private CTS header file; stays local")
    parser.add_argument("--layout-dump", required=True, help="supplied Clang AST record-layout stdout")
    args = parser.parse_args(argv)
    try:
        header = read_regular(args.header, HEADER_PIN[0])
        check_header(header)
        dump = read_regular(args.layout_dump, MAX_LAYOUT)
        result = compare(header, dump)
    except ValueError as exc:
        print(f"HOLD: {exc}", file=sys.stderr)
        return 2
    except OSError:
        # Do not echo potentially private input paths or raw diagnostic text.
        print("HOLD: input unavailable or unsafe", file=sys.stderr)
        return 2
    print(json.dumps(result, separators=(",", ":"), ensure_ascii=True))
    return 0

if __name__ == "__main__":
    sys.exit(main())
