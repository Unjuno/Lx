#!/usr/bin/env python3
"""Path-stable input check for source-built LX objects. Never compiles or links.

Keeps all non-debug Wasm sections, including relocation, linking, code and
target features. Removes only DWARF custom sections and their own relocation
sections. Archives are hashed by ordered member name and section fingerprint,
not ar symbol-table indexes whose offsets depend on debug-record lengths.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import subprocess


def digest(buf):
    return hashlib.sha256(buf).hexdigest()


def require(ok, why):
    if not ok:
        raise ValueError(why)


def uleb(buf, p):
    number = 0
    for j in range(5):
        b = buf[p]
        p += 1
        number |= (b & 127) << (j * 7)
        if not b & 128:
            return number, p
    raise ValueError("expected unsigned WASM varint")


def wasm_object(buf):
    require(buf[:8] == b"\x00asm\x01\x00\x00\x00", "expected native WASM object")
    h = hashlib.sha256(buf[:8])
    p = 8
    while p < len(buf):
        start = p
        section, p = buf[p], p + 1
        size, p = uleb(buf, p)
        end = p + size
        require(end <= len(buf), "truncated WASM section")
        if section == 0:
            n, start_name = uleb(buf, p)
            require(start_name + n <= end, "truncated custom section name")
            name = buf[start_name:start_name + n]
            if name.startswith((b".debug_", b"reloc..debug_", b".zdebug_", b"reloc..zdebug_")):
                p = end
                continue
        h.update(buf[start:end])
        p = end
    return h.hexdigest()


def thin_members(path, ar, root):
    names = subprocess.check_output([str(ar), "t", str(path)], text=True).splitlines()
    for name in names:
        p = Path(name).resolve()
        yield p.name, p.relative_to(root), p.read_bytes()


def regular_members(buf):
    p, long_names = 8, b""
    while p < len(buf):
        header = buf[p:p + 60]
        require(len(header) == 60 and header[-2:] == b"\x60\n", "bad ar header")
        text = header[:16].decode("ascii").strip()
        size = int(header[48:58])
        p += 60
        require(p + size <= len(buf), "truncated ar member")
        value = buf[p:p + size]
        p += size + (size & 1)
        if text == "//":
            long_names = value
            continue
        if text in ("/", "/SYM64/") or text.startswith("__.SYMDEF"):
            continue
        if text.startswith("/") and text[1:].isdigit():
            i = int(text[1:])
            end = long_names.find(b"/\n", i)
            require(end > i, "bad long ar name")
            name = long_names[i:end].decode("utf-8")
        elif text.startswith("#1/"):
            k = int(text[3:])
            name = value[:k].rstrip(b"\x00").decode("utf-8")
            value = value[k:]
        else:
            name = text.removesuffix("/")
        require(bool(name), "empty ar name")
        yield name, value


def member_hash(buf):
    if not buf:
        return "empty:" + digest(buf)
    return "wasm-nondebug:" + wasm_object(buf)


def native_hash(path, ar, root):
    buf = path.read_bytes()
    h = hashlib.sha256()
    if buf.startswith(b"!<thin>\n"):
        h.update(b"thin\n")
        for name, rel, item in thin_members(path, ar, root):
            h.update(f"{name}\t{rel.as_posix()}\t{member_hash(item)}\n".encode())
    elif buf.startswith(b"!<arch>\n"):
        h.update(b"regular\n")
        for name, item in regular_members(buf):
            h.update(f"{name}\t{member_hash(item)}\n".encode())
    else:
        return member_hash(buf)
    return "archive-nondebug:" + h.hexdigest()


def read_plan(plan, root):
    data = plan.read_bytes()
    require(digest(data) == "dad4d6d269008c90d794bc31f1d79414b399a365f8f3c6d7e1294b9e819455dd",
            "unexpected normalized link plan")
    spec = json.loads(data)
    require(spec["schema"] == 1 and len(spec["argv"]) == 340, "unexpected native link plan")
    return [str(root / x.removeprefix("@UPSTREAM@/")) if x.startswith("@UPSTREAM@/") else x
            for x in spec["argv"]]


def native_inputs(cmd, root):
    # Consume paths as data, never replay or evaluate a shell command here.
    cp = root / "build/Python-3.15.2/cross-build/wasm32-wasip1"
    base = {(cp / x).resolve() for x in cmd if x.endswith((".o", ".a")) and x != "Modules/inittab.o"}
    require(len(base) == 312, "expected 312 original objects/archives")
    solver = root / "build/scipy-build/scipy/optimize/_highspy"
    return sorted(base | {solver / n for n in (
        "_core.cpython-315-wasm32-wasi.so", "_highs_options.cpython-315-wasm32-wasi.so", "libhighs.a")})


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("upstream_src", type=Path)
    p.add_argument("--check", type=Path, help="compare against the recorded canonical manifest")
    p.add_argument("--link-plan", type=Path, default=Path(__file__).with_name("native_link_argv.json"))
    a = p.parse_args()
    root = a.upstream_src.resolve()
    ar = root / "build/tools/wasi-sdk-34.0-x86_64-linux/bin/llvm-ar"
    require(digest(ar.read_bytes()) == "aff24388a6589b45837cff1b50c7efaa203efa0e5f1e5f679b70b2d8feded9cf",
            "unexpected llvm-ar")
    cmd = read_plan(a.link_plan, root)
    rows = []
    for f in native_inputs(cmd, root):
        rows.append(f"{f.relative_to(root).as_posix()}\t{native_hash(f, ar, root)}")
    result = "\n".join(rows) + "\n"
    if a.check:
        original = a.check.read_text(encoding="utf-8")
        if original != result:
            raise SystemExit("path-stable native input identities differ; do not reuse the historical proof")
        print(f"{len(rows)} normalized input identities match. No link or guest.")
    else:
        print(result, end="")


if __name__ == "__main__":
    main()
