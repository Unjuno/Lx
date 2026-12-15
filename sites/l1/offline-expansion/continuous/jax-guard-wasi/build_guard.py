"""One genuine JAX native CPU guard relink using unchanged Sparse LX donor.
Dry-run verifies all inputs. --build compiles, links, meters, and statically
validates; no WebAssembly instance or Python guest is created.
"""
import hashlib,io,json,os,re,shlex,shutil,subprocess,sys,tempfile,time
from pathlib import Path
from threading import Timer

SHA=hashlib.sha256
SDK="tools/wasi-sdk-34.0-x86_64-linux/bin"
CROSS="Python-3.15.2/cross-build/wasm32-wasip1"
INPUTS={
 "tools/wasi-sdk-34.0-x86_64-linux/bin/clang":"061f88b9f4c48f3742434c2513d5038ab7fa4dc27abff5cb13b5eaedcb51d6ea",
 "tools/wasi-sdk-34.0-x86_64-linux/bin/wasm-ld":"ec1daef61bc84256bf7c4a8491b3ea9abcc7163d9aaf6aa8e8bc6faa18f99043",
 "tools/wasi-sdk-34.0-x86_64-linux/bin/llvm-nm":"54cfa94e7cbf1e4c13b7be58c4df63c7d1981f69898187f9e289e44ce8f135f0",
 "Python-3.15.2/Include/Python.h":"16a0a81c86d9483bab034b94686cdba00ce49ed7332e6409ce7177382b4516c5",
 CROSS+"/pyconfig.h":"cd3cc769fbf9af8c64e327b6f0e24fb24ea44e375a047a661ae606b2b3ed2456",
 "l1-scipy-link/inittab.c":"cf12d9e7507dff93fb4ba66a4ce5fcb8c3158f2a4e135af8ecb6b8f4bee5f44b",
}
WABT={
 "wasm2wat":"0665f017ce4c164b2115a487d5b3bf2bf4a466aebc1023db037099e7b6fca2f5",
 "wat2wasm":"d391e7573bc1268dfc54b23312f5fa7950cffa956b16d4cfedb0ae19a09c36b1",
 "wasm-validate":"7b00c92f24233ac8b4a9b5b6415124c2f5464830ee458788c89571dc07f4828c",
}
GUARD="72f0172a9810791f2364053148ad7b5568f4b0529a2a84078cac152ef6f04ffb"
BLOB="d18478eb57d56c73262c8c5984d47fff216ac3b1"
JAX="c8032a9904eeb2410995425f817929f507fe22d5"
RECIPE="ed21e20d72e93d0bc0064d39c61932a00f34d604ccfedf7c25b53474a884fc79"
OBJECTS="75fcadb63eb921db03b4ff239f566f34072e08b94dfe2a39d3d881f787f0488e"
IMPORTS="fc079c149639d7091ea84f471049a33fef6e27acbe407dce793c278ce447def3"
METER_ORIGIN="de214b5d87e5417ac125d0aec8a3e9cc00e3c0970fea64447596d29bb1fd4503"
METER_IMPL="9adb08a6f7ae981b5aaa57485e7b11148f1dd3941ac217614a33676cd2f30d2e"
MAX=32*1024**2

ADAPTER=b"""
extern PyObject *PyInit_cpu_feature_guard(void);
static PyObject *lx_jax_guard_ctx(void) {
    const char *previous = _PyImport_SwapPackageContext("jaxlib.cpu_feature_guard");
    PyObject *result = PyInit_cpu_feature_guard();
    _PyImport_SwapPackageContext(previous);
    return result;
}
__attribute__((constructor)) static void lx_jax_guard_register(void) {
    if (PyImport_AppendInittab("jaxlib.cpu_feature_guard", lx_jax_guard_ctx) < 0)
        abort();
}
"""

def sha(data):
    return SHA(data).hexdigest()

def require(ok,why):
    if not ok: raise ValueError(why)

def pin(path,d):
    body=path.read_bytes()
    require(sha(body)==d,f"wrong SHA: {path.name}")
    return body

def source_blob(data):
    return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()

def recipe(root):
    text=(root/"l1-scipy-link/build.log").read_text()
    line=[x for x in text.splitlines() if " -o python.wasm " in x][-1]
    prefix,sep,_=line.partition("/"+SDK+"/clang")
    require(sep and prefix.startswith("/"),"unknown original link path")
    form=shlex.split(line.replace(prefix,"$ROOT"))
    require(sha(json.dumps(form,separators=(",",":")).encode())==RECIPE,"wrong donor link recipe")
    count=0; digest=SHA()
    for arg in form:
        if arg.endswith((".o",".a")) and arg!="Modules/inittab.o":
            body=(root/CROSS/arg.replace("$ROOT",str(root))).read_bytes()
            digest.update(arg.encode()+b"\0"+SHA(body).digest())
            count+=1
    require(count==312 and digest.hexdigest()==OBJECTS,"donor input identity")
    return [a.replace("$ROOT",str(root)) for a in form]

