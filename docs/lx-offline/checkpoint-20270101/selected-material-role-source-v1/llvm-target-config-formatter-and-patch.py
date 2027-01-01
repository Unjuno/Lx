"""Inactive public LLVM f01e target-config formatter and bounded readback V1.

No actor, download, patch write, subprocess, or main on import.  This module is
only a source candidate. The caller must separately authenticate the complete
same-run raw material tree, derive and inventory the sparse patched tree,
select a real configure-family/process guard and qualify tool paths. This module
never substitutes source-modeled data for actual CMake outputs. Full target
material/action admission remains a later independent gate.
"""
import hashlib,json,os,re,stat,time
from pathlib import Path,PurePosixPath

M=1<<20
LLVM_REF="f01e760c08365426de95f02dc2c2dc670eb47352"
XLA_REF="df971129bd82e381954da0185b534220e21798a4"
SDK_TOOLCHAIN=(1426,"6c99aa92231dbe32c0cba01974e3f4c8814454f13c5bc2dd5a7f5b7439cd5237")
PATCHES=[["third_party/llvm/generated.patch",62575,"52541b80fd07ac12ad869c5fa4d30908366e1569217800bf81c6ba87dcbb3156",63],["third_party/llvm/build.patch",1828,"b0eeee846f1cb2d0cd9028e2d90f10dd23699156748dd8eeceeb5967b1c47074",2],["third_party/llvm/mathextras.patch",394,"923d4fde929d3893ba887002ce5eef27a08ade973f9f0f6524f43c46f76a7d1d",1],["third_party/llvm/toolchains.patch",2477,"79a3d4c219f598ad393be42906f1d6b0419a0a389ead57fc69168b340ad8b919",2],["third_party/llvm/zstd.patch",899,"a664b61f909b30ab4069c61ac9e89d46df32d929c7ffe0ab58e46b39c3f4f0ca",1]]
NEW_FILES=frozenset((
 "llvm/test/CodeGen/ARM/splitkit-remat-regclass-constraint-regression.ll",
 "llvm/test/CodeGen/X86/splitkit-remat-broken-subreg-constraint.mir",
 "llvm/test/Transforms/SLPVectorizer/X86/buildvectors-parent-phi-nodes.ll"))
BUILD="utils/bazel/llvm-project-overlay/llvm/BUILD.bazel"
CONFIG="utils/bazel/llvm-project-overlay/llvm/config.bzl"
EXPECTED_PATCHED={
 BUILD:(152955,"fae26f4c5d01d253b78767a1f5c9348bd0ec1c1f1fc7d8db2df8a2b9b37af9f0"),
 CONFIG:(4596,"fedb80a1c73740ec9d0a6c3fb91de283a8d52d25aede616b0cee0536469442c3")}
TARGETS="AArch64;AMDGPU;ARM;NVPTX;PowerPC;RISCV;SystemZ;X86"
class Hold(Exception):pass
def need(v,c):
    if not v:raise Hold(c)
def pin(b):return (len(b),hashlib.sha256(b).hexdigest())
def tick(d):need(type(d) is int and time.monotonic_ns()<=d,"target-config-deadline")
def st9(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def rel(s):
    need(type(s) is str and 0<len(s)<=1024 and not s.startswith("/") and
         re.fullmatch(r"[A-Za-z0-9_.+@~-]+(?:/[A-Za-z0-9_.+@~-]+)*",s),"target-path")
    p=PurePosixPath(s);need(str(p)==s and all(x not in (".","..") for x in p.parts),"target-path")
    return p
def exact_abs(s):
    need(type(s) is str and s.startswith("/") and str(rel(s[1:]))==s[1:],"target-path")
    return Path(s)
def read_owned(root,relative,cap,d,empty=False,expected=None):
    """For bounded generated regular files only; no symlink traversal."""
    tick(d);root=exact_abs(str(root));p=root.joinpath(*rel(relative).parts)
    need(root.resolve(strict=True)==root and p.resolve(strict=True)==p,"target-file-path")
    a=p.lstat()
    need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and a.st_uid==os.getuid() and
         a.st_gid==os.getgid() and int(not empty)<=a.st_size<=cap,"target-file-cap")
    fd=os.open(p,os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW)
    with os.fdopen(fd,"rb") as f:
        need(st9(a)==st9(os.fstat(f.fileno())),"target-file-stat")
        raw=f.read(cap+1)
        need(len(raw)==a.st_size and st9(a)==st9(os.fstat(f.fileno()))==st9(p.lstat()) and
             p.resolve(strict=True)==p,"target-file-rejoin")
    tick(d)
    if expected is not None:need(pin(raw)==tuple(expected),"target-file-pin")
    return raw,{"pin":list(pin(raw)),"stat9":list(st9(a))}

