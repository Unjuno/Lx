#!/usr/bin/env python3
"""Run a separately authorized, pinned input-dependent SCS WASM once."""
from hashlib import sha256
from pathlib import Path
import json, os, selectors, shutil, subprocess, sys, time
from data_soc import frame
from verify_recession import verify

WASMTIME = "64dae1cf5080f3435ed4a06af7a371f9501f4bb459c6af081b28f3a627bf0bf7"
WASM = "00d32e616984b4396dbe940d3a8b4244be8981674259c616e09f51e9e4bea446"
OPTIONS = ["-C","cache=n,parallel-compilation=n","-W","fuel=650000000,timeout=20s,max-memory-size=100663296,threads=n,memory64=n,multi-memory=n,shared-memory=n","-S","inherit-network=n,allow-ip-name-lookup=n,tcp=n,udp=n,threads=n,inherit-env=n,inherit-stdin=y,preview0=n,max-io-size=2000"]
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
def capture(argv, cwd=None, wall=20, cap=2000, stdin=subprocess.DEVNULL):
    """Drain at most cap+1 bytes per stream; always stop/reap child before return."""
    deadline=time.monotonic()+wall
    data,reason=[bytearray(),bytearray()],None
    with subprocess.Popen(argv,stdin=stdin,stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE,cwd=cwd,env={}) as p:
        try:
            with selectors.DefaultSelector() as sel:
                sel.register(p.stdout,selectors.EVENT_READ,0)
                sel.register(p.stderr,selectors.EVENT_READ,1)
                while sel.get_map() and reason is None:
                    remaining=deadline-time.monotonic()
                    if remaining<=0:
                        reason="timeout"
                        break
                    for key,_ in sel.select(remaining):
                        buf=data[key.data]
                        chunk=os.read(key.fd,cap+1-len(buf))
                        if not chunk:
                            sel.unregister(key.fileobj)
                        else:
                            buf.extend(chunk)
                            if len(buf)>cap:
                                del buf[cap:]
                                reason=("stdout" if key.data==0 else "stderr")+"_overflow"
                                break
            if reason is None:
                try:
                    p.wait(timeout=max(0,deadline-time.monotonic()))
                except subprocess.TimeoutExpired:
                    reason="timeout"
        finally:
            if p.poll() is None:
                p.kill()
            p.wait()
        return p.returncode,bytes(data[0]),bytes(data[1]),reason
def capture_frame(argv, frame, **kw):
    if type(frame) is not bytes or not 84<=len(frame)<=448:
        raise ValueError("invalid pipe input length")
    r,w=os.pipe()
    try:
        try:
            if os.write(w,frame)!=len(frame):
                raise OSError("short input transfer")
        finally:
            os.close(w)
        return capture(argv,stdin=r,**kw)
    finally:
        os.close(r)
JSON_SHA="258d046cce0ffab0f7d84b51e87cc01b4f66628e5dcb25e6266b6047b872a27a"
FRAME_SHA="7d168286b7c747fef8d26c0f95042192263bd9c3b4656d6254e216616e363faf"
def authenticate(model):
    with Path(model).open("rb") as stream:
        raw=stream.read(4097)
    if sha256(raw).hexdigest()!=JSON_SHA:
        raise ValueError("model JSON identity changed")
    canonical=frame(raw)
    if len(canonical)!=124 or sha256(canonical).hexdigest()!=FRAME_SHA:
        raise ValueError("canonical frame identity changed")
    return raw,canonical
def main(engine, wasm, model, journal, approval):
    # The argument references an externally persisted START receipt; this tool
    # does not grant approval and does not check or mutate repo permissions.
    if len(approval)!=40 or any(c not in "0123456789abcdef" for c in approval):
        raise ValueError("remote START commit required")
    engine, wasm, journal = [Path(x).resolve(strict=True) for x in (engine,wasm,journal)]
    if sha256(engine.read_bytes()).hexdigest()!=WASMTIME or sha256(wasm.read_bytes()).hexdigest()!=WASM:
        raise ValueError("runtime identity changed")
    model_raw,model_frame=authenticate(model)
    mem=int(next(x.split()[1] for x in Path("/proc/meminfo").read_text().splitlines() if x.startswith("MemAvailable:")))
    if mem<4*1024**2 or shutil.disk_usage(journal).free<512*1024**2:
        raise RuntimeError("host resource floor")
    for filename in ("START.json","TERMINAL.json","stdout","stderr"):
        if (journal/filename).exists():
            raise ValueError("existing run record; no replay")
    record(journal/"START.json",{"remote_start":approval,"artifact":WASM,"engine":WASMTIME,"options":OPTIONS,"wall_s":20,"output_cap_each":2000,"mem_available_kib":mem,"json_input":JSON_SHA,"wire_input":FRAME_SHA,"wire_bytes":len(model_frame)})
    t=time.monotonic()
    record_out={"guest_instantiation":"unobserved"}
    try:
        exit_code,raw,stderr,reason=capture_frame([str(engine),"run",*OPTIONS,str(wasm)],model_frame,cwd=journal)
        record_out.update(engine_process_launched=True,exit=exit_code,capture_stop_reason=reason)
        write(journal/"stdout",raw)
        write(journal/"stderr",stderr)
        record_out.update(stdout_bytes=len(raw),stdout_sha256=sha256(raw).hexdigest(),
                          stderr_bytes=len(stderr),stderr_sha256=sha256(stderr).hexdigest())
        if reason is not None or record_out["exit"]!=0 or stderr:
            raise ValueError("guest did not produce a clean, bounded result")
        record_out["certificate"]=verify(model_raw,raw,[5,3,4],[0,0,5,3,4])
        if record_out["certificate"]["result"]!="primal_unbounded":
            raise ValueError("fixture did not produce an independent recession certificate")
        record_out["status"]="verified"
    except Exception as exc:
        record_out.update(status="failed",error=type(exc).__name__+": "+str(exc))
    finally:
        record_out["wall_ms"]=round((time.monotonic()-t)*1000,3)
        record(journal/"TERMINAL.json",record_out)
    print(json.dumps(record_out,sort_keys=True))
    return 0 if record_out["status"]=="verified" else 1
if __name__=="__main__":
    if len(sys.argv)!=6:
        raise SystemExit("usage: run_once.py WASMTIME MODULE MODEL_JSON EMPTY_JOURNAL REMOTE_START_COMMIT")
    raise SystemExit(main(*sys.argv[1:]))
