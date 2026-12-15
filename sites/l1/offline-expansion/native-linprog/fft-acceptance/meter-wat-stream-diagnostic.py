"""Diagnostic flat-WABT LF streaming copy of LX's stage fuel transform."""
import re
from pathlib import Path
import sys

def meter(source, target):
    header = re.compile(rb"^  \(func [^\n]+$")
    local = re.compile(rb"^    \(local [^\n]*\)$")
    loop = re.compile(rb"^([ ]+)loop(?:[ \t]+.*)?$")
    trailer = b"""  (global $l1_fuel (mut i32) (i32.const 5000000))
  (export "__l1_remaining" (global $l1_fuel))
  (func $l1_spend
    global.get $l1_fuel
    i32.eqz
    if
      unreachable
    end
    global.get $l1_fuel
    i32.const 1
    i32.sub
    global.set $l1_fuel)
)
"""
    functions = loops = 0
    entry = False
    with source.open("rb",buffering=2**20) as f, target.open("xb",buffering=2**20) as g:
        def emit(line):
            nonlocal functions, loops, entry
            if b"$l1_fuel" in line or b"$l1_spend" in line or b"\r" in line:
                raise ValueError("unexpected reserved symbol or non-LF WABT")
            if entry:
                if local.fullmatch(line):
                    g.write(line+b"\n")
                    return
                if not line.startswith(b"    ") or line.startswith(b"    ("):
                    raise ValueError("unexpected flat-WAT function entry")
                g.write(b"    call $l1_spend\n")
                functions += 1
                entry = False
            if header.fullmatch(line):
                left,right = line.count(b"("),line.count(b")")
                if left == right:
                    g.write(line[:-1]+b"\n    call $l1_spend)\n")
                    functions += 1
                    return
                if left != right+1:
                    raise ValueError("unexpected folded function")
                entry = True
            g.write(line+b"\n")
            match = loop.fullmatch(line)
            if match:
                g.write(match.group(1)+b"  call $l1_spend\n")
                loops += 1
        last = f.readline()
        if not last.startswith((b"(module ",b"(module\n")):
            raise ValueError("expected a flat WABT module")
        for row in f:
            emit(last.removesuffix(b"\n"))
            last=row
        last=last.rstrip()
        if not last.endswith(b")"):
            raise ValueError("missing final module closer")
        if last[:-1]:
            emit(last[:-1])
        if functions<=500 or loops<=500 or entry:
            raise ValueError("unexpected hook counts")
        g.write(trailer)
    print({"functions":functions,"loop_headers":loops})

if __name__=="__main__":
    meter(Path(sys.argv[1]),Path(sys.argv[2]))