def parse_patch(raw):
    """Exact authenticated patch syntax only; no fuzz, no command execution."""
    need(type(raw) is bytes and 0<len(raw)<=128*1024 and b"\0" not in raw,"target-patch-shape")
    a=raw.split(b"\n");i=0;out=[];cur=None;pending=None
    hn=re.compile(rb"^@@ -([0-9]+)(?:,([0-9]+))? \+([0-9]+)(?:,([0-9]+))? @@.*$")
    while i<len(a):
        l=a[i];i+=1
        if l==b"Auto generated patch. Do not edit or delete it, even if empty.":
            need(i==1 and not out and pending is None,"target-patch-meta")
        elif l.startswith((b"diff --git a/",b"diff -ruN --strip-trailing-cr a/")):
            head=b"diff --git a/" if l.startswith(b"diff --git a/") else b"diff -ruN --strip-trailing-cr a/"
            q=l[len(head):].split(b" b/");need(len(q)==2 and q[0]==q[1] and pending is None,"target-patch-path")
            pending=q[0].decode("ascii","strict");rel(pending)
        elif l.startswith(b"--- a/"):
            path=l[6:].decode("ascii","strict");rel(path)
            need(pending==path and i<len(a) and a[i]==b"+++ b/"+path.encode("ascii"),"target-patch-path");i+=1;pending=None
            cur={"path":path,"hunks":[]};out.append(cur)
        elif l.startswith(b"@@"):
            m=hn.fullmatch(l);need(cur is not None and m is not None,"target-patch-hunk")
            f,n,t,k=int(m[1]),int(m[2] or b"1"),int(m[3]),int(m[4] or b"1")
            before=[];after=[]
            while len(before)<n or len(after)<k:
                need(i<len(a) and a[i][:1] in (b" ",b"-",b"+"),"target-patch-frame")
                z=a[i];i+=1
                if z[:1] in (b" ",b"-"):before.append(z[1:])
                if z[:1] in (b" ",b"+"):after.append(z[1:])
                need(len(before)<=n and len(after)<=k,"target-patch-frame")
            cur["hunks"].append((f,t,before,after))
        else:
            need(l==b"" or (pending is not None and l.startswith(b"index ")),"target-patch-meta")
    need(pending is None and out and len({x["path"] for x in out})==len(out) and all(x["hunks"] for x in out),"target-patch-roster")
    return out

def exact_hunks(raw,hunks,reverse=False):
    need(type(raw) is bytes and 0<len(raw)<=4*M and raw.endswith(b"\n"),"target-patch-input")
    a=raw.split(b"\n");rows=[]
    for f,t,before,after in (reversed(hunks) if reverse else hunks):
        old,new=(after,before) if reverse else (before,after)
        need(bool(old),"target-patch-new-file")
        matches=[]
        for i,v in enumerate(a):
            if v==old[0] and a[i:i+len(old)]==old:
                matches.append(i)
                need(len(matches)<=1,"target-patch-ambiguous")
        need(len(matches)==1,"target-patch-context")
        j=matches[0];a[j:j+len(old)]=new
        rows.append({"declaredLine":t if reverse else f,"actualLine":j+1,
                     "oldLines":len(old),"newLines":len(new)})
    out=b"\n".join(a);need(0<len(out)<=4*M and out.endswith(b"\n"),"target-patch-output")
    return out,rows

