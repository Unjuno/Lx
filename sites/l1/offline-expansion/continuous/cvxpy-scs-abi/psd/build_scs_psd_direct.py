"""Prepare verified pinned SCS direct link, or execute one explicit approved build."""
import hashlib
import json
import os
import shutil
from pathlib import Path
import subprocess
import sys
import time
from link_python import CROSS, SDK, TABLE, RECIPE, OBJECTS, LINKER, resolve_recipe, verify_tools
from run_python import inspect

# Wasm Python core and the upstream NumPy C-API headers already used by LX.
NUMPY = "numpy-install/usr/local/lib/python3.15/site-packages/numpy/_core/include"
REGISTER = r"""
extern PyObject *PyInit__scs_direct(void);
static PyObject *ctx_scs_direct(void) {
    extern const char *_PyImport_SwapPackageContext(const char *);
    const char *old = _PyImport_SwapPackageContext("scs._scs_direct");
    PyObject *m = PyInit__scs_direct();
    _PyImport_SwapPackageContext(old);
    return m;
}
__attribute__((constructor)) static void register_scs_direct(void) {
    if (PyImport_AppendInittab("scs._scs_direct", ctx_scs_direct) < 0)
        Py_FatalError("SCS direct registration failed");
}
"""
def bl(b): return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def sha(b): return hashlib.sha256(b).hexdigest()

def plan(src, root, out):
    lockfile=Path(__file__).with_name("scs-source-lock.json")
    raw=lockfile.read_bytes()
    lock=json.loads(raw)
    assert len(lock["blobs"])==64
    guard=src/"wrapper/scs/scsmodule.h"
    opt=guard.read_bytes()
    ext=b"extern int scs_py_ctrlc_init(void);\n"
    call=b"  if (scs_py_ctrlc_init() < 0)\n    goto fail;\n"
    assert sha(raw)=="b64c9b271a24be57209ce8a66545d4f9a0d3ed961ae1d7556139048e7d9dca7b"
    assert sha(opt)=="2f87c6900c601d8413854f19176528a70dcc99ad694b255ce8b3a1f9fbfc6006"
    before_abi=opt
    for name in ("version","sizeof_int","sizeof_float"):
        pre=("static PyObject *"+name+"(PyObject *self").encode()
        fixed=pre+b", PyObject *unused) {"
        assert before_abi.count(fixed)==1
        before_abi=before_abi.replace(fixed,pre+b") {",1)
    assert sha(before_abi)=="d3e832103b7650e972b237d069d8d7b913c0902692e41c2fe8d37521d23f482d"
    back=before_abi
    for s in (ext,call):
        wrap=b"#if CTRLC > 0\n"+s+b"#endif\n"
        assert back.count(wrap)==1
        back=back.replace(wrap,s,1)
    for p,h in lock["blobs"].items():
        assert bl(back if src/p==guard else (src/p).read_bytes())==h,p
    assert (src/"wrapper/scs/pythoncapi-compat/pythoncapi_compat.h").read_bytes()==(src/"compat/pythoncapi_compat.h").read_bytes()
    verify_tools(root)
    assert sha((root/SDK/"wasm-ld").read_bytes())==LINKER
    table=(root/"l1-scipy-link/inittab.c").read_bytes()
    assert sha(table)==TABLE
    core=src/"core"; wrapper=src/"wrapper/scs"
    includes=[root/"Python-3.15.2/Include",root/CROSS,root/NUMPY,core/"include",core/"linsys",
              core/"linsys/cpu/direct",core/"linsys/external/amd",core/"linsys/external/qdldl"]
    cc=root/SDK/"clang"
    h=hashlib.sha256()
    for inc in includes:
        for p in sorted(inc.rglob("*.h")) if inc==root/NUMPY else []:
            h.update(p.relative_to(inc).as_posix().encode()+b"\0"+hashlib.sha256(p.read_bytes()).digest())
    opts=["--target=wasm32-wasip1","-Oz","-std=c11","-DNDEBUG","-DPYTHON","-DCTRLC=0","-DUSE_LAPACK=1",
          "-ffunction-sections","-fdata-sections","-fvisibility=hidden","-fno-color-diagnostics"]
    files=[src/p for p in sorted(lock["blobs"]) if p.startswith("core/") and p.endswith(".c")]
    files += [wrapper/"scspy.c",out/"register.c"]
    objs=[out/f"{i:02}.o" for i in range(len(files))]
    steps=[(f.name,[str(cc),*opts,*["-I"+str(x) for x in includes],"-c",str(f),"-o",str(o)])
           for f,o in zip(files,objs)]
    args=resolve_recipe(root)
    provider=root/"openblas-wasi/lib/libopenblas.a"
    provider_pin="81d7c1f41050e67a6751631d4052991e82eea64bd6771d0288a4edb5165bc234"
    assert sha(provider.read_bytes())==provider_pin and args.count(str(provider))==1
    args[args.index("python.wasm")]=str(out/"scs-compact.wasm")
    k=args.index("Modules/inittab.o")
    args[k:k+1]=list(map(str,objs))
    args += ["-Wl,--strip-all","-Wl,--threads=1","-Wl,--compress-relocations"]
    stamp=dict(source_lock=sha(raw),source_files=len(files),guard=[sha(back),sha(before_abi)],noargs=[sha(before_abi),sha(opt)],
               recipe=RECIPE,objects=OBJECTS,clang=sha(cc.read_bytes()),numpy_headers=h.hexdigest(),
               ctrcl="CTRLC=0; omitted Python signal bridge",profile="direct + genuine LP64 USE_LAPACK; no spectral extensions or OpenMP",openblas=provider_pin)
    return (table+REGISTER.encode(),steps,args,stamp)

def main(src,root,out,execute=False):
    assert not out.exists() and out.parent==Path("/tmp")
    assert shutil.disk_usage(out.parent).free>=512*1024**2
    table,steps,args,stamp=plan(src,root,out)
    print(json.dumps(stamp),flush=True)
    if not execute: return
    out.mkdir(mode=0o700)
    (out/"register.c").write_bytes(table)
    start=time.monotonic()
    try:
        for n, argv in [*steps,("compact link",args)]:
            stamp["phase"]=n
            p=subprocess.run(argv,cwd=root/CROSS,capture_output=True,timeout=60)
            if p.returncode:
                stamp.update(exit_code=p.returncode,stderr=p.stderr.decode(errors="replace")[:2000].replace(str(src),"<source>").replace(str(root),"<toolchain>").replace(str(out),"<out>"))
                raise RuntimeError("compiler or linker failed")
        b=(out/"scs-compact.wasm").read_bytes()
        assert len(b)<32<<20
        abi=inspect(b)
        assert abi["memory"]==[640,1536]
        stamp.update(phase="compact link",status="PASS",sha256=sha(b),bytes=len(b),abi=abi)
    except Exception as e:
        stamp.update(status="FAIL",reason=type(e).__name__)
        raise
    finally:
        stamp["elapsed_s"]=time.monotonic()-start
        (out/"scs-link-result.json").write_text(json.dumps(stamp,indent=2)+"\n")
        print(json.dumps(stamp))
if __name__=="__main__":
    if len(sys.argv) not in (4,5) or (len(sys.argv)==5 and sys.argv[4]!="--build"):
        sys.exit("usage: build_scs_psd_direct.py SOURCE_TOOLCHAIN_INTAKE LX_BUILD NEW_OUT [--build]")
    main(*(Path(s).resolve() for s in sys.argv[1:4]),len(sys.argv)==5)
