#!/usr/bin/env python3
"""Run a separately authorized, pinned standalone OSQP WASM once."""
from hashlib import sha256
from pathlib import Path
import json, os, resource, shutil, subprocess, sys, time
from verify_sparse_qp import certify

WASMTIME = "64dae1cf5080f3435ed4a06af7a371f9501f4bb459c6af081b28f3a627bf0bf7"
WASM = "c4735aaa042db6bc27e6451782725e2a4c47bff6d7c38ab3cdb2e001922d4f3e"
OPTIONS = ["-C","cache=n,parallel-compilation=n","-W","fuel=650000000,timeout=20s,max-memory-size=100663296,threads=n,memory64=n,multi-memory=n,shared-memory=n","-S","inherit-network=n,allow-ip-name-lookup=n,tcp=n,udp=n,threads=n,inherit-env=n,inherit-stdin=n,preview0=n,max-io-size=2000"]
def write(path, data):
    with path.open("xb") as f:
        f.write(data); f.flush(); os.fsync(f.fileno())
    with_dir = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(with_dir)
    finally:
        os.close(with_dir)
def record(path, obj):
    write(path,(json.dumps(obj, sort_keys=True,indent=2)+"\n").encode())
def caps():
    resource.setrlimit(resource.RLIMIT_FSIZE,(2000,2000))
def main(engine, wasm, journal, approval):
    # The argument references an externally persisted START receipt; this tool
    # does not grant approval and does not check or mutate repo permissions.
    if len(approval)!=40 or any(c not in "0123456789abcdef" for c in approval):
        raise ValueError("remote START commit required")
    engine, wasm, journal = [Path(x).resolve(strict=True) for x in (engine,wasm,journal)]
    if sha256(engine.read_bytes()).hexdigest()!=WASMTIME or sha256(wasm.read_bytes()).hexdigest()!=WASM:
        raise ValueError("runtime identity changed")
    mem=int(next(x.split()[1] for x in Path("/proc/meminfo").read_text().splitlines() if x.startswith("MemAvailable:")))
    if mem<4*1024**2 or shutil.disk_usage(journal).free<512*1024**2:
        raise RuntimeError("host resource floor")
    for filename in ("START.json","TERMINAL.json","stdout","stderr"):
        if (journal/filename).exists():
            raise ValueError("existing run record; no replay")
    record(journal/"START.json",{"remote_start":approval,"artifact":WASM,"engine":WASMTIME,"options":OPTIONS,"wall_s":20,"output_cap_each":2000,"mem_available_kib":mem})
    t=time.monotonic()
    record_out={"guest_instances_started":0}
    try:
        with (journal/"stdout").open("xb") as out,(journal/"stderr").open("xb") as err:
            with subprocess.Popen([str(engine),"run",*OPTIONS,str(wasm)],stdin=subprocess.DEVNULL,
                 stdout=out,stderr=err,cwd=journal,env={},preexec_fn=caps) as p:
                record_out["guest_instances_started"]=1
                try:
                    record_out["exit"]=p.wait(timeout=20)
                except subprocess.TimeoutExpired:
                    p.kill()
                    record_out.update(exit=p.wait(),timed_out=True)
            out.flush();err.flush();os.fsync(out.fileno());os.fsync(err.fileno())
        raw=(journal/"stdout").read_bytes()
        stderr=(journal/"stderr").read_bytes()
        record_out.update(stdout_bytes=len(raw),stdout_sha256=sha256(raw).hexdigest(),
                          stderr_bytes=len(stderr),stderr_sha256=sha256(stderr).hexdigest())
        if record_out["exit"]!=0 or stderr or len(raw)>=2000:
            raise ValueError("guest did not produce a clean, bounded result")
        record_out["certificate"]=certify(raw)
        record_out["status"]="verified"
    except Exception as exc:
        record_out.update(status="failed",error=type(exc).__name__+": "+str(exc))
    finally:
        record_out["wall_ms"]=round((time.monotonic()-t)*1000,3)
        record(journal/"TERMINAL.json",record_out)
    print(json.dumps(record_out,sort_keys=True))
    return 0 if record_out["status"]=="verified" else 1
if __name__=="__main__":
    if len(sys.argv)!=5:
        raise SystemExit("usage: run_once.py WASMTIME MODULE EMPTY_JOURNAL REMOTE_START_COMMIT")
    raise SystemExit(main(*sys.argv[1:]))