def replay_patches(patch_bytes,read_authenticated_raw):
    """Pure source transform. Caller supplies exact current archive member bytes
    (None only for an authenticated absent leaf). No filesystem write here."""
    need(type(patch_bytes) is dict and set(patch_bytes)=={p[0] for p in PATCHES},"target-patch-roster")
    current={};originals={};reports=[];total=0
    for path,n,digest,count in PATCHES:
        raw=patch_bytes[path];need(pin(raw)==(n,digest),"target-patch-pin")
        fs=parse_patch(raw)
        need(sum(len(x["hunks"]) for x in fs)==count,"target-patch-hunk-count")
        for x in fs:
            name=x["path"];h=x["hunks"]
            if name not in originals:
                q=read_authenticated_raw(name)
                need(q is None or type(q) is bytes and 0<len(q)<=4*M,"target-patch-input")
                originals[name]=q;current[name]=q;total+=0 if q is None else len(q)
                need(total<=16*M and len(originals)<=24,"target-patch-total-cap")
            old=current[name]
            if old is None:
                need(name in NEW_FILES and len(h)==1 and h[0][0]==0 and h[0][1]==1 and
                     h[0][2]==[] and h[0][3],"target-patch-new-file")
                new=b"\n".join(h[0][3])+b"\n"
                rows=[{"declaredLine":0,"actualLine":1,"oldLines":0,"newLines":len(h[0][3])}]
            else:
                need(name not in NEW_FILES,"target-patch-new-file")
                new,rows=exact_hunks(old,h)
                back,_=exact_hunks(new,h,True);need(back==old,"target-patch-reverse")
            current[name]=new
            need(sum(len(v) for v in current.values() if v is not None)<=16*M,"target-patch-total-cap")
            reports.append({"patch":path,"path":name,"oldPin":None if old is None else list(pin(old)),
                            "newPin":list(pin(new)),"hunks":rows})
    need(len(current)==24 and {k for k,v in originals.items() if v is None}==NEW_FILES and
         all(pin(current[k])==v for k,v in EXPECTED_PATCHED.items()),"target-patch-final-roster")
    return current,reports

def sparse_forest_plan(replacements,list_authenticated_children):
    """Pure sparse copy-on-write roster: real ancestors and replacement leaves;
    every other child is a single named symlink to same immutable raw endpoint.
    Stock overlay is a later distinct actor, not this pure plan. The supplied
    directory rosters must be exact authenticated current-source evidence."""
    need(type(replacements) is dict and len(replacements)==24,"target-patch-final-roster")
    desired={tuple(rel(k).parts) for k in replacements}
    dirs={p[:i] for p in desired for i in range(len(p))}
    need(len(dirs)<=128,"target-forest-dir-cap")
    rows=[]
    for d in sorted(dirs,key=lambda x:(len(x),x)):
        name="/".join(d)
        listing=list_authenticated_children(name)
        need(type(listing) is list and len(listing)<=20000 and len(listing)==len(set(listing)),"target-forest-roster")
        for child in listing:need(len(rel(child).parts)==1,"target-forest-path")
        direct={p[len(d)] for p in dirs|desired if len(p)==len(d)+1 and p[:-1]==d}
        actual=set(listing)
        missing=direct-actual
        need(all("/".join(d+(n,)) in NEW_FILES for n in missing),"target-forest-missing")
        for n in sorted(actual|missing):
            p=d+(n,);q="/".join(p)
            kind="real-directory" if p in dirs else ("replacement-file" if p in desired else "exact-raw-symlink")
            rows.append({"path":q,"kind":kind})
            need(len(rows)<=20000,"target-forest-entry-cap")
    need({x["path"] for x in rows if x["kind"]=="replacement-file"}==set(replacements),"target-forest-rejoin")
    return rows

