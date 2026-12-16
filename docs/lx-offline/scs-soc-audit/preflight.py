#!/usr/bin/env python3
"""Source and resource preflight; never compiles, links or launches a guest."""
from hashlib import sha1,sha256
import json,shutil,sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
def req(ok, text):
    if not ok:raise ValueError(text)
def entries(root, manifest):
    for name, pins in manifest["files"].items():
        p=root/name
        req(p.resolve().is_relative_to(root),"source escape "+name)
        raw=p.read_bytes()
        req(sha256(raw).hexdigest()==pins["sha256"],"raw source differs "+name)
        req(sha1(("blob %s\0"%len(raw)).encode()+raw).hexdigest()==pins["git_blob"],"Git source differs "+name)
    units=sorted(n for n,p in manifest["files"].items() if p["compile"])
    req(len(units)==28,"compiler input count")
    prefix="linsys/external/amd/"
    actual=sorted(str(x.relative_to(root)) for x in (root/prefix).glob("*.c"))
    req(actual==[u for u in units if u.startswith(prefix)],"AMD glob differs")
    return units
def main(root,sdk,scratch):
    root,sdk,scratch=[Path(x).resolve(strict=True) for x in (root,sdk,scratch)]
    m=json.loads((HERE/"source-manifest.json").read_bytes())
    units=entries(root,m)
    req(sha256((HERE/"solve_radius.c").read_bytes()).hexdigest()==m["fixture_sha256"],"fixture changed")
    for n,expected in m["toolchain_sha256"].items():
        req(sha256((sdk/"bin"/n).read_bytes()).hexdigest()==expected,"incorrect SDK "+n)
    free=shutil.disk_usage(scratch).free
    mem=int(next(l.split()[1] for l in Path("/proc/meminfo").read_text().splitlines() if l.startswith("MemAvailable:")))*1024
    req(mem>=4*1024**3 and free>=512*1024**2,"resource floors")
    flags=["--target=wasm32-wasip1","-Oz","-std=c11","-ffunction-sections","-fdata-sections","-fno-color-diagnostics"]
    flags+=["-D"+v for v in m["defines"]]
    flags+=["-I"+v for v in m["include_dirs"]]
    print(json.dumps({"files":len(m["files"]),"units":units,"flags":flags,
         "mem_available":mem,"memory_reserved":1024**3,"scratch_free":free,"wall_seconds":180,
         "compiler_jobs":1,"guest_instances":0,"capability_target":m["conditions"]},indent=2))
if __name__=="__main__":
    if len(sys.argv)!=4:raise SystemExit("usage: preflight.py SOURCE_ROOT SDK_ROOT SCRATCH_DIR")
    main(*sys.argv[1:])
