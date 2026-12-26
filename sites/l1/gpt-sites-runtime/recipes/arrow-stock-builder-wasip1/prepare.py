#!/usr/bin/env python3
"""Offline exact stock Arrow source selection and WASIp1 compile-only plan.

This entrypoint verifies/copies public upstream sources or emits argv only.
It does not invoke Clang, link an Arrow library, execute a guest, or activate a Site.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys

MAX_SOURCE = 2 * 1024 * 1024
MAX_TOTAL = 4 * 1024 * 1024
SETS = ("stockBuilder67", "stockDictionary2", "stockType12", "stockSmall5",
        "stockStatusString2", "stockArrayPrimitiveDecimal2", "stockNestedUnionPrimitive3")
ROLE_SETS = {
    "builder": ("stockBuilder67",),
    "dict": ("stockDictionary2", "stockBuilder67"),
    "type": ("stockType12", "stockBuilder67"),
    "adaptive": ("stockSmall5", "stockBuilder67", "stockType12"),
    "binary": ("stockSmall5", "stockBuilder67", "stockType12"),
    "decimal": ("stockSmall5", "stockBuilder67", "stockType12"),
    "status": ("stockStatusString2", "stockBuilder67"),
    "string_builder": ("stockStatusString2", "stockBuilder67"),
    "array_primitive": ("stockArrayPrimitiveDecimal2", "stockBuilder67"),
    "array_decimal": ("stockArrayPrimitiveDecimal2", "stockBuilder67"),
    "builder_nested": ("stockNestedUnionPrimitive3", "stockBuilder67", "stockSmall5"),
    "builder_union": ("stockNestedUnionPrimitive3", "stockBuilder67", "stockSmall5"),
    "builder_primitive": ("stockNestedUnionPrimitive3", "stockBuilder67", "stockSmall5"),
}
SDK_COMPILER = {"bytes": 118616,
                "sha256": "061f88b9f4c48f3742434c2513d5038ab7fa4dc27abff5cb13b5eaedcb51d6ea"}
FLAGS_BEFORE_INCLUDE = ["-DARROW_EXPORTING", "-DARROW_WITH_TIMING_TESTS"]
FLAGS_AFTER_RESOURCE = ["-fexceptions", "-fwasm-exceptions",
                        "-mllvm", "-wasm-use-legacy-eh=false", "-mllvm", "-wasm-enable-sjlj",
                        "-Qunused-arguments", "-fcolor-diagnostics", "-Wall",
                        "-Wno-unknown-warning-option", "-Wno-pass-failed", "-O3",
                        "-DNDEBUG", "-O2", "-std=c++17", "-fPIC"]


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def pin(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def git_blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()


def canonical(value, exists=True):
    p = Path(value).absolute()
    require(re.fullmatch(r"(?:/[A-Za-z0-9_.+@-]+)+", str(p)) is not None
            and str(p) == os.path.normpath(str(p)), "use simple canonical absolute paths")
    if exists:
        require(p == p.resolve(strict=True) and p.is_dir() and not p.is_symlink(),
                "canonical directory required")
    else:
        canonical(p.parent)
        require(not os.path.lexists(p), "fresh directory required")
    return p


def separate(*paths):
    require(all(a != b and a not in b.parents and b not in a.parents
                for i, a in enumerate(paths) for b in paths[i+1:]), "separate roots required")


def relative_source(name):
    return isinstance(name, str) and name.startswith("cpp/src/arrow/") and all(
        re.fullmatch(r"[A-Za-z0-9_.+-]+", p) and p not in (".", "..")
        for p in name.split("/")) and name.endswith((".h", ".cc"))


def read_regular(path, cap):
    require(path == path.resolve(strict=True), "noncanonical input file")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    try:
        s = os.fstat(fd)
        st = lambda z: (z.st_dev,z.st_ino,z.st_mode,z.st_nlink,z.st_size,z.st_mtime_ns,z.st_ctime_ns)
        require(stat.S_ISREG(s.st_mode) and 0 < s.st_size <= cap
                and st(s) == st(path.lstat()), "regular bounded source")
        b = bytearray()
        while len(b) < s.st_size:
            v = os.read(fd, min(65536,s.st_size-len(b)))
            require(bool(v), "short input")
            b.extend(v)
        require(os.read(fd,1)==b"" and st(s)==st(os.fstat(fd))==st(path.lstat()),
                "input identity changed")
        return bytes(b)
    finally:
        os.close(fd)


def verify_source(data, row):
    require(pin(data)=={"bytes":row["bytes"],"sha256":row["sha256"]}
            and git_blob(data)==row["gitBlob"], "official source pin differs")


def write_new(path, data):
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    try:
        n=0
        while n<len(data):
            z=os.write(fd,data[n:])
            require(z>0,"short write")
            n+=z
        os.fsync(fd)
    finally:
        os.close(fd)
    require(read_regular(path,max(len(data),1))==data,"source copy readback mismatch")


def verify_evidence(data):
    require(data["upstream"]["tag"]=="apache-arrow-20.0.0"
            and data["upstream"]["releaseArchive"]["sha256"]==
            "89efbbf852f5a1f79e9c99ab4c217e2eb7f991837c005cba2d4a2fbd35fad212",
            "wrong release")
    sources=data["sources"]["files"]
    require(len(sources)==93 and len({x["path"] for x in sources})==93
            and data["sources"]["filesCount"]==93
            and sum(x["bytes"] for x in sources)==data["sources"]["bytes"]==1426827,
            "exact source roster")
    for row in sources:
        require(relative_source(row["path"]) and row["sourceSet"] in SETS
                and type(row["bytes"]) is int and 0<row["bytes"]<=MAX_SOURCE
                and re.fullmatch(r"[0-9a-f]{64}",row["sha256"])
                and re.fullmatch(r"[0-9a-f]{40}",row["gitBlob"]),"invalid source lock row")
    expected_counts=dict(zip(SETS,(67,2,12,5,2,2,3)))
    require({k:sum(x["sourceSet"]==k for x in sources) for k in SETS}==expected_counts,
            "exact source-group partition")
    require(tuple(x["name"] for x in data["roles"])==tuple(ROLE_SETS)
            and len({x["source"] for x in data["roles"]})==13,"exact stock role order and unique sources")
    for r in data["roles"]:
        require(r["guest"] is False and r["link"] is False
                and any(x["path"]==r["source"] and x["sourceSet"]==ROLE_SETS[r["name"]][0] for x in sources),
                "role source/compile boundary")
    return sources


def evidence():
    p=Path(__file__).with_name("provider-evidence.json").resolve()
    d=json.loads(read_regular(p,MAX_SOURCE).decode("utf-8"))
    verify_evidence(d)
    return d


def stage(source, overlay, data):
    source=canonical(source)
    overlay=canonical(overlay,False)
    separate(source,overlay)
    rows=verify_evidence(data)
    bodies=[]
    total=0
    for row in rows:
        b=read_regular(source/row["path"],MAX_SOURCE)
        verify_source(b,row);total+=len(b)
        require(total<=MAX_TOTAL,"aggregate source cap")
        bodies.append((row,b))
    os.mkdir(overlay,0o700)
    for row,b in bodies:
        p=overlay/row["sourceSet"]/row["path"]
        p.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
        write_new(p,b)
    return {"stage":"source-preflight","selectedFiles":len(rows),"selectedBytes":total,
            "officialSourceUnchanged":True,"compiler":False,"guest":False}


def plan(overlay,sdk,out,data,host_libedit=None):
    overlay,sdk,out=canonical(overlay),canonical(sdk),canonical(out,False)
    separate(overlay,sdk,out)
    rows=verify_evidence(data)
    for row in rows:
        verify_source(read_regular(overlay/row["sourceSet"]/row["path"],MAX_SOURCE),row)
    compiler=sdk/"bin/clang-23"
    require(pin(read_regular(compiler,MAX_SOURCE))==SDK_COMPILER and os.access(compiler,os.X_OK),
            "wrong SDK compiler")
    sysroot=canonical(sdk/"share/wasi-sysroot")
    resource=canonical(sdk/"lib/clang/23")
    libs=canonical(host_libedit) if host_libedit else None
    if libs:separate(libs,out)
    return make_commands(overlay,sdk,out,data,libs)


def make_commands(overlay,sdk,out,data,libs=None):
    """Pure fixed argv projection; paths have already been checked by plan()."""
    verify_evidence(data)
    compiler=sdk/"bin/clang-23"
    sysroot=sdk/"share/wasi-sysroot"
    resource=sdk/"lib/clang/23"
    plans=[]
    for role in data["roles"]:
        n=role["name"];root=out/n;obj=root/(n+".obj");dep=root/(n+".obj.d")
        includes=["-I"+str(overlay/s/"cpp/src") for s in ROLE_SETS[n]]
        src=overlay/ROLE_SETS[n][0]/role["source"]
        argv=[str(compiler),"--driver-mode=g++","--target=wasm32-wasip1",
              "--sysroot="+str(sysroot),*FLAGS_BEFORE_INCLUDE,*includes,
              "--no-default-config","-resource-dir",str(resource),*FLAGS_AFTER_RESOURCE,
              "-o",str(obj),"-c",str(src),"-MD","-MF",str(dep),"-MT",str(obj)]
        env={"PATH":"/usr/bin:/bin","HOME":str(root),"TMPDIR":str(root/"tmp"),
             "LANG":"C","LC_ALL":"C","TZ":"UTC"}
        if libs:env["LD_LIBRARY_PATH"]=str(libs)
        plans.append({"role":n,"cwd":str(root),"argv":argv,"env":env,
                      "privateFreshDirectories":[str(root),str(root/"tmp")]})
    return {"stage":"compile-only-plan","roles":plans,"compilerExecuted":False,
            "finalLink":False,"guest":False,
            "boundary":"Source group and stock role plan, not full native provider closure."}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="action",required=True)
    s=sub.add_parser("stage");s.add_argument("--source",required=True);s.add_argument("--overlay",required=True)
    q=sub.add_parser("plan");q.add_argument("--overlay",required=True);q.add_argument("--sdk",required=True)
    q.add_argument("--out",required=True);q.add_argument("--host-libedit-dir")
    a=p.parse_args(argv)
    try:
        d=evidence()
        result=stage(a.source,a.overlay,d) if a.action=="stage" else plan(a.overlay,a.sdk,a.out,d,a.host_libedit_dir)
        print(json.dumps(result,sort_keys=True))
        return 0
    except (OSError,ValueError,TypeError,KeyError) as error:
        print("Arrow stock WASIp1 HOLD: "+str(error),file=sys.stderr)
        return 2


if __name__=="__main__":
    sys.exit(main())
