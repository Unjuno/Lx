#!/usr/bin/env python3
"""Shrink the exact offline LX WASM by eliding already-zero active memory."""
from dataclasses import dataclass
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile

RAW = "f24ffd11ca110521150101e81823a6305943456e2765ff49b4d1262e7aa468c7"
PRIOR_RECEIPT = "54058f910a4399abe09b44b9eb79ffe033b30ba9257265dbf2667417e00eeedf"
TOOL = "7b00c92f24233ac8b4a9b5b6415124c2f5464830ee458788c89571dc07f4828c"
ASSEMBLER = "d391e7573bc1268dfc54b23312f5fa7950cffa956b16d4cfedb0ae19a09c36b1"
LIMIT = 33_554_432
HOLE_MIN = 4096
PAGE_BYTES = 65_536

def insist(ok, reason):
    if not ok:
        raise ValueError(reason)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def pin(path, expected):
    b = path.read_bytes()
    insist(sha(b) == expected, f"{path.name}: SHA256 mismatch")
    return b

def tag(data, i, signed=False):
    value = 0
    begin = i
    for shift in range(0, 35, 7):
        insist(i < len(data), "truncated LEB")
        c = data[i]
        i += 1
        value |= (c & 127) << shift
        if not c & 128:
            if signed and c & 64:
                value -= 1 << (shift + 7)
            lo, hi = (-(1<<31), 1<<31) if signed else (0, 1<<32)
            insist(lo <= value < hi and leb(value, signed) == data[begin:i], "noncanonical or invalid LEB")
            return value, i
    raise ValueError("LEB length")

def leb(value, signed=False):
    insist(signed or value >= 0, "negative ULEB")
    b = bytearray()
    while True:
        n = value & 0x7f
        value >>= 7
        done = (value == 0 and (not signed or not (n & 64))) or (signed and value == -1 and bool(n & 64))
        b.append(n if done else n | 128)
        if done:
            return bytes(b)

@dataclass(frozen=True)
class Section:
    id: int
    encoded: bytes
    data: bytes

def sections(blob):
    insist(blob[:8] == b"\0asm\x01\0\0\0", "bad WASM header")
    i = 8
    sections = []
    used = set()
    while i < len(blob):
        kind = blob[i]
        n, at = tag(blob, i+1)
        insist(at+n <= len(blob) and kind not in used, "truncated or duplicate section")
        used.add(kind)
        sections.append(Section(kind, blob[i:at+n], blob[at:at+n]))
        i = at+n
    return sections

def module_layout(pieces):
    byid = {s.id: s for s in pieces}
    insist(8 not in byid and 12 not in byid, "automatic start or DataCount: not equivalent")
    insist(set(byid) == {1,2,3,4,5,6,7,9,10,11,13}, "unexpected core or custom section")
    data = byid[5].data
    n, i = tag(data, 0)
    flags, i = tag(data, i)
    minimum, i = tag(data, i)
    maximum, i = tag(data, i)
    insist(n == 1 and flags == 1 and [minimum, maximum] == [640,1536] and i == len(data),
           "memory must be private bounded wasm32")
    data = byid[2].data
    n, i = tag(data, 0)
    for _ in range(n):
        l, i = tag(data, i)
        name = data[i:i+l]
        i += l
        l, i = tag(data, i)
        i += l
        insist(name == b"wasi_snapshot_preview1" and i < len(data) and data[i] == 0,
               "imported memory or unknown import")
        _, i = tag(data, i+1)
    insist(n == 43 and i == len(data), "unexpected import record")
    return minimum, maximum, byid[11].data

def parse_segments(data, maximum):
    n, i = tag(data, 0)
    insist(n < 1000, "unbounded data count")
    segments = []
    prev_end = 0
    for _ in range(n):
        flags, i = tag(data, i)
        insist(flags == 0 and i < len(data) and data[i] == 0x41, "not direct active i32.const segment")
        offset, i = tag(data, i+1, signed=True)
        insist(i < len(data) and data[i] == 0x0B, "invalid offset expression")
        count, i = tag(data, i+1)
        insist(0 <= prev_end <= offset and offset+count <= maximum
               and count > 0 and i+count <= len(data), "overlap, disorder, bounds or truncated payload")
        segments.append((offset,data[i:i+count]))
        prev_end = offset + count
        i += count
    insist(i == len(data), "extra data section bytes")
    return segments

def encode_segments(segments):
    return leb(len(segments)) + b"".join(
        b"\0\x41" + leb(offset, signed=True) + b"\x0b" + leb(len(payload)) + payload
        for offset,payload in segments
    )

def full_initial_memory(segments, pages):
    mem = bytearray(pages*PAGE_BYTES)
    for at,d in segments:
        mem[at:at+len(d)] = d
    return mem

