"""Compile a fresh, already reconciled local WASI candidate. Does not run guests."""
import concurrent.futures
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys

from prepare import SDK, WASIPY
from reconstruct import digest, deps, require, record, sections, verify

CXX = SDK + "/bin/clang++"
NM = SDK + "/bin/llvm-nm"
HOST = "tools/python/bin/python3.15"
CYTHON = "tools/pylib/cython.py"
PY = "Python-3.15.2/Include"
NUMPY = "numpy-install/usr/local/lib/python3.15/site-packages/numpy/_core/include"
SYSROOT = SDK + "/share/wasi-sysroot"


def build(root, job, plan):
    src = job/"src"
    env = {"LC_ALL":"C","PATH":"/usr/bin:/bin","HOME":str(job),"TMPDIR":str(job),
           "PYTHONPATH":str(root/"tools/pylib"),"PYTHONHASHSEED":"0"}
    inc = (root/PY, root/WASIPY, root/NUMPY, src/"qutip/core/data")
    extra_allowed = (root/SDK/"lib/clang/23/include",root/SYSROOT/"include")
    command = [root/CXX, "--no-default-config", "-ffp-contract=off", "--target=wasm32-wasip1",
               "--sysroot="+str(root/SYSROOT), "-fwasm-exceptions", "-O2",
               *["-I"+str(x) for x in inc]]
    names = dict(plan["modules"], **plan["extra_cpp"])
    flag = job/"compile-attempt.json"
    require(not flag.exists(), "compile replay")
    require(digest(job/"python315.zip") == plan["runtime_zip_sha256"], "candidate archive mismatch")
    for n,d in plan["source_sha"].items():
        require(digest(src/n)==d,"source changed: "+n)
    for s,d in plan["inputs"].items():
        require(digest(Path(s))==d,"link donor changed: "+Path(s).name)
    # Parent gates this separate attempt on terminal reconciliation before invoking.
    record(flag,{"status":"compile_started","plan_sha256":digest(job/"plan.json"),
                 "source_count":len(plan["source_sha"]),"fresh":True,"guest":False})
    reports = {}

    def run(args, label, timeout):
        with (job/(label+".stdout")).open("xb") as out,(job/(label+".stderr")).open("xb") as err:
            p = subprocess.Popen(["/usr/bin/prlimit", "--fsize=8388608", "--", *args], cwd=job,
                                 env=env, stdin=subprocess.DEVNULL, stdout=out, stderr=err,
                                 start_new_session=True)
            try:
                code = p.wait(timeout=timeout)
            except BaseException:
                try:
                    os.killpg(p.pid,signal.SIGKILL)
                except ProcessLookupError:
                    pass
                p.wait()
                raise
        require(code==0,f"{label}: exit {code}")
        return (job/(label+".stdout")).read_bytes()

    def compile_one(name, rel):
        step = "cython" if name in plan["modules"] else "clang"
        out = name+".o"
        try:
            cy, hdr = {}, {}
            cxx = str(Path("src")/rel)
            if name in plan["modules"]:
                cxx = name+".cpp"
                run([root/HOST, "-sSB", root/CYTHON, "--cplus", "--module-name", name, "--depfile",
                     "-I", src, "-I", root/"numpy-build", "-I", root/"scipy-build", "-o", cxx,
                     src/rel], name+".cython", 45)
                cy = deps(job,job/(cxx+".dep"),cxx,
                          [src,root/"numpy-build/numpy",root/"scipy-build/scipy",root/"tools/pylib/Cython"],
                          [src/rel])
                for n,s in cy.items():
                    p = (job/n).resolve()
                    if p.is_relative_to(src):
                        require(s==plan["source_sha"].get(p.relative_to(src).as_posix()),
                                "Cython staged source drift")
                    if p.is_relative_to(root):
                        require(p.suffix in {".pxd",".pxi"},"unexpected Cython dependency")
            step = "clang"
            dep = name+".headers.d"
            run([*command,"-MD","-MF",dep,"-c",cxx,"-o",out],name+".clang",60)
            hdr = deps(job,job/dep,out,[*inc,*extra_allowed,job/cxx],[job/cxx])
            step = "symbols"
            obj = (job/out).read_bytes()
            sec = sections(obj) if name in plan["modules"] else []
            require(obj.startswith(b"\0asm\x01\0\0\0") and b"linking" in obj,"not WASM object")
            nm = run([root/NM,"-P","--extern-only","--no-demangle",out],name+".nm",5)
            require(not (job/(name+".nm.stderr")).stat().st_size,"nm diagnostics")
            owners = []
            for row in nm.decode().splitlines():
                sym,typ,address,size = row.split()
                require(len(typ)==1 and typ in "ABDGIRSTNUvwVWCu" and all(
                    re.fullmatch("[a-fA-F0-9]+",v) for v in (address,size)),"unknown nm row")
                require(sym!="_idxint_size","_idxint_size escaped private linkage")
                if typ not in "UvwVWCu":
                    owners.append((sym,typ))
            initializers = [(s,t) for s,t in owners if s.startswith("PyInit_")]
            demand = [("PyInit_"+name.rsplit(".",1)[-1],"T")] if name in plan["modules"] else []
            require(initializers==demand,f"wrong initializers: {initializers}")
            info = {"status":"compiled","object_sha256":sha256(obj).hexdigest(),
                    "bytes":len(obj),"sections":sec,
                    "dependencies":{"cython":cy,"clang":hdr},
                    "strong":[s for s,t in owners]}
        except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
            info = {"status":"blocked","stage":step,"error":str(exc)[:500]}
            log = job/(name+"."+step+".stderr")
            if log.is_file():
                info["diagnostic"] = log.read_bytes()[-2400:].decode(errors="replace")
        print(name,info["status"],info.get("stage",""),flush=True)
        return name,info

    strong = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        for n,info in pool.map(lambda kv:compile_one(*kv),names.items()):
            reports[n] = info
            for sym in info.get("strong",[]):
                strong.setdefault(sym,[]).append(n)
    collisions = {sym:names for sym,names in strong.items() if len(names)>1}
    blocked = [m for m,r in reports.items() if r["status"]!="compiled"]
    result = {"status":"blocked" if collisions or blocked else "all_direct_objects_scanned",
              "blocked":blocked,"collisions":collisions,"reports":reports,"guest_executed":False,
              "linked":False,"stop_observed":True,"plan_sha256":digest(job/"plan.json")}
    record(job/"compile-terminal.json",result)
    print(json.dumps({k:v for k,v in result.items() if k!="reports"},sort_keys=True))
    return int(bool(blocked or collisions))


if __name__=="__main__":
    _, b, p, auth = sys.argv
    require(auth=="--reconciled-new-compile","requires fresh reconcile; never replay")
    root,job = Path(b).resolve(strict=True),Path(p).resolve(strict=True)
    raise SystemExit(build(root,job,json.loads((job/"plan.json").read_bytes())))
