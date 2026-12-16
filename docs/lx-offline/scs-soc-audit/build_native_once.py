import json,subprocess,sys,shutil
from pathlib import Path
from hashlib import sha256
desk=Path.cwd()
src=desk/"source"; build=desk/"build";sdk=Path(sys.argv[1]);bin=sdk/"bin"
p=json.loads(subprocess.check_output([sys.executable,"-B","preflight.py","source",str(sdk),"."],text=True))
build.mkdir(exist_ok=False)
def run(args):
 mem=int(next(l.split()[1] for l in Path("/proc/meminfo").read_text().splitlines() if l.startswith("MemAvailable:")))
 if mem<4194304 or shutil.disk_usage(build).free<512*1024**2:raise RuntimeError("resource floor crossed")
 return subprocess.run([str(bin/args[0]),*map(str,args[1:])],cwd=src,timeout=30,check=True,stdout=subprocess.PIPE).stdout
objs=[]
for i,u in enumerate(p["units"]):
 o=build/f"{i:02d}-{Path(u).stem}.o"
 run(["clang",*p["flags"],"-c",u,"-o",o]);objs.append(o)
lib=build/"libscsdir.a"
run(["llvm-ar","rcsD",lib,*objs])
symbols=run(["llvm-nm","--defined-only",lib]).decode().split()
need=["scs","scs_version","scs_set_default_settings","QDLDL_factor","QDLDL_solve","amd_order"]
if any(n not in symbols for n in need):raise RuntimeError("original direct solver symbol missing")
wasm=build/"radius.wasm"
run(["clang",*p["flags"],desk/"solve_radius.c",lib,"-lm","-Wl,--fatal-warnings","-Wl,--gc-sections","-Wl,--strip-all","-Wl,--max-memory=100663296","-o",wasm])
print(json.dumps({"symbols":need,"members":len(objs),"artifacts":{k.name:{"bytes":k.stat().st_size,"sha256":sha256(k.read_bytes()).hexdigest()} for k in (lib,wasm)}}))