def cmake_plan(job,run_id,material_pin,patched_receipt_pin,tool_receipt_pin):
    """No process or file creation; exact route only. Stock make and all tool
    identities must be independently qualified on this same actual runner."""
    j=exact_abs(job);need(type(run_id) is str and re.fullmatch(r"[0-9]{1,20}",run_id) and
                          j.name=="lx-bazel741-host-"+run_id,"target-run")
    for q in (material_pin,patched_receipt_pin,tool_receipt_pin):
        need(type(q) in (tuple,list) and len(q)==2 and type(q[0]) is int and 0<q[0] and
             type(q[1]) is str and re.fullmatch(r"[0-9a-f]{64}",q[1]),"target-receipt-pin")
    sdk=j/"material/sdk34";src=j/"material/target-derived/llvm-raw-patched/llvm";family=j/"target-config";out=family/"out"
    cmake=j/"material/cmake/bin/cmake";make="/usr/bin/make";py="/usr/local/bin/python3.12"
    opts={
     "CMAKE_BUILD_TYPE":("STRING","Release"),"CMAKE_MAKE_PROGRAM":("FILEPATH",make),
     "CMAKE_TOOLCHAIN_FILE":("FILEPATH",str(sdk/"share/cmake/wasi-sdk-p1.cmake")),
     "CMAKE_SYSROOT":("PATH",str(sdk/"share/wasi-sysroot")),
     "CMAKE_CXX_STANDARD":("STRING","17"),
     "CMAKE_CXX_FLAGS":("STRING","-fwasm-exceptions -mllvm -wasm-use-legacy-eh=false"),
     "CMAKE_EXE_LINKER_FLAGS":("STRING","-fwasm-exceptions -Wl,--fatal-warnings -Wl,--gc-sections"),
     "CMAKE_CXX_STANDARD_LIBRARIES":("STRING","-lunwind"),
     "Python3_EXECUTABLE":("FILEPATH",py),
     "LLVM_ENABLE_PROJECTS":("STRING","mlir"),"LLVM_TARGETS_TO_BUILD":("STRING",TARGETS),
     "LLVM_EXPERIMENTAL_TARGETS_TO_BUILD":("STRING",""),
     "LLVM_HOST_TRIPLE":("STRING","wasm32-wasip1"),"LLVM_DEFAULT_TARGET_TRIPLE":("STRING","wasm32-wasip1"),
     "LLVM_TARGET_ARCH":("STRING","host"),"BUILD_SHARED_LIBS":("BOOL","OFF"),
     "LLVM_ENABLE_THREADS":("BOOL","OFF"),"LLVM_ENABLE_PLUGINS":("BOOL","OFF"),
     "LLVM_ENABLE_PIC":("BOOL","OFF"),"LLVM_ENABLE_EH":("BOOL","ON"),"LLVM_ENABLE_RTTI":("BOOL","ON"),
     "LLVM_ENABLE_ZLIB":("STRING","OFF"),"LLVM_ENABLE_ZSTD":("STRING","OFF"),
     "LLVM_ENABLE_FFI":("BOOL","OFF"),"LLVM_ENABLE_LIBXML2":("STRING","OFF"),
     "LLVM_ENABLE_LIBEDIT":("BOOL","OFF"),"LLVM_ENABLE_LIBPFM":("BOOL","OFF"),
     "LLVM_ENABLE_Z3_SOLVER":("BOOL","OFF"),"LLVM_ENABLE_CURL":("STRING","OFF"),
     "LLVM_ENABLE_HTTPLIB":("STRING","OFF"),"LLVM_INCLUDE_TESTS":("BOOL","OFF"),
     "LLVM_INCLUDE_EXAMPLES":("BOOL","OFF"),"LLVM_INCLUDE_BENCHMARKS":("BOOL","OFF"),
     "LLVM_INCLUDE_DOCS":("BOOL","OFF"),"LLVM_ENABLE_BINDINGS":("BOOL","OFF"),
     "LLVM_INCLUDE_TOOLS":("BOOL","ON"),"LLVM_BUILD_TOOLS":("BOOL","OFF"),
     "LLVM_LIBDIR_SUFFIX":("STRING","")}
    argv=[str(cmake),"-S",str(src),"-B",str(out),"-G","Unix Makefiles"]+[
        "-D"+k+":"+typ+"="+v for k,(typ,v) in opts.items()]
    # No forced UNIX, cache probe result, compiler works, try_compile static-only,
    # emulator, preload script, network or build/install flag.
    return {"schema":"lx-llvm-selected-target-config-v1","job":str(j),"runIdentity":run_id,
            "materialReceiptPin":list(material_pin),"patchedRawReceiptPin":list(patched_receipt_pin),
            "toolReceiptPin":list(tool_receipt_pin),"source":str(src),"familyRoot":str(family),"build":str(out),"cwd":str(family),
            "sdk":str(sdk),"argv":argv,"expectedCacheValues":{k:v for k,(_,v) in opts.items()},
            "requiresActualQualifiedStockMake":True,"requiresSameRunQualifiedCMakeSdkAndPython":True,
            "requiresSeparateSelectedCompatibleFamilyGuard":True,"noActualConfigureByFormatter":True,
            "fullTargetAdmission":False}

