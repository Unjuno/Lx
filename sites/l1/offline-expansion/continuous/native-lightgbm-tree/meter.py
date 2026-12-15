"""Canonical WABT flat WAT instrumentation: spend at every function entry and loop entry."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HEADER = re.compile(r"^  \(func [^\n]+$")
LOCAL = re.compile(r"^    \(local [^\n]*\)$")
LOOP = re.compile(r"^([ ]+)loop(?:[ \t]+.*)?$")
FUEL = "  (global $l1_fuel (mut i32) (i32.const 0))"
EXPORT = '  (export "__l1_remaining" (global $l1_fuel))'
SPEND = [
    "  (func $l1_spend",
    "    global.get $l1_fuel",
    "    i32.eqz",
    "    if",
    "      unreachable",
    "    end",
    "    global.get $l1_fuel",
    "    i32.const 1",
    "    i32.sub",
    "    global.set $l1_fuel)",
]
CALL = "call $l1_spend"


def u32(blob, off):
    value = 0
    for i in range(5):
        x = blob[off]
        off += 1
        value |= (x & 127) << (i * 7)
        if x < 128 and value < 2**32:
            return value, off
    raise ValueError("bad u32")


def code_count(wasm):
    assert wasm[:8] == b"\0asm\1\0\0\0"
    sections = {}
    o = 8
    while o < len(wasm):
        sid = wasm[o]
        size, pos = u32(wasm, o + 1)
        o = pos + size
        assert o <= len(wasm)
        if sid:
            assert sid not in sections
            sections[sid] = wasm[pos:o]
    assert 8 not in sections, "module start section would run ahead of fuel assignment"
    assert u32(sections[3], 0)[0] == u32(sections[10], 0)[0]
    return u32(sections[3], 0)[0]


def change(src, n_funcs):
    assert 1 <= n_funcs < 5000 and len(src) <= 4*1024*1024
    assert src.startswith("(module\n") and src.rstrip().endswith(")")
    assert all(token not in src for token in ("$l1_fuel", "$l1_spend", '"__l1_remaining"'))
    out, reconstruct = [], []
    funcs = loops = 0
    entry = False
    for line in src.rstrip()[:-1].splitlines():
        reconstruct.append(line)
        if entry:
            if LOCAL.fullmatch(line):
                out.append(line)
                continue
            if not line.startswith("    ") or line.startswith("    ("):
                raise ValueError("expected flat WABT function body")
            out.append("    " + CALL)
            funcs += 1
            entry = False
        if HEADER.fullmatch(line):
            delta = line.count("(") - line.count(")")
            if delta == 0:
                out.extend([line[:-1], "    " + CALL + ")"])
                funcs += 1
                continue
            if delta != 1:
                raise ValueError("unexpected WAT function structure")
            entry = True
        out.append(line)
        if m := LOOP.fullmatch(line):
            out.append(m.group(1) + "  " + CALL)
            loops += 1
    assert not entry and funcs == n_funcs and 1 <= loops < 8000
    assert sum(line.strip().rstrip(")") == CALL for line in out) == funcs + loops
    assert "\n".join(reconstruct) + ")" == src.rstrip()
    return "\n".join(out + [FUEL, EXPORT] + SPEND + [")"]) + "\n", {"functions": funcs, "loop_headers": loops, "inserted_calls": funcs + loops}


def main():
    raw, wat, out = map(Path, sys.argv[1:])
    wasm = raw.read_bytes()
    code = wat.read_text()
    result, counts = change(code, code_count(wasm))
    with out.open("x", encoding="utf-8") as f:
        f.write(result)
    print(json.dumps({"raw_module_sha256": sha256(wasm).hexdigest(), "raw_wat_sha256": sha256(code.encode()).hexdigest(),
        "metered_wat_sha256": sha256(result.encode()).hexdigest(), **counts}, sort_keys=True))


if __name__ == "__main__":
    main()
