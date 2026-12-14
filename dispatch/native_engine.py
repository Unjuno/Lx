"""Explicit local native-science WASI engine. No Sites calls or host execution.

Trusted local operator, pinned official artifacts, fresh guest per job.
Read-only bundles and optional fresh memory scratch; no grants, callable host
tools, shell, or inherited host files.
"""
import base64
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import sys
import time
from native_bundles import (Tree, Scratch, BUNDLES_MAX, BUNDLE_BYTES_MAX,
                            FILES_MAX, FILE_BYTES_MAX, SCRATCH_MAX, SCRATCH_NODES_MAX,
                            SYNTHETIC_MTIME_NS)

PROFILE="native-local-v1"
FUEL_MAX=30_000_000_000
MEMORY_MAX=512*1024*1024
DEADLINE=30
STDOUT_MAX=4000
STDERR_MAX=2000
OUTPUT_MAX=262144
INPUT_MAX=262144
MAX_ITEMS=4
FRAME=b"\nLX-NATIVE-OUTPUT-V1:"
EXPECTED={
    "python.wasm":"47187089c9074e0184b91c79dcd807a79acfa16a62385c499135dfd81baed5c2",
    "python-snapshot.wasm":"2ae99cea5ef4583cfe17a63aaba5eb0f3d9e2964ed6ce4fdedc82be123700e84",
    "python-stdlib.zip":"fe65b62b1742c8368a1b669bc8d11fd9ad85515efaa8d4456bb88aeaa6416be4",
    "MANIFEST":"61fe074b3295719217753b52809fb4e52e8e0828749dc424aa5b3a6b600bab87",
}
# The build fingerprint is local-profile identity, never an L1 build digest.
def build_id():
    root=Path(__file__).resolve().parent
    h=hashlib.sha256()
    h.update(PROFILE.encode()+b"\0"+json.dumps(EXPECTED,sort_keys=True).encode())
    h.update(b"\0wasi-python=0.1.7;wasmtime=51.0.0")
    for name in ("native_engine.py","native_jobs.py","native_bundles.py"):
        h.update(b"\0"+name.encode()+b"\0"+(root/name).read_bytes())
    return h.hexdigest()

def verify_runtime():
    import wasi_python
    if wasi_python.__version__!="0.1.7" or version("wasmtime")!="51.0.0":
        raise ValueError("unexpected native runtime version")
    paths=wasi_python.artifacts()
    observed={}
    for p in (paths.plain,paths.snapshot,paths.stdlib_zip,paths.manifest):
        with p.open("rb") as f: digest=hashlib.file_digest(f,"sha256").hexdigest()
        if EXPECTED.get(p.name)!=digest:
            raise ValueError("native runtime artifact hash mismatch")
        observed[p.name]={"bytes":p.stat().st_size,"sha256":digest}
    if set(observed)!=set(EXPECTED):
        raise ValueError("unexpected artifact set")
    return wasi_python,paths,observed

class Inputs:
    """Read-only, flat in-memory data, no host filesystem path mapping."""
    def __init__(self,files,api):
        self.files=dict(files);self.api=api
    def stat(self,path):
        if path=="/":return self.api.Stat("dir",mtime_ns=SYNTHETIC_MTIME_NS)
        if path in self.files:return self.api.Stat("file",len(self.files[path]),mtime_ns=SYNTHETIC_MTIME_NS)
        return self.api.Errno.ENOENT
    def list(self,path):
        if path=="/":return [(n[1:],"file") for n in sorted(self.files)]
        return self.api.Errno.ENOTDIR if path in self.files else self.api.Errno.ENOENT
    def read(self,path):
        if path=="/":return self.api.Errno.EISDIR
        return self.files.get(path,self.api.Errno.ENOENT)

