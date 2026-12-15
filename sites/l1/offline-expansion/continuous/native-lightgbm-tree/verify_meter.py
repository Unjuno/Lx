"""Verify the WABT codec did not alter any original function body beyond fuel charges."""
import json
from pathlib import Path
import re
import sys

HEAD = re.compile(r"^  \(func \(;([0-9]+);\) [^\n]+$")
LOC = re.compile(r"^    \(local [^\n]*\)$")
LOOP = re.compile(r"^([ ]+)loop(?:[ \t]+.*)?$")
EXPORT = re.compile(r'^  \(export "__l1_remaining" \(global ([0-9]+)\)\)\)?$')


def functions(wat):
    chunks, current = [], None
    for line in wat.rstrip()[:-1].splitlines():
        if line.startswith("  ("):
            current = [line] if HEAD.fullmatch(line) else None
            if current is not None:
                chunks.append(current)
        elif current is not None:
            current.append(line)
    return chunks


def audit(source, readback, counts):
    pre, post = functions(source), functions(readback)
    assert len(pre) == counts["functions"] and len(post) == len(pre) + 1
    meter_index = HEAD.fullmatch(post[-1][0]).group(1)
    call = "call " + meter_index
    loops = 0
    for original, actual in zip(pre, post[:-1], strict=True):
        h, *tail = original
        if h.count("(") == h.count(")"):
            assert not tail
            expected = [h[:-1], "    " + call + ")"]
        else:
            expected = [h]
            entry = False
            for ln in tail:
                if not entry and not LOC.fullmatch(ln):
                    expected.append("    " + call)
                    entry = True
                expected.append(ln)
                if m := LOOP.fullmatch(ln):
                    expected.append(m.group(1) + "  " + call)
                    loops += 1
            assert entry
        assert actual == expected, "body differs beyond entry/loop fuel sites: " + h
    assert loops == counts["loop_headers"]
    assert counts["inserted_calls"] == len(pre) + loops
    counter = [x.group(1) for line in readback.splitlines() if (x := EXPORT.fullmatch(line))]
    assert len(counter) == 1
    g = counter[0]
    assert f"  (global (;{g};) (mut i32) (i32.const 0))" in readback.splitlines()
    expected_spend = [f"global.get {g}", "i32.eqz", "if  ;; label = @1", "unreachable", "end",
                      f"global.get {g}", "i32.const 1", "i32.sub", f"global.set {g})"]
    spend = [line.strip() for line in post[-1][1:]]
    assert spend == expected_spend, spend
    return {"original_functions":len(pre),"verified_loop_sites":loops,"verified_call_sites":len(pre)+loops,
            "meter_function_index":int(meter_index),"meter_global_index":int(g),"body_unchanged_except_verified_charges":True}


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    r = audit((folder/"original.wat").read_text(), (folder/"readback.wat").read_text(), json.loads((folder/"meter.json").read_text()))
    print(json.dumps(r, indent=2))
