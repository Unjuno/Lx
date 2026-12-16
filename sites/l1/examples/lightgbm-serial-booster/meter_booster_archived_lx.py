#!/usr/bin/env python3
"""Use the archived meter unchanged and audit every inserted call. No guest."""
from pathlib import Path
import hashlib
import json
import os
import re
import subprocess
import sys

archive=Path(sys.argv[1]).resolve()
raw=Path(sys.argv[2]).resolve()
out=Path(sys.argv[3]).resolve()
pins={"wasm-strip":"007614e8451b339e3908d9de8858894b57013349e463bcd19893ef4c2d9690e2",
      "wasm2wat":"0665f017ce4c164b2115a487d5b3bf2bf4a466aebc1023db037099e7b6fca2f5",
      "wat2wasm":"d391e7573bc1268dfc54b23312f5fa7950cffa956b16d4cfedb0ae19a09c36b1",
      "wasm-validate":"7b00c92f24233ac8b4a9b5b6415124c2f5464830ee458788c89571dc07f4828c"}
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def tool(name):
    p=archive/"wabt-native"/"bin"/name
    assert sha(p)==pins[name]
    return str(p)
def call(argv):
    runs=subprocess.run(argv,check=True,capture_output=True,timeout=60)
    assert not runs.stderr, runs.stderr.decode()
    if runs.stdout:print(runs.stdout.decode().strip(),flush=True)
meter=archive/"meter-wat-anonymous.py"
assert sha(meter)=="de214b5d87e5417ac125d0aec8a3e9cc00e3c0970fea64447596d29bb1fd4503"
assert sha(raw)=="76de59774c50f06e64cf442097cfb555a37f65ce086207e33e04302dda012d1c"
out.mkdir(mode=0o700,exist_ok=False)
with (out/"started.json").open("x") as f:
    json.dump({"input":sha(raw),"guest_allowed":False},f);f.flush();os.fsync(f.fileno())
s=out/"booster.stripped.wasm";w=out/"booster.wat";mw=out/"booster.metered.wat";mod=out/"booster.metered.wasm"
call([tool("wasm-strip"),str(raw),"-o",str(s)])
call([tool("wasm2wat"),"--enable-all",str(s),"-o",str(w)])
call([sys.executable,"-B",str(meter),str(w),str(mw)])
# Independently match source and metered WAT lines, treating execution unchanged
# except for a single charge at every original entry and loop header.
entries=loops=0
pending=False
def unclosed(lines):
    current=next(lines)
    for following in lines:
        yield current.rstrip("\n")
        current=following
    final=current.rstrip()
    assert final.endswith(")")
    if final[:-1]:
        yield final[:-1]
with w.open() as ir, mw.open() as mr:
    for a in unclosed(ir):
        if pending and not re.fullmatch(r"    \(local [^\n]*\)",a):
            assert next(mr).strip()=="call $l1_spend"
            pending=False
            entries+=1
        if a.startswith("  (func "):
            if a.count("(")==a.count(")"):
                assert next(mr).rstrip("\n")==a[:-1]
                assert next(mr).strip()=="call $l1_spend)"
                entries+=1
                continue
            pending=True
        assert next(mr).rstrip("\n")==a, a[:120]
        if re.fullmatch(r" +loop(?:[ \t].*)?",a):
            assert next(mr).strip()=="call $l1_spend"
            loops+=1
    tail=mr.read()
    assert tail=="""  (global $l1_fuel (mut i32) (i32.const 5000000))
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
assert entries==26043 and loops>500 and not pending
call([tool("wat2wasm"),"--enable-all",str(mw),"-o",str(mod)])
call([tool("wasm-validate"),"--enable-all",str(mod)])
assert s.stat().st_size<8*1024*1024 and mod.stat().st_size<8*1024*1024
evidence=dict(raw_sha256=sha(raw),stripped_sha256=sha(s),stripped_bytes=s.stat().st_size,
              metered_sha256=sha(mod),metered_bytes=mod.stat().st_size,entries=entries,loops=loops,
              charges=entries+loops,meter_sha256=sha(meter),guest_started=False,
              stripped_wat_sha256=sha(w),metered_wat_sha256=sha(mw))
with (out/"terminal.json").open("x") as f:
    json.dump(evidence,f,indent=2); f.write("\n");f.flush();os.fsync(f.fileno())
print(json.dumps(evidence,indent=2))
