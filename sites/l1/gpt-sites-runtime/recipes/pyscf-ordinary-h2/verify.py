#!/usr/bin/env python3
"""Pinned source/data staging and genuine WASIp1 compile-only profile verification.

This host tool never downloads, links, installs packages, or runs a Wasm guest.
The public recipe intentionally requires private derivative source inputs supplied
by the caller. Missing or wrong material is a HOLD, not a synthetic substitute.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import shlex
import signal
import stat
import subprocess
import sys
import tarfile
import time
import zipfile

HERE = Path(__file__).resolve().parent
MAX_OBJECT = 32 * 1024 * 1024
VALTYPES = {0x7f, 0x7e, 0x7d, 0x7c, 0x7b, 0x70, 0x6f, 0x69}
PLACEHOLDER = re.compile(r"\$\{([A-Z_]+)\}")


class Hold(Exception):
    """A material, machine ABI, or execution precondition failed."""


def require(condition, message):
    if not condition:
        raise Hold(message)


def identity(blob):
    return {"bytes": len(blob), "sha256": hashlib.sha256(blob).hexdigest()}


def git_blob(blob):
    return hashlib.sha1(b"blob " + str(len(blob)).encode() + b"\0" + blob).hexdigest()


def safe_relative(name):
    require(isinstance(name, str) and name and "\\" not in name and "\0" not in name,
            "invalid relative material name")
    p = PurePosixPath(name)
    require(not p.is_absolute() and name == p.as_posix() and
            all(x not in ("", ".", "..") for x in p.parts), "noncanonical material name")
    return p


def regular_bytes(root, name, cap):
    """No symlink traversal; return one exact bounded regular file."""
    p = safe_relative(name)
    root = Path(root).absolute()
    require(root.is_dir() and root.resolve() == root, "input root is not a canonical directory")
    path = root.joinpath(*p.parts)
    require(path.resolve() == path and path.is_file() and not path.is_symlink(),
            "missing/nonregular exact material: " + name)
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    try:
        s = os.fstat(fd)
        require(stat.S_ISREG(s.st_mode) and s.st_size <= cap, "bounded regular file: " + name)
        with os.fdopen(os.dup(fd), "rb") as f:
            b = f.read(cap + 1)
        after = os.fstat(fd)
        require(len(b) == s.st_size and (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns) ==
                (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns),
                "material changed while reading: " + name)
        return b
    finally:
        os.close(fd)


def check_pin(data, row, label):
    require(identity(data) == {"bytes": row["bytes"], "sha256": row["sha256"]},
            "material pin mismatch: " + label)
    if "gitBlob" in row:
        require(git_blob(data) == row["gitBlob"], "Git blob mismatch: " + label)


def collect_archive(path, spec, requests):
    p = Path(path).absolute()
    compressed = regular_bytes(p.parent, p.name, spec["archive"]["bytes"])
    check_pin(compressed, spec["archive"], spec["id"] + " official tar")
    # Bound the authenticated expanded archive; do not extract any unselected entry.
    with gzip.GzipFile(fileobj=io.BytesIO(compressed), mode="rb") as f:
        expanded = f.read(spec["expanded"]["bytes"] + 1)
    check_pin(expanded, spec["expanded"], spec["id"] + " expanded tar")
    selected = {}
    targets = {spec["root"] + "/" + name: name for name in requests}
    with tarfile.open(fileobj=io.BytesIO(expanded), mode="r:") as tf:
        for item in tf:
            if item.name not in targets:
                continue
            name = targets[item.name]
            require(name not in selected and item.isfile() and not (item.issym() or item.islnk()),
                    "selected tar member is duplicate or not regular: " + name)
            expected = requests[name]
            require(item.size == expected["bytes"], "selected tar member size: " + name)
            source = tf.extractfile(item)
            require(source is not None, "selected tar member missing: " + name)
            with source:
                body = source.read(expected["bytes"] + 1)
            check_pin(body, expected, name)
            selected[name] = body
    require(set(selected) == set(requests), "some pinned tar members are missing")
    return selected


def collect_wheel(path, spec, requests):
    p = Path(path).absolute()
    b = regular_bytes(p.parent, p.name, spec["archive"]["bytes"])
    check_pin(b, spec["archive"], "official ASE wheel")
    selected = {}
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        for item in z.infolist():
            if item.filename not in requests:
                continue
            name = item.filename
            row = requests[name]
            mode = item.external_attr >> 16
            require(name == item.orig_filename and name not in selected and
                    not item.is_dir() and not stat.S_ISLNK(mode) and item.file_size == row["bytes"],
                    "unsafe or duplicate selected wheel member: " + name)
            with z.open(item) as f:
                body = f.read(row["bytes"] + 1)
            check_pin(body, row, name)
            selected[name] = body
    require(set(selected) == set(requests), "some pinned wheel members are missing")
    return selected


def load_recipe(base=HERE):
    base = Path(base)
    r = json.loads((base / "recipe.json").read_bytes())
    require(r["schema"] == "lx.portable-recipe/v1" and r["id"] == "pyscf-ordinary-h2"
            and r["target"] == "wasm32-wasip1" and r["stage"] == "compile-only",
            "unsupported recipe")
    names = {"native.json", "data.json", "abi.json", "cp-headers.json"}
    require(set(r["manifests"]) == names, "manifest roster")
    manifests = {}
    for name in sorted(names):
        v = (base / name).read_bytes()
        check_pin(v, r["manifests"][name], name)
        manifests[name] = json.loads(v)
    native = manifests["native.json"]
    data = manifests["data.json"]
    abi = manifests["abi.json"]["roles"]
    headers = manifests["cp-headers.json"]["files"]
    require(len(native["materials"]) == 65 and len(data["materials"]) == 76 and
            len(native["jobs"]) == 32 and len(abi) == 32 and len(headers) == 264,
            "bounded fixed profile role roster")
    materials = native["materials"] + data["materials"]
    keys = [(v["group"], str(safe_relative(v["path"]))) for v in materials]
    require(len(set(keys)) == len(keys), "duplicate stage role")
    require(set(abi) == {j["id"] for j in native["jobs"]}, "ABI/job role mismatch")
    require(len({j["object"] for j in native["jobs"]}) == 32, "duplicate native output")
    expected_sources = {v["member"] for v in materials if v["input"] == "private"}
    require(set(r["privatePrerequisites"]) == expected_sources |
            {"cp31318-flat-target-headers", "wasi-sdk-34-local-toolchain"},
            "private prerequisite roster")
    return r, native, data, abi, headers


def staged_name(row):
    return row["group"] + "/" + row["path"]


def write_new_tree(output, bodies):
    output = Path(output).absolute()
    require(output.parent.is_dir() and output.parent.resolve() == output.parent and
            not os.path.lexists(output), "output must be a new directory in an existing canonical parent")
    output.mkdir(mode=0o700)
    for name, b in sorted(bodies.items()):
        p = output.joinpath(*safe_relative(name).parts)
        p.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        require(p.parent.resolve() == p.parent, "output parent alias")
        with p.open("xb") as f:
            f.write(b)
        p.chmod(0o600)
    return output


def stage(args, loaded):
    r, native, data, _, _ = loaded
    mats = native["materials"] + (data["materials"] if args.stage_data else [])
    requests = {key: {} for key in ("pyscf", "libcint", "ase")}
    for row in mats:
        if row["input"] != "private":
            group, name = row["input"], row["member"]
            prior = requests[group].get(name)
            if prior:
                require(prior["sha256"] == row["sha256"], "conflicting official name")
            requests[group][name] = row
        elif "upstream" in row:
            # The altered file is supplied separately; verify its genuine original too.
            upstream = row["upstream"]
            requests[upstream["source"]][upstream["member"]] = upstream
    inputs = {v["id"]: v for v in r["publicInputs"]}
    bodies = {
        "pyscf": collect_archive(args.pyscf_archive, inputs["pyscf"], requests["pyscf"]),
        "libcint": collect_archive(args.libcint_archive, inputs["libcint"], requests["libcint"]),
    }
    if args.stage_data:
        require(args.ase_wheel is not None, "ASE wheel is required for the 72-file data overlay")
        bodies["ase"] = collect_wheel(args.ase_wheel, inputs["ase"], requests["ase"])
    out = {}
    for row in mats:
        if row["input"] == "private":
            b = regular_bytes(args.private_inputs, row["member"], row["bytes"])
        else:
            b = bodies[row["input"]][row["member"]]
        check_pin(b, row, staged_name(row))
        out[staged_name(row)] = b
    # Every input was authenticated before creating the output directory.
    root = write_new_tree(args.output, out)
    for name, b in out.items():
        require(regular_bytes(root, name, len(b)) == b, "staged byte readback: " + name)
    return {"status": "SOURCE_STAGE_GO", "nativeSourceFiles": len(native["materials"]),
            "dataRoles": len(data["materials"]) if args.stage_data else 0,
            "runtimeFiles": 72 if args.stage_data else 0,
            "notices": 4 if args.stage_data else 0,
            "guest": "NOT_RUN", "linked": False}


class Reader:
    def __init__(self, b, p=0, e=None):
        self.b = b
        self.p = p
        self.e = len(b) if e is None else e
        require(0 <= p <= self.e <= len(b), "Wasm reader interval")

    def take(self, n):
        require(0 <= n <= self.e - self.p, "Wasm truncated field")
        a = self.p
        self.p += n
        return self.b[a:self.p]

    def byte(self):
        return self.take(1)[0]

    def u(self):
        v = 0
        for j in range(5):
            c = self.byte()
            v |= (c & 127) << (7 * j)
            if not c & 128:
                require(v <= 0xffffffff, "Wasm u32 overflow")
                return v
        raise Hold("bad Wasm u32 LEB")

    def signed(self, width=5):
        for _ in range(width):
            if not self.byte() & 128:
                return
        raise Hold("bad Wasm signed LEB")

    def name(self):
        return self.take(self.u()).decode("utf-8", "strict")

    def end(self):
        require(self.p == self.e, "unconsumed Wasm field")


def limits(r):
    flag = r.u()
    require(flag in (0, 1, 2, 3), "unsupported memory/table limits")
    lo = r.u()
    if flag & 1:
        require(lo <= r.u(), "invalid memory/table limits")


def decode_wasm(b):
    """Only relocatable object ABI and actual CODE frame/type-relocation evidence."""
    require(b[:8] == b"\0asm\1\0\0\0" and len(b) <= MAX_OBJECT, "not a bounded Wasm v1 object")
    r = Reader(b, 8)
    core, custom = {}, {}
    ordinal = 0
    while r.p < r.e:
        kind, length = r.byte(), r.u()
        lo = r.p
        hi = lo + length
        require(hi <= r.e and ordinal < 96, "section bounds")
        if kind == 0:
            q = Reader(b, lo, hi)
            name = q.name()
            require(name not in custom, "duplicate custom section")
            custom[name] = (ordinal, q.p, hi)
        else:
            require(1 <= kind <= 13 and kind not in core, "invalid/duplicate core section")
            core[kind] = (ordinal, lo, hi)
        r.p = hi
        ordinal += 1
    require("linking" in custom and 8 not in core and 1 in core and 3 in core and 10 in core,
            "requires genuine relocatable object with TYPE/FUNCTION/CODE; no implicit start")
    def section(k):
        return Reader(b, *core[k][1:])
    q = section(1)
    types = []
    for _ in range(q.u()):
        require(q.byte() == 0x60, "nonfunction Wasm type")
        params, results = list(q.take(q.u())), list(q.take(q.u()))
        require(all(x in VALTYPES for x in params + results), "unsupported value type")
        types.append([params, results])
    q.end()
    imports = {k: [] for k in range(5)}
    if 2 in core:
        q = section(2)
        for _ in range(q.u()):
            module, name, kind = q.name(), q.name(), q.byte()
            require(kind in imports, "unsupported import kind")
            if kind == 0:
                t = q.u()
                require(t < len(types), "function import type")
                imports[0].append((name, types[t]))
            elif kind == 1:
                q.byte()
                limits(q)
                imports[kind].append(name)
            elif kind == 2:
                limits(q)
                imports[kind].append(name)
            elif kind == 3:
                q.byte()
                q.byte()
                imports[kind].append(name)
            else:
                q.byte()
                q.u()
                imports[kind].append(name)
        q.end()
    q = section(3)
    declarations = [q.u() for _ in range(q.u())]
    q.end()
    require(all(t < len(types) for t in declarations), "bad function declaration")
    q = section(10)
    require(q.u() == len(declarations), "CODE/declaration count mismatch")
    code = {}
    for i, t in enumerate(declarations):
        n = q.u()
        lo, hi = q.p, q.p + n
        require(lo < hi <= q.e and b[hi - 1] == 0x0b, "invalid CODE frame/end")
        h = Reader(b, lo, hi)
        for _ in range(h.u()):
            h.u()
            require(h.byte() in VALTYPES, "invalid local value type")
        code[i + len(imports[0])] = (lo, hi, h.p, types[t])
        q.p = hi
    q.end()
    q = Reader(b, *custom["linking"][1:])
    require(q.u() == 2, "unsupported linking version")
    sym = None
    while q.p < q.e:
        key, n = q.byte(), q.u()
        lo, hi = q.p, q.p + n
        require(hi <= q.e, "linking subsection bounds")
        if key == 8:
            require(sym is None, "duplicate symbol table")
            sym = Reader(b, lo, hi)
        q.p = hi
    require(sym is not None, "missing linking symbol table")
    segments = []
    if 11 in core:
        d = section(11)
        for _ in range(d.u()):
            flag = d.u()
            require(flag in (0, 1, 2), "unsupported DATA framing")
            if flag == 2:
                d.u()
            if flag != 1:
                op = d.byte()
                if op in (0x41, 0xd0):
                    d.signed()
                elif op == 0x42:
                    d.signed(10)
                elif op == 0x43:
                    d.take(4)
                elif op == 0x44:
                    d.take(8)
                elif op in (0x23, 0xd2):
                    d.u()
                else:
                    raise Hold("unsupported DATA offset expression")
                require(d.byte() == 0x0b, "DATA offset expression end")
            size = d.u()
            lo = d.p
            d.take(size)
            segments.append((lo, d.p))
        d.end()
    defined, undefined, data_symbols, symbols = {}, {}, {}, []
    for _ in range(sym.u()):
        k, flags = sym.byte(), sym.u()
        if k in (0, 2, 4, 5):
            ix = sym.u()
            imp_kind = {0: 0, 2: 3, 4: 4, 5: 1}[k]
            if flags & 16:
                require(ix < len(imports[imp_kind]), "undefined symbol index")
                value = imports[imp_kind][ix]
                name = sym.name() if flags & 64 else value[0] if k == 0 else value
                if k == 0:
                    require(name not in undefined, "duplicate callable import " + name)
                    undefined[name] = value[1]
                symbols.append((k, name, value[1] if k == 0 else None))
            else:
                name = sym.name()
                if k == 0:
                    require(ix in code, "function symbol has no actual CODE frame")
                    if not flags & 2:
                        require(name not in defined, "duplicate nonlocal callable D " + name)
                        defined[name] = (code[ix][3], ix, flags)
                symbols.append((k, name, code[ix][3] if k == 0 else None))
        elif k == 1:
            name = sym.name()
            if not flags & 16:
                segment, offset, size = sym.u(), sym.u(), sym.u()
                require(segment < len(segments) and offset + size <= segments[segment][1] - segments[segment][0],
                        "defined data symbol outside ACTUAL DATA")
                data_symbols[name] = (segments[segment][0] + offset, size)
            symbols.append((k, name, None))
        elif k == 3:
            sym.u()
            symbols.append((k, "(section)", None))
        else:
            raise Hold("unsupported linking symbol kind")
    sym.end()
    indirect = []
    if "reloc.CODE" in custom:
        q = Reader(b, *custom["reloc.CODE"][1:])
        require(q.u() == core[10][0], "wrong reloc.CODE target ordinal")
        base = core[10][1]
        for _ in range(q.u()):
            kind, off, ix = q.u(), q.u(), q.u()
            require(0 <= kind <= 26 and 0 <= off < core[10][2] - base, "relocation bounds")
            if kind in (3,4,5,8,9,11,14,15,16,17,21,22,23,25):
                q.signed(10 if kind in (14,15,16,17,22,25) else 5)
            if kind == 6:
                loc = base + off
                owner = [i for i, (lo, hi, start, _) in code.items() if start < loc < hi]
                require(len(owner) == 1 and ix < len(types) and b[loc-1] == 0x11,
                        "type relocation is not an actual call_indirect immediate")
                indirect.append((owner[0], types[ix]))
        q.end()
    data_reloc = []
    if "reloc.DATA" in custom:
        require(11 in core, "DATA reloc without DATA section")
        q = Reader(b, *custom["reloc.DATA"][1:])
        require(q.u() == core[11][0], "wrong reloc.DATA target ordinal")
        base = core[11][1]
        for _ in range(q.u()):
            kind, off, ix = q.u(), q.u(), q.u()
            addend = None
            require(0 <= kind <= 26 and 0 <= off < core[11][2] - base and ix < len(symbols),
                    "DATA relocation bounds")
            if kind in (3,4,5,8,9,11,14,15,16,17,21,22,23,25):
                q.signed(10 if kind in (14,15,16,17,22,25) else 5)
            data_reloc.append((base + off, kind, symbols[ix]))
        q.end()
    return {"defined": defined, "undefined": undefined, "CODE": len(code), "indirect": indirect,
            "dataSymbols": data_symbols, "dataReloc": data_reloc}


def verify_role(data, role, spec):
    v = decode_wasm(data)
    require(v["CODE"] == spec["codeCount"] and len(v["indirect"]) == spec["indirectCount"],
            "actual CODE/indirect count mismatch: " + role)
    for name, expected in spec["requiredD"].items():
        require(name in v["defined"] and v["defined"][name][0] == expected,
                "missing or mistyped actual D/CODE: " + role + "/" + name)
    for name, expected in spec.get("requiredU", {}).items():
        require(v["undefined"].get(name) == expected, "required actual U type: " + role + "/" + name)
    if "callableU" in spec:
        require(v["undefined"] == spec["callableU"], "actual callable U roster/type mismatch: " + role)
    if "registryTable" in spec:
        table = spec["registryTable"]
        require(table["symbol"] in v["dataSymbols"], "actual registry DATA table missing")
        base, length = v["dataSymbols"][table["symbol"]]
        require(length == table["bytes"] == (table["entries"]+1)*8 and data[base+length-8:base+length] == b"\0"*8,
                "actual registry table extent/sentinel")
        rel = sorted(x for x in v["dataReloc"] if base <= x[0] < base+length)
        require(len(rel) == 2*table["entries"], "actual registry reloc count")
        names = []
        for i in range(table["entries"]):
            n, t = rel[2*i:2*i+2]
            require(n[0] == base+i*8 and n[1] == 5 and n[2][0] == 1 and
                    t[0] == base+i*8+4 and t[1] == 2 and t[2][0] == 0 and t[2][2] == [[],[127]],
                    "actual ordered typed registry initializer pair")
            names.append(t[2][1])
        require(names.count(table["newOwner"]) == 1, "new registry initializer is not unique")
    if role == "pyscf/cts_typed":
        require(len(spec["requiredD"]) == 27 and len(v["indirect"]) == 27, "finite CTS wire roster")
        for name, expected in spec["requiredD"].items():
            param, result = expected
            require(param and param[0] == 0x7f, "CTS first target pointer")
            index = v["defined"][name][1]
            got = [t for owner, t in v["indirect"] if owner == index]
            require(got == [[param[1:], result]], "actual CTS call_indirect type mismatch: " + name)
    return {"role": role, "code": v["CODE"], "indirect": len(v["indirect"]),
            "requiredD": len(spec["requiredD"]), "callableU": len(v["undefined"])}


def verify_native(root, native, abi):
    summary = []
    for j in native["jobs"]:
        b = regular_bytes(root, j["object"], MAX_OBJECT)
        summary.append(verify_role(b, j["id"], abi[j["id"]]))
    return {"status": "COMPILE_ONLY_ABI_GO", "objects": len(summary), "roles": summary,
            "scientificRuntime": "NOT_RUN", "linked": False}


# The selected data overlay is independently verifiable without native
# source inputs, package installation, or a live runtime tree.
_RUNTIME_PREFIX = "usr/local/lib/python3.13/site-packages/"
_SELECTED_NOTICES = {
    "notices/PySCF-2.8.0/LICENSE",
    "notices/ASE-3.25.0/COPYING",
    "notices/ASE-3.25.0/COPYING.LESSER",
    "notices/ASE-3.25.0/LICENSE",
}
_DATA_CAP = 8 * 1024 * 1024
_DIR_OPEN = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
_FILE_OPEN = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)


def file_stamp(s):
    return (s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_gid, s.st_nlink,
            s.st_size, s.st_mtime_ns, s.st_ctime_ns)


def read_selected_data_leaf(root_fd, name, expected):
    """Open each component nofollow relative to the anchored input root."""
    parts = safe_relative(name).parts
    require(0 <= expected <= _DATA_CAP, "bounded data material")
    chain = []
    fd = os.dup(root_fd)
    try:
        for component in parts[:-1]:
            child = os.open(component, _DIR_OPEN, dir_fd=fd)
            try:
                stamp = file_stamp(os.fstat(child))
                require(stat.S_ISDIR(os.fstat(child).st_mode) and
                        stamp == file_stamp(os.stat(component, dir_fd=fd, follow_symlinks=False)),
                        "data directory changed: " + name)
            except BaseException:
                os.close(child)
                raise
            chain.append((fd, component, stamp))
            fd = child
        leaf = parts[-1]
        file_fd = os.open(leaf, _FILE_OPEN, dir_fd=fd)
        try:
            s = os.fstat(file_fd)
            stamp = file_stamp(s)
            require(stat.S_ISREG(s.st_mode) and s.st_size == expected and
                    stamp == file_stamp(os.stat(leaf, dir_fd=fd, follow_symlinks=False)),
                    "exact data leaf size/identity: " + name)
            with os.fdopen(os.dup(file_fd), "rb") as f:
                b = f.read(expected + 1)
                require(f.read(1) == b"", "data leaf has trailing bytes: " + name)
            require(len(b) == expected and stamp == file_stamp(os.fstat(file_fd)) ==
                    file_stamp(os.stat(leaf, dir_fd=fd, follow_symlinks=False)),
                    "data leaf changed while reading: " + name)
        finally:
            os.close(file_fd)
        for parent_fd, component, stamp in chain:
            require(stamp == file_stamp(os.stat(component, dir_fd=parent_fd, follow_symlinks=False)),
                    "data directory changed while reading: " + name)
        return b
    finally:
        os.close(fd)
        for parent_fd, _, _ in reversed(chain):
            os.close(parent_fd)


def selected_data_roles(data, layout):
    require(layout in ("stage", "overlay", "overlay-zip"), "explicit data layout required")
    rows = data["materials"]
    require(len(rows) == 76 and all(r["group"] == "data" for r in rows), "fixed 76 data roles")
    names = [str(safe_relative(r["path"])) for r in rows]
    require(len(set(names)) == 76, "duplicate data role")
    runtime = [x for x in names if x.startswith(_RUNTIME_PREFIX)]
    require(len(runtime) == 72 and
            sum(x.startswith(_RUNTIME_PREFIX + "pyscf/") for x in runtime) == 59 and
            sum(x.startswith(_RUNTIME_PREFIX + "ase/") for x in runtime) == 13 and
            set(names).difference(runtime) == _SELECTED_NOTICES,
            "exact ordinary H2 data role partition")
    require(sum(r["bytes"] for r in rows) <= _DATA_CAP and
            all(0 <= r["bytes"] <= _DATA_CAP and "gitBlob" in r for r in rows),
            "bounded pinned data roster")
    return [(r, staged_name(r) if layout == "stage" else
             ("tree/" + r["path"] if r["path"] in runtime else r["path"]))
            for r in rows]


def verify_data(root, data, layout):
    """Read each selected data role once. Never extract or execute the tree."""
    selected = selected_data_roles(data, layout)
    root = Path(root).absolute()
    require(root.resolve() == root, "canonical data input path")
    sizes = {"runtime": 0, "notices": 0}
    def verify_one(row, name, b):
        check_pin(b, row, name)
        sizes["runtime" if row["path"].startswith(_RUNTIME_PREFIX) else "notices"] += len(b)
    if layout == "overlay-zip":
        fd = os.open(root, _FILE_OPEN)
        try:
            ss = os.fstat(fd)
            stamp = file_stamp(ss)
            require(stat.S_ISREG(ss.st_mode) and 0 < ss.st_size <= 32 * 1024 * 1024 and
                    stamp == file_stamp(os.stat(root, follow_symlinks=False)),
                    "bounded canonical data ZIP")
            with os.fdopen(os.dup(fd), "rb") as f, zipfile.ZipFile(f) as z:
                infos = z.infolist()
                require(len(infos) <= 4096, "bounded data ZIP central directory")
                for row, name in selected:
                    hits = [i for i in infos if i.filename == name]
                    require(len(hits) == 1, "missing or duplicate ZIP role: " + name)
                    i = hits[0]
                    mode = i.external_attr >> 16
                    require(i.orig_filename == name and not i.is_dir() and not i.flag_bits & 1 and
                            i.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED) and
                            (not mode or stat.S_ISREG(mode)) and i.file_size == row["bytes"],
                            "selected regular ZIP data role: " + name)
                    with z.open(i) as leaf:
                        b = leaf.read(row["bytes"] + 1)
                        require(len(b) == row["bytes"] and leaf.read(1) == b"",
                                "selected ZIP data bounds: " + name)
                    verify_one(row, name, b)
            require(stamp == file_stamp(os.fstat(fd)) ==
                    file_stamp(os.stat(root, follow_symlinks=False)) and root.resolve() == root,
                    "data ZIP changed while reading")
        finally:
            os.close(fd)
    else:
        root_fd = os.open(root, _DIR_OPEN)
        try:
            stamp = file_stamp(os.fstat(root_fd))
            require(stat.S_ISDIR(os.fstat(root_fd).st_mode) and
                    stamp == file_stamp(os.stat(root, follow_symlinks=False)), "canonical data root")
            for row, name in selected:
                verify_one(row, name, read_selected_data_leaf(root_fd, name, row["bytes"]))
            require(stamp == file_stamp(os.fstat(root_fd)) ==
                    file_stamp(os.stat(root, follow_symlinks=False)) and root.resolve() == root,
                    "data root changed while reading")
        finally:
            os.close(root_fd)
    return {"status": "SELECTED_DATA_GO", "layout": layout, "roles": len(selected),
            "runtimeFiles": 72, "runtimeBytes": sizes["runtime"], "selectedNotices": 4,
            "noticeBytes": sizes["notices"], "totalBytes": sum(sizes.values()),
            "unselected": "NOT_CHECKED", "distributionReview": "NOT_ESTABLISHED",
            "sourceExecuted": False, "linked": False, "scientificRuntime": "NOT_RUN"}


def no_network():
    """Linux x86_64 host compiler child only, deny sockets and io_uring creation."""
    import ctypes
    import resource
    require(sys.platform.startswith("linux") and os.uname().machine == "x86_64",
            "compile command requires Linux x86_64 host for the bounded child policy")
    for k, value in ((resource.RLIMIT_CPU, 65), (resource.RLIMIT_AS, 2684354560),
                     (resource.RLIMIT_FSIZE, MAX_OBJECT), (resource.RLIMIT_CORE, 0)):
        soft, hard = resource.getrlimit(k)
        finite = [x for x in (soft, hard) if x != resource.RLIM_INFINITY]
        n = min([value] + finite)
        resource.setrlimit(k, (n, n))
    class SockFilter(ctypes.Structure):
        _fields_ = [("code", ctypes.c_ushort), ("jt", ctypes.c_ubyte),
                    ("jf", ctypes.c_ubyte), ("k", ctypes.c_uint32)]
    class SockFprog(ctypes.Structure):
        _fields_ = [("len", ctypes.c_ushort), ("filter", ctypes.POINTER(SockFilter))]
    checks = [41,42,43,44,45,46,47,48,49,50,51,52,53,54,55,288,299,307,425]
    p = [SockFilter(0x20,0,0,4), SockFilter(0x15,1,0,0xc000003e),
         SockFilter(0x06,0,0,0x80000000), SockFilter(0x20,0,0,0),
         SockFilter(0x35,0,1,0x40000000), SockFilter(0x06,0,0,0x00050001)]
    for nr in checks:
        p.extend([SockFilter(0x15,0,1,nr), SockFilter(0x06,0,0,0x00050001)])
    p.append(SockFilter(0x06,0,0,0x7fff0000))
    array = (SockFilter * len(p))(*p)
    prog = SockFprog(len(array), array)
    libc = ctypes.CDLL(None, use_errno=True)
    require(libc.prctl(38,1,0,0,0) == 0 and libc.prctl(22,2,ctypes.byref(prog),0,0) == 0,
            "failed to install child-only no-network policy")


def finish_owned(child):
    if child is None or child.returncode is not None:
        return
    require(os.getpgid(child.pid) == child.pid and os.getsid(child.pid) == child.pid,
            "owned compiler group identity")
    try:
        os.killpg(child.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    child.wait()


def run_compiler(argv, cwd, seconds, stdout, stderr):
    """Never use a shell; keep leader unreaped until owned group cleanup."""
    child = None
    blocked = {signal.SIGINT, signal.SIGTERM}
    old_handlers = {sig: signal.getsignal(sig) for sig in blocked}
    first_signal = None
    def on_signal(signum, frame):
        nonlocal first_signal
        if first_signal is None:
            first_signal = signum
            raise InterruptedError("outer signal: " + str(signum))
    def prepare():
        signal.pthread_sigmask(signal.SIG_SETMASK, set())
        no_network()
    def cleanup():
        m = signal.pthread_sigmask(signal.SIG_BLOCK, blocked)
        try:
            finish_owned(child)
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, m)
    for sig in blocked:
        signal.signal(sig, on_signal)
    try:
        with stdout.open("xb") as so, stderr.open("xb") as se:
            m = signal.pthread_sigmask(signal.SIG_BLOCK, blocked)
            restored = False
            try:
                child = subprocess.Popen(argv, cwd=cwd, stdin=subprocess.DEVNULL,
                    stdout=so, stderr=se, close_fds=True, start_new_session=True,
                    env={"PATH": "/usr/bin:/bin", "HOME": str(cwd), "TMPDIR": str(cwd),
                         "LC_ALL": "C", "TZ": "UTC"}, preexec_fn=prepare)
                restored = True
                signal.pthread_sigmask(signal.SIG_SETMASK, m)
                deadline = time.monotonic() + seconds
                observed = False
                while time.monotonic() < deadline:
                    v = os.waitid(os.P_PID, child.pid, os.WEXITED | os.WNOHANG | os.WNOWAIT)
                    if v is not None and v.si_pid == child.pid:
                        observed = True
                        break
                    time.sleep(0.025)
                cleanup()
                require(observed and child.returncode == 0 and first_signal is None,
                        "genuine bounded compiler child failed")
            finally:
                try:
                    cleanup()
                finally:
                    if not restored:
                        signal.pthread_sigmask(signal.SIG_SETMASK, m)
    finally:
        for sig, handler in old_handlers.items():
            signal.signal(sig, handler)


def verify_stage(root, rows):
    for row in rows:
        name = staged_name(row)
        check_pin(regular_bytes(root, name, row["bytes"]), row, name)


def verify_sdk(sdk, profile):
    sdk = Path(sdk).absolute()
    require(sdk.is_dir() and sdk.resolve() == sdk, "explicit canonical SDK root required")
    for row in profile["files"]:
        check_pin(regular_bytes(sdk, row["path"], row["bytes"]), row, row["path"])
    compiler = sdk / "bin" / "clang"
    require(compiler.is_file() and compiler.resolve().name == profile["compiler"] and
            compiler.resolve().is_relative_to(sdk), "explicit compiler identity")
    return sdk


def expand_argv(argv, mapping):
    def expand(arg):
        def substitute(m):
            key = m.group(1)
            require(key in mapping, "unknown command placeholder")
            return str(mapping[key])
        out = PLACEHOLDER.sub(substitute, arg)
        require("${" not in out and "\0" not in out, "unresolved command placeholder")
        return out
    return [expand(a) for a in argv]


def verify_dep(path, job, expected_source, stage_root, cp_root, sdk_root, source_pins, cp_pins, obj):
    raw = path.read_text(encoding="utf-8")
    left, right = raw.replace("\\\n", " ").split(":", 1)
    require(shlex.split(left) == [str(obj)], "actual dependency output target")
    names = shlex.split(right)
    require(len(names) == len(set(names)) == job["depCount"] and
            str(expected_source) in names, "dependency count/source: " + job["id"])
    for name in names:
        p = Path(name)
        require(p.is_absolute() and p.is_file(), "missing actual dependency: " + job["id"])
        resolved = p.resolve()
        if resolved.is_relative_to(stage_root):
            require(resolved in source_pins, "dependency outside exact selected source roster: " + job["id"])
        elif resolved.is_relative_to(cp_root):
            require(resolved in cp_pins, "dependency outside exact CP header roster: " + job["id"])
        else:
            # Full SDK header identities are not bound in this recipe. The tool
            # identity and two target archive pins are checked independently.
            require(resolved.is_relative_to(sdk_root), "dependency outside selected roots: " + job["id"])


def compile_profile(args, loaded):
    r, native, _, abi, headers = loaded
    require(sys.platform.startswith("linux") and hasattr(os, "waitid") and hasattr(os, "WNOWAIT"),
            "this bounded compiler executor requires Linux host")
    stage_root = Path(args.stage).absolute()
    verify_stage(stage_root, native["materials"])
    cp = Path(args.cp_headers).absolute()
    for row in headers:
        check_pin(regular_bytes(cp, row["path"], row["bytes"]), row, row["path"])
    sdk = verify_sdk(args.sdk, r["profiles"]["sdk"])
    out = Path(args.output).absolute()
    require(out.parent.is_dir() and out.parent.resolve() == out.parent and not os.path.lexists(out),
            "fresh canonical compiler output required")
    out.mkdir(mode=0o700)
    for name in ("cint", "pyscf", "registry"):
        (out / name / "native").mkdir(mode=0o700, parents=True)
        (out / name / "logs").mkdir(mode=0o700)
    # Actual selected tool reports its version in the same constrained child policy.
    run_compiler([str(sdk/"bin"/"clang"), "--version"], out, 15, out/"sdk-version.txt", out/"sdk-version.stderr")
    version = (out/"sdk-version.txt").read_text(encoding="utf-8")
    require(all(v in version for v in r["profiles"]["sdk"]["reportedVersionContains"]),
            "explicit SDK reported compiler version differs")
    mapping = {"SDK": sdk, "CP_HEADERS": cp, "PYSCF": stage_root/"pyscf", "CINT": stage_root/"libcint",
               "REGISTRY_SOURCE": stage_root/"registry"/"stock-entry.c",
               "OUT_CINT": out/"cint", "OUT_PYSCF": out/"pyscf", "OUT_REGISTRY": out/"registry"}
    source_pins = {stage_root/staged_name(row) for row in native["materials"]}
    cp_pins = {cp/row["path"] for row in headers}
    summary = []
    for job in native["jobs"]:
        argv = expand_argv(job["argv"], mapping)
        require(argv[0] == str(sdk/"bin"/"clang") and "-c" in argv and
                "-DWITH_F12" not in argv and "-DLAPACK_FOUND" not in argv and "-o" in argv,
                "not the authorized ordinary compile-only argv")
        source = Path(expand_argv([job["source"]], mapping)[0])
        obj = out/job["object"]
        dep = out/job["dep"]
        group, role = job["group"], job["role"]
        run_compiler(argv, out/group, job["seconds"], out/group/"logs"/(role+".stdout"),
                     out/group/"logs"/(role+".stderr"))
        verify_dep(dep, job, source, stage_root, cp, sdk, source_pins, cp_pins, obj)
        summary.append(verify_role(regular_bytes(out, job["object"], MAX_OBJECT), job["id"], abi[job["id"]]))
    verify_stage(stage_root, native["materials"])
    result = {"status": "COMPILE_ONLY_ABI_GO", "objects": len(summary), "roles": summary,
              "sdkFullSourceIdentity": "NOT_BOUND", "sdkFullTargetHeaderIdentity": "NOT_BOUND",
              "linked": False, "scientificRuntime": "NOT_RUN"}
    (out/"receipt.json").write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")
    return result


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)
    sub.add_parser("plan", help="verify manifests and list portable exact compile-only commands")
    s = sub.add_parser("stage", help="verify local public archives and exact private inputs; stage selected regular files")
    s.add_argument("--pyscf-archive", required=True)
    s.add_argument("--libcint-archive", required=True)
    s.add_argument("--private-inputs", required=True)
    s.add_argument("--output", required=True)
    s.add_argument("--stage-data", action="store_true")
    s.add_argument("--ase-wheel")
    c = sub.add_parser("compile", help="compile all 32 genuine candidate roles, never link or execute")
    c.add_argument("--stage", required=True)
    c.add_argument("--sdk", required=True)
    c.add_argument("--cp-headers", required=True)
    c.add_argument("--output", required=True)
    v = sub.add_parser("verify-native", help="check actual relocatable Wasm ABI only; source provenance separate")
    v.add_argument("--input", required=True)
    d = sub.add_parser("verify-data", help="read and verify only the 72 runtime data files and four selected notices")
    d.add_argument("--input", required=True)
    d.add_argument("--layout", choices=("stage", "overlay", "overlay-zip"), required=True)
    args = p.parse_args(argv)
    try:
        r, n, d, a, h = loaded = load_recipe()
        if args.action == "plan":
            result = {"status": "PLAN_ONLY", "recipe": r["id"], "jobs": n["jobs"],
                      "sourceMaterials": len(n["materials"]), "dataRoles": len(d["materials"]),
                      "privatePrerequisites": r["privatePrerequisites"], "linked": False,
                      "scientificRuntime": "NOT_RUN"}
        elif args.action == "stage":
            result = stage(args, loaded)
        elif args.action == "compile":
            result = compile_profile(args, loaded)
        elif args.action == "verify-data":
            result = verify_data(Path(args.input), d, args.layout)
        else:
            result = verify_native(Path(args.input), n, a)
        print(json.dumps(result, indent=2))
        return 0
    except (Hold, OSError, ValueError, KeyError, IndexError, UnicodeError,
            subprocess.SubprocessError, tarfile.TarError, zipfile.BadZipFile) as e:
        print(json.dumps({"status": "HOLD", "reason": str(e), "linked": False,
                          "scientificRuntime": "NOT_RUN"}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