def wrapper(code,specs):
    # This source is executed *inside* the pinned WASI guest, never by host exec.
    # A footer emitted only on ordinary return carries named byte arrays.
    if not specs:return code
    limits={x["name"]:x["max_bytes"] for x in specs}
    return (
        "import base64 as _lx_b64, json as _lx_json, sys as _lx_sys\n"
        "_lx_limits="+repr(limits)+"\n"
        "_lx_items={}\n"
        "_lx_bad=False\n"
        "def lx_emit(name,data):\n"
        " global _lx_bad\n"
        " if name not in _lx_limits or name in _lx_items or not isinstance(data,(bytes,bytearray,memoryview)) or not 1<=len(data)<=_lx_limits[name]:\n"
        "  _lx_bad=True\n"
        "  raise ValueError('invalid named output')\n"
        " raw=bytes(data)\n"
        " if not 1<=len(raw)<=_lx_limits[name]:\n"
        "  _lx_bad=True\n"
        "  raise ValueError('invalid named output bytes')\n"
        " _lx_items[name]=_lx_b64.b64encode(raw).decode('ascii')\n"
        "_lx_user_source="+repr(code)+"\n"
        "exec(compile(_lx_user_source,'<lx-native-job>','exec'),globals())\n"
        "if _lx_bad or set(_lx_items)!=set(_lx_limits): raise ValueError('missing or invalid named output')\n"
        "_lx_sys.stdout.flush()\n"
        "_lx_sys.stdout.buffer.write("+repr(FRAME)+"+_lx_json.dumps(_lx_items,separators=(',',':')).encode('ascii')+b'\\n')\n"
        "_lx_sys.stdout.flush()\n"
    )

