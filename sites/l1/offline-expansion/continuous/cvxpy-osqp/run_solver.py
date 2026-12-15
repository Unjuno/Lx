"""Check the standalone OSQP WASI identity, then optionally run the fixed QP once.

python run_solver.py BUILD_DIR WASMTIME [--run]
"""
import hashlib
import io
import json
import math
from pathlib import Path
import subprocess
import sys
import time

MODULE = "36ab743b1ca0c1a23c3b13dc560d89624adabb3a829e1cb48adb20fba59838f6"
ARCHIVE = "d872c46f12992ff77f15f2eff478647526a217e28b5b0b938b07aef3ac697c3c"
RUNTIME = "64dae1cf5080f3435ed4a06af7a371f9501f4bb459c6af081b28f3a627bf0bf7"
IMPORTS = ["clock_time_get", "fd_close", "fd_fdstat_get", "fd_prestat_get",
           "fd_prestat_dir_name", "fd_seek", "fd_write", "proc_exit"]
FLAGS = ["run", "-W", "fuel=650000000", "-W", "max-memory-size=100663296",
         "-W", "threads=n", "-S", "inherit-network=n", "-S", "allow-ip-name-lookup=n",
         "-S", "tcp=n", "-S", "udp=n"]
INSPECT = """
const fs = require('node:fs'), m = new WebAssembly.Module(fs.readFileSync(0));
console.log(JSON.stringify({imports: WebAssembly.Module.imports(m),
                            exports: WebAssembly.Module.exports(m)}));
"""


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def wasm_memory(raw):
    """Verify the unique, non-shared wasm32 memory declares a bounded maximum."""
    stream = io.BytesIO(raw)
    def leb():
        n = 0
        for shift in range(0, 35, 7):
            b = stream.read(1)[0]
            n |= (b & 127) << shift
            if b < 128:
                return n
        raise ValueError("malformed u32")
    if stream.read(8) != b"\0asm\x01\0\0\0":
        raise ValueError("not a WASM module")
    limits = []
    while tag := stream.read(1):
        size = leb()
        end = stream.tell() + size
        if tag == b"\x05":
            if leb() != 1 or leb() != 1:
                raise ValueError("expected one bounded nonshared wasm32 memory")
            limits.append([leb(), leb()])
            if stream.tell() != end:
                raise ValueError("unexpected memory payload")
        stream.seek(end)
    if len(limits) != 1 or limits[0][1] * 65536 != 100663296:
        raise ValueError("memory cap mismatch")
    return limits[0]


def certify(r):
    """Independent KKT, value, primal and exact solution checks for the fixed QP."""
    if r["osqp"] != "1.0.0" or type(r["status"]) is not int or r["status"] != 1:
        raise ValueError("not OSQP 1.0.0 solved")
    if type(r["iter"]) is not int or not 0 < r["iter"] <= 1000:
        raise ValueError("invalid iteration count")
    x, y = r["x"]
    a, b, c = r["dual"]
    f = r["value"]
    if not all(type(v) in (float, int) and math.isfinite(v) for v in (x,y,a,b,c,f)):
        raise ValueError("malformed solution")
    slack = 8 - 2*x - y
    error = dict(solution=max(abs(x-2), abs(y-4)),
                 dual=max(abs(a), abs(b), abs(c-2)),
                 primal=max(0, -x, -y, -slack),
                 value=max(abs(f-5),abs(f - ((x-4)**2 + (y-5)**2))),
                 stationarity=max(abs(2*(x-4)+a+2*c),abs(2*(y-5)+b+c)),
                 complementarity=max(abs(a*x), abs(b*y), abs(c*slack)))
    if max(error.values()) > 1e-6:
        raise ValueError("certificate mismatch: " + repr(error))
    return error


def main(directory, runtime, execute):
    fixture = directory / "osqp_projection.wasm"
    raw = fixture.read_bytes()
    if digest(raw) != MODULE or digest((directory / "libosqp-qdldl.a").read_bytes()) != ARCHIVE:
        raise ValueError("wrong build")
    if digest(runtime.read_bytes()) != RUNTIME:
        raise ValueError("wrong Wasmtime")
    abi = json.loads(subprocess.run(["node", "-e", INSPECT], input=raw, check=True,
                                    timeout=10, capture_output=True).stdout)
    if abi["imports"] != [dict(module="wasi_snapshot_preview1", name=n, kind="function")
                          for n in IMPORTS] or abi["exports"] != [
                              dict(name="memory", kind="memory"), dict(name="_start", kind="function")]:
        raise ValueError("wrong WASI imports or exports")
    receipt = dict(scope="Standalone OSQP C API; no Python, LX runtime, CVXPY or Site.",
                   module_sha256=MODULE, archive_sha256=ARCHIVE, wasmtime_sha256=RUNTIME,
                   imports=IMPORTS, memory_pages=wasm_memory(raw), flags=FLAGS, timeout_s=20)
    if not execute:
        print(json.dumps(receipt))
        return
    with (directory / "solver.called").open("x") as log:
        log.write(json.dumps(receipt) + "\n")
    start = time.monotonic()
    p = subprocess.run([runtime.resolve(), *FLAGS, fixture.resolve()], env={}, input=b"",
                       capture_output=True, timeout=20)
    receipt.update(exit_code=p.returncode, elapsed_s=time.monotonic()-start,
                   stdout_sha256=digest(p.stdout), stdout_bytes=len(p.stdout),
                   stderr_bytes=len(p.stderr), stderr=p.stderr[:2000].decode(errors="replace"))
    try:
        if p.returncode or p.stderr or len(p.stdout)>4000:
            raise ValueError("runtime failure")
        receipt["stdout"] = p.stdout.decode()
        receipt["errors"] = certify(json.loads(receipt["stdout"]))
        receipt["pass"] = True
    except (ValueError, KeyError, TypeError, OverflowError, ArithmeticError) as error:
        receipt.update({"pass": False, "failure": str(error)})
    payload = json.dumps(receipt, indent=2) + "\n"
    with (directory / "solver-result.json").open("x") as log:
        log.write(payload)
    print(payload)
    if not receipt["pass"]:
        sys.exit(1)


if __name__ == "__main__":
    if len(sys.argv) not in (3,4) or (len(sys.argv) == 4 and sys.argv[3] != "--run"):
        sys.exit(__doc__)
    main(Path(sys.argv[1]), Path(sys.argv[2]), len(sys.argv) == 4)
