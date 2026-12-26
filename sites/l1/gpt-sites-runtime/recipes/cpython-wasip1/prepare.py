#!/usr/bin/env python3
"""Offline CPython WASIp1 source preflight and exact static-target command plan.

Never invokes configure, make, a compiler, a linker or a guest.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys

SOURCE_SHA = "abb0102e6d4ae027509bcb82327d9dd85515b44a3ba8ad538cfc5e9847029f68"
SDK_SHA = "b761e3a0721dbae9c09a0059e5fdb2bf917d1b4a8a7b430fb3b5aafb0984b2c4"
HOST_RUNNER = "/usr/bin/false"
STATIC_ARGV = ["/usr/bin/make", "-j2", "libpython3.13.a"]
SIZE_MACROS = {"SIZEOF_VOID_P":4,"SIZEOF_INT":4,"SIZEOF_LONG":4,"SIZEOF_SIZE_T":4,
               "SIZEOF_LONG_LONG":8,"SIZEOF_DOUBLE":8,"SIZEOF_LONG_DOUBLE":16}
SOURCE_ANCHORS = {"Include/Python.h","LICENSE","Tools/wasm/config.site-wasm32-wasi",
                  "Tools/wasm/wasi.py","config.guess","config.sub","configure","pyconfig.h.in"}
SDK_ANCHORS = {"bin/clang-23","share/wasi-sysroot/lib/wasm32-wasip1/libc.a",
               "lib/clang/23/lib/wasm32-unknown-wasip1/libclang_rt.builtins.a"}

def require(condition, message):
    if not condition:
        raise ValueError(message)

def valid_pin(pin):
    require(isinstance(pin, dict) and type(pin.get("bytes")) is int and pin["bytes"] > 0
            and isinstance(pin.get("sha256"), str) and re.fullmatch(r"[0-9a-f]{64}",pin["sha256"]),
            "invalid exact public pin")

def verify_profile(profile):
    require(isinstance(profile, dict) and profile.get("schema") == "lx.cpython-wasip1.static-provider/v1",
            "unsupported CPython recipe profile")
    try:
        s,t,c,b = (profile[k] for k in ("source","toolchain","configure","build"))
        require(s["version"]=="3.13.18" and s["archive"]["bytes"]==23243936
                and s["archive"]["sha256"]==SOURCE_SHA,"official source identity")
        require(t["version"]=="WASI SDK 34.0, clang 23.1.0" and t["target"]=="wasm32-wasip1"
                and t["archive"]["bytes"]==192383077 and t["archive"]["sha256"]==SDK_SHA,
                "official SDK target identity")
        require(t["sysroot"]=="share/wasi-sysroot" and t["compiler"]=="bin/clang-23"
                and t["cxx"]=="bin/clang++" and t["ar"]=="bin/llvm-ar" and t["ranlib"]=="bin/llvm-ranlib",
                "SDK role mismatch")
        require(c["build_triplet"]=="x86_64-pc-linux-gnu" and c["host_argument"]=="wasm32-wasip1"
                and c["hostrunner"]==HOST_RUNNER and c["build_python_major_minor"]=="3.13"
                and c["site_file"]=="Tools/wasm/config.site-wasm32-wasi"
                and c["compiler_flags"]==["--target=wasm32-wasip1","--sysroot=${SDK_ROOT}/share/wasi-sysroot","--no-default-config"]
                and c["size_macros"]==SIZE_MACROS and c["gil_disabled"] is False,"configure profile mismatch")
        require(b["argv"]==STATIC_ARGV and b["target"]=="libpython3.13.a"
                and b["target_executable_requested"] is False and b["target_guest_requested"] is False,
                "static-only target required")
        require(set(s["anchors"])==SOURCE_ANCHORS and set(t["anchors"])==SDK_ANCHORS,"anchor roster")
        for pin in [s["archive"],t["archive"],*s["anchors"].values(),*t["anchors"].values()]:
            valid_pin(pin)
    except (KeyError,TypeError) as e:
        raise ValueError("incomplete profile") from e

def canonical_path(value):
    require(isinstance(value,str) and re.fullmatch(r"(?:/[A-Za-z0-9_.+@-]+)+",value)
            and os.path.normpath(value)==value and all(x not in (".","..") for x in value.split("/")[1:]),
            "use a distinct canonical absolute ASCII path without whitespace")
    return value

def overlaps(a,b):
    x,y=PurePosixPath(a),PurePosixPath(b)
    return x==y or x in y.parents or y in x.parents

def make_plan(profile, source_root, sdk_root, build_root, build_python, host_libedit_dir=None):
    verify_profile(profile)
    s,k,b,p = [canonical_path(x) for x in (source_root,sdk_root,build_root,build_python)]
    require(not any(overlaps(a,c) for a,c in ((s,k),(s,b),(k,b),(s,p),(k,p),(b,p))),
            "source, SDK, build and host Python must be separate")
    editable = canonical_path(host_libedit_dir) if host_libedit_dir is not None else None
    require(editable is None or not overlaps(editable,b),"host libedit must not be build output")
    sysroot=k+"/share/wasi-sysroot"
    flags=" --target=wasm32-wasip1 --sysroot="+sysroot+" --no-default-config"
    cc=k+"/bin/clang-23"+flags
    env={"PATH":k+"/bin:/usr/bin:/bin","HOME":b,"TMPDIR":b,"LANG":"C.UTF-8",
         "LC_ALL":"C.UTF-8","TZ":"UTC","CC":cc,"CPP":cc+" -E","CXX":k+"/bin/clang++"+flags,
         "AR":k+"/bin/llvm-ar","RANLIB":k+"/bin/llvm-ranlib",
         "CONFIG_SITE":s+"/Tools/wasm/config.site-wasm32-wasi","HOSTRUNNER":HOST_RUNNER,
         "PKG_CONFIG_PATH":"","PKG_CONFIG_LIBDIR":sysroot+"/lib/pkgconfig:"+sysroot+"/share/pkgconfig",
         "PKG_CONFIG_SYSROOT_DIR":sysroot,"WASI_SDK_PATH":k,"WASI_SYSROOT":sysroot}
    if editable is not None:
        env["LD_LIBRARY_PATH"]=editable
    build_env=dict(env,PYTHONDONTWRITEBYTECODE="1")
    return {"configure":{"argv":["/usr/bin/sh",s+"/configure","--host=wasm32-wasip1",
              "--build=x86_64-pc-linux-gnu","--with-build-python="+p],"cwd":b,"env":env},
            "static_build":{"argv":list(STATIC_ARGV),"cwd":b,"env":build_env},
            "target_guest":False,"target_interpreter_link":False,"executed":False}

def check_stream(stream,pin):
    valid_pin(pin)
    h=hashlib.sha256();n=0
    while n<pin["bytes"]:
        data=stream.read(min(1024*1024,pin["bytes"]-n))
        require(isinstance(data,bytes) and bool(data),"short public material")
        n+=len(data);h.update(data)
    require(stream.read(1)==b"" and n==pin["bytes"] and h.hexdigest()==pin["sha256"],
            "public byte count or SHA mismatch")
    return {"bytes":n,"sha256":h.hexdigest()}

def stamp(z):
    return (z.st_dev,z.st_ino,z.st_mode,z.st_nlink,z.st_size,z.st_mtime_ns,z.st_ctime_ns)

def regular_open(path):
    require(os.path.realpath(path)==path,"unexpected symlink or noncanonical file")
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
    try:
        z=os.fstat(fd)
        require(stat.S_ISREG(z.st_mode) and stamp(z)==stamp(os.lstat(path)),"not a named regular file")
        return fd,z
    except BaseException:
        os.close(fd)
        raise

def check_file(path,pin):
    fd,z=regular_open(path)
    try:
        require(z.st_size==pin["bytes"],"public material size mismatch")
        with os.fdopen(fd,"rb",closefd=False) as f:
            result=check_stream(f,pin)
        require(stamp(z)==stamp(os.fstat(fd))==stamp(os.lstat(path)),"material changed")
        return result
    finally:
        os.close(fd)

def exact_directory(path):
    require(os.path.realpath(path)==path and stat.S_ISDIR(os.lstat(path).st_mode),"not a canonical directory")

def target_tool(sdk,rel):
    p=sdk+"/"+rel;r=os.path.realpath(p)
    require(r.startswith(sdk+"/") and stat.S_ISREG(os.stat(p).st_mode) and os.access(p,os.X_OK),
            "missing or outside-SDK tool role")

def material_preflight(profile, source_root,sdk_root,build_root,build_python,source_archive,sdk_archive,
                       host_libedit_dir=None):
    plan=make_plan(profile,source_root,sdk_root,build_root,build_python,host_libedit_dir)
    for folder in (source_root,sdk_root,os.path.dirname(build_root),sdk_root+"/share/wasi-sysroot"):
        exact_directory(folder)
    require(not os.path.lexists(build_root),"fresh build path required")
    for exe in (build_python,HOST_RUNNER):
        require(os.path.realpath(exe)==exe and stat.S_ISREG(os.lstat(exe).st_mode) and os.access(exe,os.X_OK),
                "missing canonical host tool")
    if host_libedit_dir is not None:
        exact_directory(host_libedit_dir)
    for rel in ("bin/clang-23","bin/clang++","bin/llvm-ar","bin/llvm-ranlib"):
        target_tool(sdk_root,rel)
    sa=check_file(canonical_path(source_archive),profile["source"]["archive"])
    ka=check_file(canonical_path(sdk_archive),profile["toolchain"]["archive"])
    anchors={}
    for kind,root in (("source",source_root),("toolchain",sdk_root)):
        anchors[kind]={n:check_file(root+"/"+n,pin) for n,pin in profile[kind]["anchors"].items()}
    return {"stage":"source-preflight","archive_pins":{"source":sa,"sdk":ka},"selected_anchors":anchors,
            "whole_extracted_tree_identity_proven":False,"plan":plan}

def unique_value(text,key):
    rows=re.findall(r"^"+re.escape(key)+r"[ \t]*=[ \t]*(.*)$",text,re.MULTILINE)
    require(len(rows)==1,"missing or duplicate Makefile variable "+key)
    return rows[0].strip()

def check_configured_text(profile,makefile,pyconfig,build_python):
    verify_profile(profile)
    p=canonical_path(build_python)
    for k,value in SIZE_MACROS.items():
        hits=re.findall(r"^#[ \t]*define[ \t]+"+re.escape(k)+r"[ \t]+([0-9]+)[ \t]*$",pyconfig,re.MULTILINE)
        require(hits==[str(value)],"wrong target macro "+k)
    require(re.search(r"^/\*[ \t]*#undef[ \t]+Py_GIL_DISABLED[ \t]*\*/[ \t]*$",pyconfig,re.MULTILINE)
            and not re.search(r"^#[ \t]*define[ \t]+Py_GIL_DISABLED\b",pyconfig,re.MULTILINE),
            "expected GIL-enabled config")
    vals={"VERSION":"3.13","ABIFLAGS":"","LIBRARY":"libpython$(VERSION)$(ABIFLAGS).a",
          "HOSTRUNNER":HOST_RUNNER,"PYTHON_FOR_FREEZE":p,
          "FREEZE_MODULE_BOOTSTRAP":"$(PYTHON_FOR_FREEZE) $(srcdir)/Programs/_freeze_module.py",
          "FREEZE_MODULE":"$(FREEZE_MODULE_BOOTSTRAP)"}
    for k,v in vals.items():
        require(unique_value(makefile,k)==v,"unexpected configured variable "+k)
    require(len(re.findall(r"^\$\(LIBRARY\):[ \t]+\$\(LIBRARY_OBJS\)[ \t]*$",makefile,re.MULTILINE))==1
            and re.search(r"^\t\$\(AR\)[ \t]+\$\(ARFLAGS\)[ \t]+\$@[ \t]+\$\(LIBRARY_OBJS\)[ \t]*$",makefile,re.MULTILINE),
            "static archive rule missing")
    return {"stage":"configured-text-preflight","static_target":"libpython3.13.a",
            "target_macros":dict(SIZE_MACROS),"host_freezer":p,"hostrunner":HOST_RUNNER,
            "whole_make_graph_proven":False,"target_link_proven":False,"guest":False}

def read_text_bounded(path,cap):
    fd,z=regular_open(path)
    try:
        require(z.st_size<=cap,"text input too large")
        b=bytearray()
        while len(b)<z.st_size:
            q=os.read(fd,min(65536,z.st_size-len(b)));require(bool(q),"short text");b.extend(q)
        require(os.read(fd,1)==b"" and stamp(z)==stamp(os.fstat(fd))==stamp(os.lstat(path)),"text changed")
        return b.decode("utf-8","strict")
    finally:
        os.close(fd)

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("plan","preflight","configured"))
    for name in ("source-root","sdk-root","build-root","build-python"):
        parser.add_argument("--"+name,required=True)
    parser.add_argument("--source-archive")
    parser.add_argument("--sdk-archive")
    parser.add_argument("--host-libedit-dir")
    a=parser.parse_args(argv)
    try:
        profile_path=str(Path(__file__).resolve().with_name("profile.json"))
        profile=json.loads(read_text_bounded(profile_path,1024*1024))
        plan=make_plan(profile,a.source_root,a.sdk_root,a.build_root,a.build_python,a.host_libedit_dir)
        if a.action=="plan":
            result=plan
        elif a.action=="preflight":
            require(a.source_archive is not None and a.sdk_archive is not None,"preflight requires both official archives")
            result=material_preflight(profile,a.source_root,a.sdk_root,a.build_root,a.build_python,
                                      a.source_archive,a.sdk_archive,a.host_libedit_dir)
        else:
            exact_directory(a.build_root)
            result=check_configured_text(profile,read_text_bounded(a.build_root+"/Makefile",1024*1024),
                                         read_text_bounded(a.build_root+"/pyconfig.h",1024*1024),a.build_python)
        print(json.dumps(result,sort_keys=True,indent=2,ensure_ascii=True))
        return 0
    except (OSError,ValueError,UnicodeError,json.JSONDecodeError) as e:
        print("CPython WASIp1 preflight HOLD: "+str(e),file=sys.stderr)
        return 2

if __name__=="__main__":
    sys.exit(main())
