"""Inspect candidate ABI without instantiating it. Fail closed, never auto-admit."""
import hashlib, json, re, subprocess, sys
from pathlib import Path

# These normal WASI operations are from the fixed LX shim plus fdstat flag
# handling already admitted for the offline serial LightGBM command probe.
ALLOWED = frozenset("""args_get args_sizes_get environ_get environ_sizes_get
clock_res_get clock_time_get fd_close fd_fdstat_get fd_fdstat_set_flags
fd_filestat_get fd_pread fd_prestat_get fd_prestat_dir_name fd_read fd_readdir
fd_seek fd_tell fd_write path_filestat_get path_open proc_exit random_get""".split())
objdump, validate, wasm, mode = sys.argv[1:]
if mode not in {"raw","metered"}:
    raise SystemExit("expected raw or metered")
binary = Path(wasm)
if not binary.is_file() or not 0 < binary.stat().st_size <= 64*1024*1024:
    raise SystemExit("candidate file-size limit")
subprocess.run([validate,"--enable-all",wasm],check=True,timeout=20)
lines = subprocess.check_output([objdump,"-x",wasm],text=True,timeout=20).splitlines()
sections = {}
section = None
for line in lines:
    title=re.fullmatch(r"([A-Za-z_]+)\[(\d+)\]:",line)
    if title:
        key,n=title.groups()
        if key in sections: raise SystemExit("duplicate section")
        sections[key]=[int(n),[]]; section=key
    elif section and line.startswith(" - "):
        sections[section][1].append(line)
    elif line.startswith("Start"):
        raise SystemExit("unexpected implicit start section")
    else:
        section=None

count, imports = sections["Import"]
found=[]
for imp in imports:
    m=re.fullmatch(r" - func\[\d+\] sig=\d+ .* <- wasi_snapshot_preview1\.([a-z0-9_]+)",imp)
    if not m or m[1] not in ALLOWED or m[1] in found: raise SystemExit("unsupported import: "+imp)
    found.append(m[1])
if len(found) != count: raise SystemExit("unparsed import list")
memcount, memory = sections["Memory"]
if memcount != 1 or len(memory)!=1: raise SystemExit("unexpected memory count")
m=re.fullmatch(r" - memory\[0\] pages: initial=(\d+) max=1536",memory[0])
if not m or not 0<int(m[1])<=1536: raise SystemExit("unexpected memory bounds")
exports=sections["Export"][1]
names=set()
for item in exports:
    x=re.fullmatch(r' - (memory|func|global)\[\d+\](?: <[^>]+>)? -> "([^"]+)"',item)
    if not x: raise SystemExit("unsupported export: "+item)
    names.add((x[1],x[2]))
expected={("memory","memory"),("func","_start")}
if mode=="metered": expected.add(("global","__l1_remaining"))
if names!=expected or len(exports)!=len(expected):
    raise SystemExit("unexpected exported ABI")
with binary.open("rb") as f:
    sha=hashlib.file_digest(f,"sha256").hexdigest()
print(json.dumps({"mode":mode,"sha256":sha,"bytes":binary.stat().st_size,
    "memory_initial_pages":int(m[1]),"memory_max_pages":1536,"imports":sorted(found),
    "exports":sorted(names),"wasm_validated":True,"guest_started":False},sort_keys=True))