def inspect(raw, metered=False):
    stream=io.BytesIO(raw); require(stream.read(8)==b"\0asm\x01\0\0\0","module header")
    def leb():
        v=0
        for shift in range(0,35,7):
            n=stream.read(1)[0];v|=(n&127)<<shift
            if n<128:return v
        raise ValueError("malformed LEB")
    def text():
        return stream.read(leb()).decode()
    imports=[];exports=[];memory=None
    while tag:=stream.read(1):
        end=leb()+stream.tell()
        require(end<=len(raw) and tag!=b"\x08","section length or start section")
        if tag==b"\x02":
            for _ in range(leb()):
                module,name,kind=text(),text(),leb()
                require(module=="wasi_snapshot_preview1" and kind==0,"unexpected import")
                imports.append(name);_=leb()
        elif tag==b"\x05":
            require(memory is None and leb()==1 and leb()==1,"unexpected memory layout")
            memory=[leb(),leb()]
        elif tag==b"\x07":
            for _ in range(leb()):
                name,k,num=text(),leb(),leb();exports.append([name,k])
        stream.seek(end)
    expected=[["memory",2],["_start",0]]+([["__l1_remaining",3]] if metered else [])
    names=sha(" ".join(sorted(imports)).encode())
    require(len(imports)==42 and names==IMPORTS and memory==[640,1536] and exports==expected,"ABI gate")
    return dict(import_count=len(imports),imports_sha256=names,memory_pages=memory,exports=exports)

FOOTER = b"""  (global $l1_fuel (mut i32) (i32.const 5000000))
  (export "__l1_remaining" (global $l1_fuel))
  (func $l1_spend
    global.get $l1_fuel
    i32.eqz
    if
      unreachable
    end
    global.get $l1_fuel
    i32.const 1
    i32.sub
    global.set $l1_fuel)
)
"""

def meter(source, dest):
    header = re.compile(rb"^  \(func [^\n]+$")
    locals_ = re.compile(rb"^    \(local [^\n]*\)$")
    loop = re.compile(rb"^([ ]+)loop(?:[ \t]+.*)?$")
    functions = loops = 0
    entry = False
    line = source.readline()
    if not line.startswith((b"(module ",b"(module\n")):
        raise ValueError("expected flat module")
    while line:
        current, line = line.rstrip(b"\n"), source.readline()
        if not line:
            current = current.rstrip()
            if not current.endswith(b")"):
                raise ValueError("truncated WAT")
            current = current[:-1]
            if not current:
                break
        if b"$l1_fuel" in current or b"$l1_spend" in current:
            raise ValueError("already metered")
        if entry:
            if locals_.fullmatch(current):
                dest.write(current+b"\n")
                continue
            if not current.startswith(b"    ") or current.startswith(b"    ("):
                raise ValueError("unexpected function entry")
            dest.write(b"    call $l1_spend\n")
            functions += 1
            entry = False
        if header.fullmatch(current):
            balance = current.count(b"(")-current.count(b")")
            if balance == 0:
                dest.write(current[:-1]+b"\n    call $l1_spend)\n")
                functions += 1
                continue
            if balance != 1:
                raise ValueError("unexpected folded function")
            entry = True
        dest.write(current+b"\n")
        if b"loop" in current and (m:=loop.fullmatch(current)):
            dest.write(m[1]+b"  call $l1_spend\n")
            loops += 1
    if functions<=500 or loops<=500 or entry:
        raise ValueError("incomplete instrumentation")
    dest.write(FOOTER)
    return functions,loops

def write(path,value):
    with path.open("x") as f:
        f.write(json.dumps(value,sort_keys=True,indent=2)+"\n")
        f.flush();os.fsync(f.fileno())