def shrink(old):
    old_layout = sections(old)
    low, high, data = module_layout(old_layout)
    original = parse_segments(data, low*PAGE_BYTES)
    insist(len(original) == 2, "wrong original data layout")
    new = []
    holes = []
    for offset, body in original:
        prev = 0
        for match in re.finditer(rb"\x00{4096,}", body):
            a,b = match.span()
            if a > prev:
                new.append((offset+prev,body[prev:a]))
            holes.append((offset+a,b-a))
            prev = b
        if prev < len(body):
            new.append((offset+prev,body[prev:]))
    payload = encode_segments(new)
    result = old[:8] + b"".join(s.encoded if s.id!=11 else b"\x0b"+leb(len(payload))+payload for s in old_layout)
    later_layout = sections(result)
    insist([s.encoded for s in old_layout if s.id!=11] == [s.encoded for s in later_layout if s.id!=11]
           and [s.id for s in old_layout] == [s.id for s in later_layout],
           "unexpected non-data/runtime/meterring change")
    new_low,new_high,new_data = module_layout(later_layout)
    insist([new_low,new_high] == [low,high], "memory resource limits changed")
    projected = parse_segments(new_data, new_low*PAGE_BYTES)
    insist(projected == new, "encoded segments changed")
    first=full_initial_memory(original,low)
    second=full_initial_memory(projected,new_low)
    insist(first == second, "initialized memory differs")
    insist(sum(n for _, n in holes) == 234_419 and len(holes)==9, "unexpected zero gap inventory")
    insist(len(result) < LIMIT < len(old), "did not meet strict prior artifact cap")
    unchanged = {str(s.id): {"bytes":len(s.encoded),"sha256":sha(s.encoded)} for s in old_layout if s.id!=11}
    return result, {"before":{"bytes":len(old),"sha256":sha(old)},
                    "after":{"bytes":len(result),"sha256":sha(result)},
                    "saved_bytes":len(old)-len(result),"artifact_limit_bytes":LIMIT,"strictly_below":True,
                    "before_segments": len(original),"after_segments":len(projected),
                    "omitted_zero_runs":len(holes),"omitted_zero_bytes":sum(n for _,n in holes),
                    "readable_initial_memory_bytes":len(first),"initial_memory_sha256":sha(first),
                    "memory_pages":[low,high],"unshared_local_memory":True,
                    "autostart":False,"data_count":False,
                    "all_non_data_sections_exact":True,"unchanged_section_ids":unchanged}

def check_validator(validate, assemble, workspace):
    """Verify binary format rules using synthetic binaries, never running them."""
    rejected = {}
    with tempfile.TemporaryDirectory(prefix="validator-proof-", dir=workspace) as directory:
        d = Path(directory)
        for insn in ("memory.init 0", "data.drop 0"):
            core = "(i32.const 0) (i32.const 0) (i32.const 1) " if insn.startswith("memory") else ""
            wat = f'(module (memory 1) (data "x") (func {core}{insn}))'
            mod = d / "control.wasm"
            source = d / "control.wat"
            source.write_text(wat)
            subprocess.run([str(assemble),"--enable-all",str(source),"-o",str(mod)],
                           check=True, capture_output=True, timeout=10)
            subprocess.run([str(validate),"--enable-all",str(mod)],check=True,capture_output=True,timeout=10)
            blob = mod.read_bytes()
            parts = sections(blob)
            insist(any(s.id==12 for s in parts), "test had no generated DataCount")
            mod.write_bytes(blob[:8]+b"".join(s.encoded for s in parts if s.id!=12))
            r = subprocess.run([str(validate),"--enable-all",str(mod)],capture_output=True,timeout=10)
            insist(r.returncode!=0 and b"data count" in r.stderr.lower(), f"missing DataCount accepted for {insn}")
            rejected[insn.split()[0]] = True
    return rejected

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("metered",type=Path)
    p.add_argument("receipt",type=Path)
    p.add_argument("wabt_bin",type=Path)
    p.add_argument("output",type=Path)
    args=p.parse_args()
    old=pin(args.metered,RAW)
    before_receipt=json.loads(pin(args.receipt,PRIOR_RECEIPT))
    insist(before_receipt["metered_sha256"]==RAW and before_receipt["verified"]
           and before_receipt["guest_calls"]==1 and before_receipt["stop_observed"],
           "previous numerical receipt not established")
    validate=args.wabt_bin.resolve(strict=True)/"wasm-validate"
    assemble=args.wabt_bin.resolve(strict=True)/"wat2wasm"
    pin(validate,TOOL)
    pin(assemble,ASSEMBLER)
    result,evidence=shrink(old)
    base=Path(args.output).resolve()
    base.mkdir()
    file=base/"candidate.compact.wasm"
    with file.open("xb") as out: out.write(result)
    for module in (args.metered,file):
        subprocess.run([str(validate),"--enable-all",str(module.resolve())],
                       check=True,capture_output=True,timeout=60)
    evidence["validator_sha256"]=TOOL
    evidence["validator_blocks_missing_DataCount"]=check_validator(validate,assemble,base)
    evidence["original_numerical_receipt"]={"sha256":PRIOR_RECEIPT,
                                             "wasm_sha256":RAW,
                                             "stdout_sha256":before_receipt["stdout_sha256"],
                                             "fuel_used":before_receipt["fuel_used"],
                                             "reused_semantically_via_size_only_equivalence":True,
                                             "fresh_compact_guest_starts":0}
    evidence["scope"]="offline static equivalence; not production packaging/deployment"
    with (base/"compact-static.json").open("x") as out: json.dump(evidence,out,sort_keys=True,indent=2);out.write("\n")
    print(json.dumps({k:v for k,v in evidence.items() if k!="unchanged_section_ids"},sort_keys=True))

if __name__=="__main__":
    main()

