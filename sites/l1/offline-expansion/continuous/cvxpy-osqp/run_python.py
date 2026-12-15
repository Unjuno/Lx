"""One isolated OSQP Python API probe. Dry-run is default. Never retries.

python run_python.py WASM WASMTIME STDLIB_ZIP PROJECT_ZIP ATTEMPT_DIR [--run]
WASMTIME fuel counts instructions; it is not equivalent to metered LX ticks.
"""
import io
import json
import hashlib
import math
from pathlib import Path
import subprocess
import sys
import time

from run_solver import wasm_memory

PINS = {
    "wasm":"3b67bed2dbfa25047698a8caaaf8e72cf67a3375c5f0c0b271e3d75a852d47ec",
    "wasmtime":"64dae1cf5080f3435ed4a06af7a371f9501f4bb459c6af081b28f3a627bf0bf7",
    "stdlib":"1f9ebd363d980a52e0fa81c32ba31d5d13b6fc12cfe551f8d31b0024487b3362",
    "project":"20d4e2e3005169b39d7ef1781aff9a6758b0e364e9951b9baf62df53f874549e",
    "code":"ef418552b57b167a35b6d0c678a1ebd60e90f708b303046cf49a10bfe72d2c38"
}
FLAGS = ["run","-O","opt-level=0","-C","cache=n","-W","exceptions=y",
         "-W","max-memory-size=100663296","-W","fuel=650000000","-W","threads=n",
         "-S","inherit-network=n","-S","allow-ip-name-lookup=n","-S","tcp=n","-S","udp=n",
         "--argv0","/usr/local/bin/python","--env","PYTHON_COLORS=0"]


def sha(b):
    return hashlib.sha256(b).hexdigest()


def inspect(raw):
    s=io.BytesIO(raw);s.seek(8)
    def leb():
        n=0
        for shift in range(0,35,7):
            b=s.read(1)[0]
            n|=(b&127)<<shift
            if b<128:return n
        raise ValueError("bad LEB")
    def txt():
        return s.read(leb()).decode()
    imports=[];exports=[]
    while tag:=s.read(1):
        size=leb();end=s.tell()+size
        if tag==b"\x02":
            for _ in range(leb()):
                module,name,kind=txt(),txt(),leb()
                if kind:raise ValueError("nonfunction import "+module+"."+name)
                imports.append([module,name,leb()])
        if tag==b"\x07":
            for _ in range(leb()):
                exports.append([txt(),leb(),leb()])
        s.seek(end)
    return dict(imports=imports,exports=exports,memory=wasm_memory(raw))


def certificate(r):
    if r["osqp"] != "1.0.4" or r["backend"] != "builtin" or not 1 <= r["iterations"] <= 1000:
        raise ValueError("unexpected OSQP evidence")
    x, y, z = r["x"]
    a,b,c,d = r["dual"]
    f = r["value"]
    if not all(type(v) in (float,int) and math.isfinite(v) for v in [x,y,z,a,b,c,d,f,r["max_error"]]):
        raise ValueError("invalid certificate")
    # At equality, f - f* = x² + 2(y-7/5)² + 3(z-13/5)² + 32x/5.
    err = dict(primal=max(abs(x+y+z-4),-x,-y,-z,x-10,y-10,z-10),
               point=max(abs(x),abs(y-7/5),abs(z-13/5)),
               value=max(abs(f-26/5),abs(f-((x+2)**2+2*(y-2)**2+3*(z-3)**2))),
               stationarity=max(abs(2*x+4+a+b),abs(4*y-8+a+c),abs(6*z-18+a+d)),
               dual=max(abs(a-12/5),abs(b+32/5),abs(c),abs(d)),
               complementarity=max(abs(b*x),abs(c*y),abs(d*z)))
    if max(*err.values(),abs(r["max_error"]))>1e-6:
        raise ValueError("certificate mismatch")
    return err


def main(wasm, runtime, stdlib, project, target, execute):
    code = b'import sys\nsys.path.insert(0, "/work/project.zip")\n'
    code += Path(__file__).with_name("osqp_python_qp.py").read_bytes()
    raw = wasm.read_bytes()
    inputs = [raw, runtime.read_bytes(), stdlib.read_bytes(), project.read_bytes(), code]
    if [sha(b) for b in inputs] != list(PINS.values()) or len(inputs[3])>256*1024:
        raise ValueError("wrong input or project too large")
    abi = inspect(raw)
    names = " ".join(sorted(n for m,n,_ in abi["imports"] if m=="wasi_snapshot_preview1"))
    if (len(abi["imports"]) != 42 or sha(names.encode()) != "fc079c149639d7091ea84f471049a33fef6e27acbe407dce793c278ce447def3"
        or [(n,k) for n,k,_ in abi["exports"]] != [("memory",2),("_start",0)]
        or abi["memory"] != [640,1536]):
        raise ValueError("unexpected ABI")
    stamp = dict(pins=PINS, flags=FLAGS, timeout_s=20, memory_pages=abi["memory"],
                 imports=names.split(), project_bytes=len(inputs[3]), scope="Offline Wasmtime, not LX-metered, CVXPY or Sites")
    if not execute:
        print(json.dumps(stamp))
        return
    target.mkdir(mode=0o700,exist_ok=False)
    lib, work = target/"lib", target/"work"
    for folder,name,content in [(lib,"python315.zip",inputs[2]),(work,"project.zip",inputs[3])]:
        folder.mkdir(mode=0o700)
        path = folder / name
        path.write_bytes(content)
        path.chmod(0o444)
        folder.chmod(0o555)
    argv = [runtime, *FLAGS, "--dir",str(lib)+"::/usr/local/lib","--dir",str(work)+"::/work",
            wasm, "-I", "-B", "-c", code.decode()]
    with (target/"python.called").open("x") as journal:
        journal.write(json.dumps(stamp)+"\n")
    started = time.monotonic()
    try:
        result = subprocess.run(argv,cwd=target,timeout=20,env={},input=b"",capture_output=True)
        stamp.update(exit_code=result.returncode, elapsed_s=time.monotonic()-started,
                     stdout_bytes=len(result.stdout),stderr_bytes=len(result.stderr),
                     stdout_sha256=sha(result.stdout),stderr_sha256=sha(result.stderr),
                     stdout=result.stdout[:4000].decode(errors="replace"),
                     stderr=result.stderr[:2000].decode(errors="replace").replace(str(wasm),"python-osqp.wasm").replace(str(target),"<attempt>"))
        if result.returncode or result.stderr or len(result.stdout)>4000:
            raise ValueError("runtime failure")
        stamp["errors"] = certificate(json.loads(stamp["stdout"]))
        stamp["status"] = "PASS"
    except subprocess.TimeoutExpired:
        stamp.update(status="UNCERTAIN", reason="timeout; hold, no retry", elapsed_s=time.monotonic()-started)
    except (KeyError,ValueError,TypeError,ArithmeticError) as exc:
        stamp.update(status="FAIL",reason=str(exc))
    payload=json.dumps(stamp,indent=2)+"\n"
    with (target/"python-result.json").open("x") as f:
        f.write(payload)
    print(payload)
    if stamp["status"]!="PASS":
        sys.exit(1)


if __name__ == "__main__":
    if len(sys.argv) not in (6,7) or (len(sys.argv)==7 and sys.argv[6]!="--run"):
        sys.exit(__doc__)
    main(*(Path(p).resolve() for p in sys.argv[1:6]),len(sys.argv)==7)
