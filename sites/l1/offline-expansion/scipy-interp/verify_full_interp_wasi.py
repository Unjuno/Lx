"""Pinned, no-host-call local replay of the full saved SciPy WASI reactor."""
import hashlib
import json
import os
from pathlib import Path
import resource
import stat
import subprocess
import sys
import time

BIN="64dae1cf5080f3435ed4a06af7a371f9501f4bb459c6af081b28f3a627bf0bf7"
WASM="47187089c9074e0184b91c79dcd807a79acfa16a62385c499135dfd81baed5c2"
STDLIB="fe65b62b1742c8368a1b669bc8d11fd9ad85515efaa8d4456bb88aeaa6416be4"
SOURCE="aae60eaf2cef25885c9e8658864fe3f39099271fdb878e5c0c4df41363c3ed4a"
INPUT="fb42c6e46733e25feb4e71911e64814893f3cf9797ea33478647bf69d042e289"
FUEL=650_000_000
LINEAR_MEMORY=96*1024*1024
WASM_TIMEOUT=90


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def pin(path,digest):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"expected a regular pinned file: {path.name}")
    raw=path.read_bytes()
    if sha(raw)!=digest:
        raise ValueError(f"hash mismatch: {path.name}")
    return raw


def main(archive,work,verify_only=False):
    native_bin=archive/"upstream-src/build/tools/wasmtime-v51.0.0-x86_64-linux/wasmtime"
    reactor=archive/"host/wasi_python/artifacts/python.wasm"
    library=work/"readonly-lib"
    door=work/"no-host.wat"
    cmd=work/"run-reactor.wat"
    pin(native_bin,BIN)
    pin(reactor,WASM)
    if (library.is_symlink() or {p.name for p in library.iterdir()}!={"python315.zip"}
            or library.stat().st_mode & (stat.S_IWUSR|stat.S_IWGRP|stat.S_IWOTH)):
        raise ValueError("only a read-only stdlib directory may be preopened")
    stdlib_path=library/"python315.zip"
    pin(stdlib_path,STDLIB)
    if stdlib_path.stat().st_mode & (stat.S_IWUSR|stat.S_IWGRP|stat.S_IWOTH):
        raise ValueError("stdlib must be read-only")
    pin(door,"e4ed281addebc3d08d9ad0dabea448130131a98cd312bbe7a4adadd94e05a916")
    pin(cmd,"50189aea3762fa89395558b23f44a054dd50c5cee65e201cab0e4fbe907ca02e")
    source=pin(work/"scipy_interp1d_legacy.py",SOURCE).decode()
    data=pin(work/"interp-input.json",INPUT)
    expected=json.loads(pin(work/"host-scipy-1.17.0.json",
        "cd38082f07c83da9f51e91330de3117738073db5075c027fbcf0a363c5d3b702"))
    evidence={"scope":"full archived local Wasmtime reactor; not metered Site or v71",
              "wasmtime_version":"51.0.0","wasmtime_sha256":BIN,"wasm_sha256":WASM,
              "stdlib_sha256":STDLIB,"source_sha256":SOURCE,"input_sha256":INPUT,
              "wasmtime_fuel_limit":FUEL,"linear_memory_limit_bytes":LINEAR_MEMORY,
              "wasm_timeout_seconds":WASM_TIMEOUT,
              "host_calls":"always denied","network_inherited":False}
    if verify_only:
        print(json.dumps({**evidence,"verified":True,"guest_starts":0}))
        return 0
    # Actually inherit no user environment, network, host callback, or files
    # beyond this one read-only runtime directory and the fixed stdin bytes.
    soft,hard=resource.getrlimit(resource.RLIMIT_STACK)
    if soft!=resource.RLIM_INFINITY and soft<12*1024*1024:
        if hard!=resource.RLIM_INFINITY and hard<12*1024*1024:
            raise ValueError("host stack is too small for the archived reactor")
        resource.setrlimit(resource.RLIMIT_STACK,(12*1024*1024,hard))
    args=[str(native_bin),"run","-C","cache=n","-O","opt-level=0",
          "-W",f"fuel={FUEL},max-memory-size={LINEAR_MEMORY},max-wasm-stack=8388608,async-stack-size=10485760,timeout={WASM_TIMEOUT}s",
          "-S","inherit-network=n,tcp=n,udp=n","--dir",f"{library}::/usr/local/lib",
          "--env","PYTHON_COLORS=0","--env","OPENBLAS_NUM_THREADS=1",
          "--argv0","/usr/local/bin/python.wasm","--preload",f"host={door}",
          "--preload",f"guest={reactor}",str(cmd),"-I","-B","-c",source]
    began=time.perf_counter()
    actual=subprocess.run(args,input=data,capture_output=True,timeout=120,env={"PATH":"/usr/bin","LANG":"C"})
    evidence.update({"elapsed_s_including_compile":time.perf_counter()-began,
                     "cli_exit_code":actual.returncode,"stdout_bytes":len(actual.stdout),
                     "stdout_sha256":sha(actual.stdout),"stderr":actual.stderr.decode("utf-8","replace")})
    if actual.returncode or actual.stderr:
        print(json.dumps({**evidence,"verified":False,"readback":actual.stdout.decode("utf-8","replace")}))
        return 1
    got=json.loads(actual.stdout)
    if got.get("platform")!="wasi" or got.get("package")!={"numpy":"2.5.4","scipy":"1.18.1"}:
        raise ValueError("unexpected guest ABI or versions")
    stable=lambda d:{k:v for k,v in d.items() if k not in ("platform","package")}
    error=max(abs(a-b) for a,b in zip(got["in_range"],expected["in_range"],strict=True))
    fill_error=max(abs(a-b) for a,b in zip(got["asymmetric_fill"],expected["asymmetric_fill"],strict=True))
    ok=stable(got)==stable(expected)
    print(json.dumps({**evidence,"verified":ok,"guest_starts":1,"max_abs_error":error,
                      "max_fill_error":fill_error,"readback":got}))
    return 0 if ok else 1


if __name__=="__main__":
    if len(sys.argv) not in (3,4) or len(sys.argv)==4 and sys.argv[3]!="--verify-only":
        raise SystemExit("usage: verify_full_interp_wasi.py ARCHIVE FIXTURE_DIR [--verify-only]")
    raise SystemExit(main(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve(),len(sys.argv)==4))