def cache_values(raw):
    need(type(raw) is bytes and 0<len(raw)<=4*M and b"\0" not in raw,"target-cache")
    d={}
    for line in raw.decode("utf8","strict").split("\n"):
        if not line or line.startswith(("//","#")):continue
        m=re.fullmatch(r"([^:=\r\n]+):([A-Za-z_]+)=([^\r\n]*)",line)
        need(m is not None and m[1] not in d,"target-cache")
        d[m[1]]=m[3]
    return d

def exact_system(raw):
    need(type(raw) is bytes and len(raw)<=65536,"target-system")
    t=raw.decode("utf8","strict")
    for k,v in (("CMAKE_SYSTEM_NAME","WASI"),("CMAKE_SYSTEM_VERSION","1"),
                ("CMAKE_SYSTEM_PROCESSOR","wasm32"),("CMAKE_CROSSCOMPILING","TRUE")):
        need(re.findall(r"(?m)^set\("+k+r' "([^"\r\n]*)"\)$',t)==[v],"target-system")
    return True

def support_export(raw):
    """Strict data-only projection; never evaluate generated CMake scripts."""
    need(type(raw) is bytes and 0<len(raw)<=8*M and b"\0" not in raw,"target-support-export")
    t=raw.decode("utf8","strict")
    need(len(re.findall(r"(?m)^add_library\(LLVMSupport STATIC IMPORTED\)$",t))==1,"target-support-export")
    sections=re.findall(r"(?ms)^set_target_properties\(LLVMSupport PROPERTIES\n(.*?)^\)$",t)
    need(len(sections)==1,"target-support-export")
    matches=re.findall(r'(?m)^[ \t]+INTERFACE_LINK_LIBRARIES "([A-Za-z0-9_:;$<>+.-]*)"$',sections[0])
    need(len(matches)==1,"target-support-export")
    rawitems=matches[0].split(";");items=[]
    for z in rawitems:
        q=re.fullmatch(r"\$<LINK_ONLY:([A-Za-z0-9_+.-]+)>",z)
        items.append(q[1] if q else z)
    need(items.count("LLVMDemangle")==1 and len(items)==len(set(items)) and
         all(z in ("LLVMDemangle","m","atomic","rt","dl","execinfo") for z in items),"target-support-export")
    # Actual exported interface is evidence, not proof these libraries will
    # link or run. No Linux default, guessed omission, arbitrary path, genexpr,
    # or pthread/compression/host library insertion. Later exact real target
    # capability probe receipts and aquery must bind these options.
    return {"components":["LLVMDemangle"],"observedSystemLinkopts":["-l"+z for z in items if z!="LLVMDemangle"],
            "actualSystemLibrariesLinkableClaim":False}

