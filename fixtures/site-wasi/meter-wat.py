"""Meter a pinned CPython core Wasm emitted as flat WAT by WABT.
Every function entry and every loop iteration spends one unit, not one CPU instruction.
Public entry requires host-side recognition of a fuel trap, not a JS timer.
"""
import re, sys
from pathlib import Path
src = Path(sys.argv[1]).read_text()
assert src.startswith(("(module ", "(module\n")) and src.rstrip().endswith(")")
assert "$l1_fuel" not in src and "$l1_spend" not in src
header=re.compile(r"^  \(func [^\n]+$")
locals_=re.compile(r"^    \(local [^\n]*\)$")
loop=re.compile(r"^([ ]+)loop(?:[ \t]+.*)?$")
out=[]; functions=loops=0; entry=False
for line in src.rstrip()[:-1].splitlines():
    if entry:
        if locals_.fullmatch(line):
            out.append(line); continue
        if not line.startswith("    ") or line.startswith("    ("):
            raise ValueError("unexpected function entry structure: "+line[:120])
        out.append("    call $l1_spend")
        functions+=1;entry=False
    if header.fullmatch(line):
        if line.count("(")==line.count(")"):
            out.extend([line[:-1], "    call $l1_spend)"])
            functions+=1
            continue
        if line.count("(")!=line.count(")")+1:
            raise ValueError("unexpected folded function")
        entry=True
    out.append(line)
    if m:=loop.fullmatch(line):
        out.append(m.group(1)+"  call $l1_spend")
        loops+=1
assert functions>500 and loops>500 and not entry
out.extend([
"  (global $l1_fuel (mut i32) (i32.const 5000000))",
'  (export "__l1_remaining" (global $l1_fuel))',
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
")"])
Path(sys.argv[2]).write_text("\n".join(out)+"\n")
print({"functions":functions,"loop_headers":loops})