def action(root,wabt,source,out,execute):
    for name,d in INPUTS.items(): pin(root/name,d)
    for name,d in WABT.items():pin(wabt/name,d)
    guard=pin(source,GUARD)
    require(source_blob(guard)==BLOB,"wrong upstream Git blob")
    table=(root/"l1-scipy-link/inittab.c").read_bytes()+ADAPTER
    req = recipe(root)
    ident=dict(scope="Offline C guard only; no XLA or guest",jax_revision=JAX,upstream_git_blob=BLOB,
       guard_sha256=GUARD,donor_recipe_sha256=RECIPE,donor_312_objects_sha256=OBJECTS,
       generated_inittab_sha256=sha(table),adapter_sha256=sha(ADAPTER),meter_origin_sha256=METER_ORIGIN,
       verified_streaming_implementation_sha256=METER_IMPL,wasm_limit=MAX,guest_calls=0)
    if not execute:
        require(not out.exists(),"existing build attempt")
        print(json.dumps(ident,sort_keys=True));return
    require(shutil.disk_usage(out.parent).free>=1024*1024**2,"less than 1 GiB scratch")
    out.mkdir(mode=0o700,exist_ok=False)
    begun=time.monotonic()
    write(out/"attempt.json",{**ident,"state":"pending_or_started"})
    ident["phases"]=[]
    phase="prepare"
    def run(name,argv,cwd=out,limit=60):
        nonlocal phase
        phase=name
        result=subprocess.run(argv,cwd=cwd,timeout=limit,capture_output=True)
        detail=dict(phase=name,exit_code=result.returncode,stdout_bytes=len(result.stdout),
            stderr_bytes=len(result.stderr),stderr=result.stderr[:1400].decode(errors="replace")
              .replace(str(out),"$OUT").replace(str(root),"$DONOR"))
        ident["phases"].append(detail)
        require(result.returncode==0,f"failed {name}")
        return result.stdout
    def validate(path,key,metered):
        raw=path.read_bytes()
        require(len(raw)<MAX,"32MiB artifact cap")
        ident[key]=dict(bytes=len(raw),sha256=sha(raw),**inspect(raw,metered))
    try:
        (out/"cpu_feature_guard.c").write_bytes(guard)
        (out/"register.c").write_bytes(table)
        flags=["--target=wasm32-wasip1","-Oz","-std=c11","-DNDEBUG",
               "-ffunction-sections","-fdata-sections","-fvisibility=hidden","-fno-color-diagnostics",
               "-D_WASI_EMULATED_SIGNAL","-D_WASI_EMULATED_GETPID","-D_WASI_EMULATED_PROCESS_CLOCKS",
               "-I"+str(root/"Python-3.15.2/Include"),"-I"+str(root/CROSS)]
        for n in ("cpu_feature_guard","register"):
            run("cc:"+n,[root/SDK/"clang",*flags,"-c",n+".c","-o",n+".o"],limit=40)
        nm=run("symbols",[root/SDK/"llvm-nm",out/"cpu_feature_guard.o"],limit=10).decode()
        require(any(l.endswith(" T PyInit_cpu_feature_guard") for l in nm.splitlines()),"initializer not defined")
        ident["guard_object"]={"sha256":sha((out/"cpu_feature_guard.o").read_bytes()),
            "bytes":(out/"cpu_feature_guard.o").stat().st_size,
            "undefined":sorted(v.split()[-1] for v in nm.splitlines() if v.split()[-2:-1]==["U"])}
        compact=out/"compact.wasm";instrumented=out/"metered.wasm"
        req[req.index("python.wasm")]=str(compact)
        slot=req.index("Modules/inittab.o")
        req[slot:slot+1]=[str(out/"register.o"),str(out/"cpu_feature_guard.o")]
        req+=["-Wl,--strip-all","-Wl,--threads=1","-Wl,--compress-relocations"]
        run("compact-link",req,root/CROSS,60)
        validate(compact,"compact",False)
        phase="stream-meter"
        with tempfile.TemporaryDirectory(dir=out) as t:
            wat=Path(t)/"metered.wat"
            with wat.open("xb") as target, subprocess.Popen(
                    [wabt/"wasm2wat","--enable-all",compact],stdout=subprocess.PIPE) as p:
                deadline=Timer(90,p.kill);deadline.start()
                try:
                    ident["function_entries"],ident["loop_headers"]=meter(p.stdout,target)
                    require(p.wait(timeout=20)==0,"WAT conversion failed")
                finally:
                    deadline.cancel()
                    if p.poll() is None: p.kill()
            run("meter-assemble",[wabt/"wat2wasm","--enable-all",wat,"-o",instrumented],limit=100)
        validate(instrumented,"metered",True)
        run("static-validate",[wabt/"wasm-validate","--enable-all",instrumented],limit=45)
        ident["status"]="PASS"
    except (OSError,ValueError,subprocess.SubprocessError) as exc:
        ident.update(status="FAIL",failed_phase=phase,
                     reason=str(exc).replace(str(out),"$OUT").replace(str(root),"$DONOR")[:550])
    finally:
        ident.update(stop_observed=True,duration_s=time.monotonic()-begun)
        write(out/"terminal.json",ident)
        print(json.dumps(ident,sort_keys=True))
    if ident.get("status")!="PASS":sys.exit(1)

if __name__=="__main__":
    if len(sys.argv) not in (5,6) or (len(sys.argv)==6 and sys.argv[5]!="--build"):
        sys.exit("usage: build_guard.py DONOR WABT_BIN ORIGINAL_GUARD OUT [--build]")
    action(*(Path(p).resolve() for p in sys.argv[1:5]),len(sys.argv)==6)