def read_config_outputs(plan,terminal,deadline,retain_generated_bytes=False):
    """Only after exact returned configured actor known release. Reads the
    genuine generated outputs; this is not a full target-material GO."""
    need(terminal.get("status")=="GO" and type(terminal.get("rootStarts")) is int and terminal.get("rootStarts")==1 and
         type(terminal.get("rootRC")) is int and terminal.get("rootRC")==0 and
         terminal.get("rootDirectOwnedWait") is True and terminal.get("rootPIDFDReady") is True and
         terminal.get("groupEmpty") is True and terminal.get("baselineRestored") is True and
         terminal.get("unknownRelease") is False,"target-config-release")
    need(type(retain_generated_bytes) is bool,"target-config-retain-shape")
    j=exact_abs(plan["job"]);family=j/"target-config";out=exact_abs(plan["build"])
    need(plan.get("familyRoot")==str(family) and plan.get("cwd")==str(family) and out==family/"out","target-config-family-root")
    r={};selected_inputs={}
    def take(name,cap):
        raw,proof=read_owned(out,name,cap,deadline);r[name]=proof;return raw
    c=cache_values(take("CMakeCache.txt",4*M))
    for k,v in plan["expectedCacheValues"].items():need(c.get(k)==v,"target-cache-value")
    need(c.get("CMAKE_HOME_DIRECTORY")==plan["source"] and c.get("CMAKE_GENERATOR")=="Unix Makefiles" and
         c.get("CMAKE_TRY_COMPILE_TARGET_TYPE","EXECUTABLE")=="EXECUTABLE" and
         not c.get("CMAKE_CROSSCOMPILING_EMULATOR"),"target-cache-dialect")
    prefix="CMakeFiles/3.31.10/"
    exact_system(take(prefix+"CMakeSystem.cmake",65536))
    for role in ("C","CXX"):
        raw=take(prefix+"CMakeDetermineCompilerABI_"+role+".bin",4*M)
        need(raw.startswith(b"\0asm\1\0\0\0"),"target-abi-not-wasm-executable")
    for name in ("include/llvm/Config/config.h","include/llvm/Config/llvm-config.h",
                 "include/llvm/Config/abi-breaking.h","tools/mlir/include/mlir/Config/mlir-config.h"):
        raw=take(name,256*1024)
        need(b"\0" not in raw and b"#cmakedefine" not in raw,"target-config-header")
        try:raw.decode("utf8","strict")
        except UnicodeDecodeError:raise Hold("target-config-header-utf8") from None
        if retain_generated_bytes:selected_inputs[name]=raw
    export_path="lib/cmake/llvm/LLVMExports.cmake";raw_export=take(export_path,8*M);exp=support_export(raw_export)
    if retain_generated_bytes:selected_inputs[export_path]=raw_export
    # A bounded pin of the actual configure log is evidence only. Actual
    # typed compile/link probe event parser and full target include/depfile
    # rejoin are separate prerequisites; never turn this pin into a capability.
    take("CMakeFiles/CMakeConfigureLog.yaml",16*M)
    tick(deadline)
    proof={"actualGeneratedHeaderAndExportReadbacks":r,"actualObservedSupportInterface":exp,
            "actualGenuineCMakeKnownReleaseBound":True,
            "actualTargetABIArtifactsWasmHeaderOnly":True,
            "actualCompleteTypedCapabilityLinkProbeRejoin":False,
            "actualSelectedTargetIncludeAndDepfileRejoin":False,
            "actualFullTargetMaterialAdmission":False}
    if retain_generated_bytes:
        need(len(selected_inputs)==5 and all(r[k]["pin"]==list(pin(v)) for k,v in selected_inputs.items()),"target-config-retained-rejoin")
        return proof,selected_inputs  # private same-descriptor bytes; never emit in receipt or log
    return proof