def capture_limit(specs):
    # Base64 expansion + bounded JSON keys + delimiter. Each stream has the
    # upstream cap; stderr and human stdout are additionally clipped below.
    return STDOUT_MAX+len(FRAME)+2+sum(4*((x["max_bytes"]+2)//3)+len(x["name"])+8 for x in specs)

def decode_outputs(raw,specs):
    if not specs:return raw,{}
    if raw.count(FRAME)!=1 or not raw.endswith(b"\n"):
        raise ValueError("missing or ambiguous output footer")
    text,frame=raw.split(FRAME,1)
    def pairs(rows):
        data={}
        for k,v in rows:
            if k in data:raise ValueError("duplicate output name")
            data[k]=v
        return data
    obj=json.loads(frame[:-1].decode("ascii"),object_pairs_hook=pairs)
    if not isinstance(obj,dict) or set(obj)!={s["name"] for s in specs}:
        raise ValueError("missing or unexpected named output")
    result={}
    for s in specs:
        name=s["name"];value=obj[name]
        if not isinstance(value,str) or len(value)>4*((s["max_bytes"]+2)//3):
            raise ValueError("output exceeds declared limit")
        data=base64.b64decode(value,validate=True)
        if not 1<=len(data)<=s["max_bytes"] or base64.b64encode(data).decode("ascii")!=value:
            raise ValueError("invalid named output bytes")
        result[name]=data
    return text,result

class Engine:
    def __init__(self):
        self.api,self.paths,self.artifacts=verify_runtime()
        self.build=build_id()
    def capabilities(self):
        return {"execution_profile":PROFILE,"runtime_build":self.build,"runtime":"local-wasmtime",
                "guest_python":"3.15.2","wasi_python":"0.1.7","wasmtime":"51.0.0",
                "fuel_metric":"wasmtime_instruction_fuel","limits":{"fuel":FUEL_MAX,
                "guest_linear_memory_bytes":MEMORY_MAX,"guest_deadline_s":DEADLINE,
                "source_bytes":16384,"input_count":MAX_ITEMS,"input_bytes_each":INPUT_MAX,
                "output_count":MAX_ITEMS,"output_bytes_each":OUTPUT_MAX,
                "stdout_bytes":STDOUT_MAX,"stderr_bytes":STDERR_MAX},
                "artifacts":self.artifacts,"host_shell":False,"network":False,
                "host_callbacks":False,"writable_mounts":"optional_fresh_memory_scratch","remote_site":False,
                "dependency_install":False,"additional_dependency_bundles":True,
                "virtual_filesystem_mtime":{"kind":"synthetic_fixed","unix_ns":SYNTHETIC_MTIME_NS},
                "bundles":{"formats":["zip","directory"],"count_max":BUNDLES_MAX,
                  "packed_bytes_total_max":BUNDLE_BYTES_MAX,"expanded_bytes_total_max":BUNDLE_BYTES_MAX,
                  "files_total_max":FILES_MAX,"file_bytes_max":FILE_BYTES_MAX,
                  "import_precedence":"after_bundled_runtime","read_only":True,
                  "project_mount":"/project"},
                "scratch":{"opt_in":True,"fresh_per_job":True,"mount":"/scratch",
                  "stored_bytes_max":SCRATCH_MAX,"nodes_max":SCRATCH_NODES_MAX,
                  "host_staging_bytes_max":MEMORY_MAX,"host_process_memory_cap":False}}
    def run(self,code,inputs,specs,fuel,*,bundles=None,scratch_bytes=0):
        # Inputs already validated and hash-pinned by the store. Recheck runtime
        # identity before each launch. The local host environment is trusted.
        api,paths,_=verify_runtime()
        if self.build!=build_id():raise ValueError("local engine source changed")
        bundles=bundles or []
        if type(scratch_bytes) is not int or not 0<=scratch_bytes<=SCRATCH_MAX:
            raise ValueError("invalid_scratch_bytes")
        mounts=[api.Mount(Inputs(inputs,api),"/work")] if inputs else []
        mounts.extend(api.Mount(Tree(b["files"],api),b["mount"]) for b in bundles)
        scratch=Scratch(scratch_bytes,api) if scratch_bytes else None
        if scratch is not None:mounts.append(api.Mount(scratch,"/scratch",writable=True))
        env={"MPLBACKEND":"Agg","OPENBLAS_NUM_THREADS":"1"}
        if scratch is not None:env.update({"TMPDIR":"/scratch","MPLCONFIGDIR":"/scratch/matplotlib"})
        source=wrapper(code,specs)
        if bundles or scratch is not None:
            # Append import-only mounts after the pinned runtime; no .pth handling
            # or host imports. Compile the user program separately for __future__.
            prefix="import sys as _lx_boot_sys\n_lx_boot_sys.dont_write_bytecode=True\n"
            prefix+="_lx_boot_sys.path.extend("+repr([b["mount"] for b in bundles])+")\n"
            source=prefix+"_lx_boot_source="+repr(source)+"\nexec(compile(_lx_boot_source,'<lx-native-bootstrap>','exec'),globals())\n"
        start=time.monotonic()
        r=api.run(["-c",source],root=False,grants=(),mounts=mounts,
                  host=None,tools=None,snapshot=False,deadline_s=DEADLINE,
                  memory_bytes=MEMORY_MAX,fuel=fuel,output_bytes=capture_limit(specs) if specs else STDOUT_MAX,
                  max_file_calls=10000,max_open_files=256,cache_dir=False,
                  env=env,artifacts=paths)
        # Only the return from the upstream call is positive stop evidence.
        # Any unexpected host exception leaves the store's running row held.
        raw=bytes(r.stdout);err=bytes(r.stderr)
        truncated=set(r.truncated)
        outputs={};failure=None
        if r.exit_code!=0 or r.trapped is not None:
            failure="guest_trapped" if r.trapped else "nonzero_exit"
        elif r.files and r.files.faults:
            failure="input_provider_fault"
        if scratch is not None:
            if scratch.limit_exceeded:failure=failure or "scratch_limit"
            elif r.files and any(x.mount=="/scratch" and x.method=="write" and
                    (x.at in ("close","sync","exit") or x.cause in ("fault","limit"))
                    for x in r.files.refused):
                failure=failure or "scratch_write_refused"
        if specs:
            if failure is None and "stdout" not in truncated:
                try:raw,outputs=decode_outputs(raw,specs)
                except (ValueError,TypeError,UnicodeError,RecursionError):
                    failure="invalid_named_outputs";outputs={}
            else:
                outputs={}
            # Never return the encoded artifact payload as ordinary log text.
            if FRAME in raw:raw=raw.split(FRAME,1)[0]
        stdout_cut="stdout" in truncated or len(raw)>STDOUT_MAX
        stderr_cut="stderr" in truncated or len(err)>STDERR_MAX
        if stdout_cut or stderr_cut:failure=failure or "truncated_output"
        if failure:outputs={}
        result={"exit_code":r.exit_code,"termination":r.trapped,
                "stdout":raw[:STDOUT_MAX].decode("utf-8","replace"),
                "stderr":err[:STDERR_MAX].decode("utf-8","replace"),
                "stdout_truncated":stdout_cut,"stderr_truncated":stderr_cut,
                "fuel_used":r.fuel_used,"fuel_metric":"wasmtime_instruction_fuel",
                "call_elapsed_s":round(time.monotonic()-start,3),
                "runtime":"local-wasmtime","execution_profile":PROFILE}
        if scratch is not None:
            result["scratch"]={"max_stored_bytes":scratch_bytes,"stored_bytes":scratch.used,
                "peak_stored_bytes":scratch.peak_bytes,"discarded_after_job":True,
                "limit_exceeded":scratch.limit_exceeded,"host_staging_bytes_max":MEMORY_MAX}
        return result,outputs,failure
