"""Relink pinned OSQP bridge with compact relocations, optionally meter for the local LX shim.

python meter_python.py LX_BUILD SOLVER_BUILD BINDING_BUILD WABT_BIN NEW_DIR [--build]
Build steps are serial, never instantiate a module. Inputs are the already pinned object files.
"""
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
from threading import Timer

from link_python import resolve_recipe, verify_tools, SDK, CROSS, LINKER, OSQP, sha
from run_python import inspect

WABT = {
    "wasm2wat":"0665f017ce4c164b2115a487d5b3bf2bf4a466aebc1023db037099e7b6fca2f5",
    "wat2wasm":"d391e7573bc1268dfc54b23312f5fa7950cffa956b16d4cfedb0ae19a09c36b1",
    "wasm-validate":"7b00c92f24233ac8b4a9b5b6415124c2f5464830ee458788c89571dc07f4828c",
}
BINDING = {
    "binding.o":"347604263dbd7364a8565d36e75e8a2de61385e0756e086a95b8b17f3312aa78",
    "register.o":"9f9114e4977e68ea21a406feacab8c7474145d517cf014db56c795f5311c0383",
    "python-osqp.wasm":"3b67bed2dbfa25047698a8caaaf8e72cf67a3375c5f0c0b271e3d75a852d47ec",
}
MAX = 32 * 1024**2

# Same transformation as meter-wat.py, SHA-256 de214b5d87e5417ac125d0aec8a3e9cc00e3c0970fea64447596d29bb1fd4503.
# Hold one line of WABT's flat WAT rather than a full in-memory list.
FOOTER = b"""  (global $l1_fuel (mut i32) (i32.const 5000000))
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


def meter(source, dest):
    header = re.compile(rb"^  \(func [^\n]+$")
    locals_ = re.compile(rb"^    \(local [^\n]*\)$")
    loop = re.compile(rb"^([ ]+)loop(?:[ \t]+.*)?$")
    functions = loops = 0
    entry = False
    line = source.readline()
    if not line.startswith((b"(module ",b"(module\n")):
        raise ValueError("expected flat module")
    while line:
        current, line = line.rstrip(b"\n"), source.readline()
        if not line:
            current = current.rstrip()
            if not current.endswith(b")"):
                raise ValueError("truncated WAT")
            current = current[:-1]
            if not current:
                break
        if b"$l1_fuel" in current or b"$l1_spend" in current:
            raise ValueError("already metered")
        if entry:
            if locals_.fullmatch(current):
                dest.write(current+b"\n")
                continue
            if not current.startswith(b"    ") or current.startswith(b"    ("):
                raise ValueError("unexpected function entry")
            dest.write(b"    call $l1_spend\n")
            functions += 1
            entry = False
        if header.fullmatch(current):
            balance = current.count(b"(")-current.count(b")")
            if balance == 0:
                dest.write(current[:-1]+b"\n    call $l1_spend)\n")
                functions += 1
                continue
            if balance != 1:
                raise ValueError("unexpected folded function")
            entry = True
        dest.write(current+b"\n")
        if b"loop" in current and (m:=loop.fullmatch(current)):
            dest.write(m[1]+b"  call $l1_spend\n")
            loops += 1
    if functions<=500 or loops<=500 or entry:
        raise ValueError("incomplete instrumentation")
    dest.write(FOOTER)
    return functions,loops


def build(root,solver,binding,wabt,out,execute):
    verify_tools(root)
    for base,files in [(wabt,WABT),(binding,BINDING),(root/SDK,{"wasm-ld":LINKER}),
                       (solver,{"libosqp-qdldl.a":OSQP})]:
        for name,pin in files.items():
            if sha((base/name).read_bytes()) != pin:
                raise ValueError(name)
    baseline = inspect((binding/"python-osqp.wasm").read_bytes())
    argv = resolve_recipe(root)
    compact, metered = out/"compact.wasm", out/"metered.wasm"
    argv[argv.index("python.wasm")] = str(compact)
    idx = argv.index("Modules/inittab.o")
    argv[idx:idx+1] = [str(binding/"register.o"), str(binding/"binding.o"), str(solver/"libosqp-qdldl.a")]
    argv += ["-Wl,--strip-all","-Wl,--threads=1","-Wl,--compress-relocations"]
    receipt = dict(source_module=BINDING["python-osqp.wasm"], wasm_limit=MAX, cap_pages=[640,1536])
    if not execute:
        print(json.dumps(receipt))
        return
    if shutil.disk_usage(out.parent).free < 1200*1024**2:
        raise RuntimeError("scratch space")
    out.mkdir(mode=0o700,exist_ok=False)
    start=time.monotonic()

    def record(file, key):
        data=file.read_bytes()
        receipt[key] = dict(sha256=sha(data), bytes=len(data))
        if len(data) >= MAX:
            raise ValueError("32 MiB gate")
        abi=inspect(data)
        if abi["memory"] != [640,1536] or abi["imports"] != baseline["imports"]:
            raise ValueError("unexpected ABI")
        if key=="metered" and [(n,t) for n,t,_ in abi["exports"]] != [
                ("memory",2),("_start",0),("__l1_remaining",3)]:
            raise ValueError("unexpected metered exports")
    try:
        subprocess.run(argv,cwd=root/CROSS,check=True,timeout=60)
        record(compact,"compact")
        with tempfile.TemporaryDirectory(dir=out) as td:
            wat=Path(td)/"metered.wat"
            with wat.open("xb") as dst, subprocess.Popen(
                    [wabt/"wasm2wat","--enable-all",compact],
                    stdout=subprocess.PIPE) as p:
                watchdog=Timer(120,p.kill)
                watchdog.start()
                try:
                    receipt["functions"],receipt["loop_headers"] = meter(p.stdout,dst)
                    if p.wait(timeout=30):
                        raise ValueError("wasm2wat failed")
                finally:
                    watchdog.cancel()
                    if p.poll() is None:
                        p.kill()
            subprocess.run([wabt/"wat2wasm","--enable-all",wat,"-o",metered],
                           check=True,timeout=150)
        record(metered,"metered")
        subprocess.run([wabt/"wasm-validate","--enable-all",metered],check=True,timeout=60)
        receipt["status"]="PASS"
    except Exception as exc:
        receipt.update(status="FAIL",reason=type(exc).__name__ if isinstance(exc,subprocess.SubprocessError) else str(exc))
        raise
    finally:
        receipt["elapsed_s"]=time.monotonic()-start
        body=json.dumps(receipt,indent=2)+"\n"
        (out/"meter-result.json").write_text(body)
        print(body)


if __name__ == "__main__":
    if len(sys.argv) not in (6,7) or (len(sys.argv)==7 and sys.argv[6]!="--build"):
        sys.exit(__doc__)
    build(*(Path(p).resolve() for p in sys.argv[1:6]),len(sys.argv)==7)
