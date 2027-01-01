"""Inactive stock LLVM overlay projection/readback source.
Provides exact expected stock overlay roster and metadata file bytes. The
stock script actor and its direct release are separately selected and guarded.
No graph-derived path reads, CMake/build/network or actor on import.
"""
import hashlib,json,os,re,stat,time
from pathlib import Path,PurePosixPath
M=1<<20
ENTRY_CAP=20000
PLAN_BYTES=16*M
OVERLAY="utils/bazel/llvm-project-overlay"
SCRIPT="utils/bazel/overlay_directories.py"
SCRIPT_PIN=(3299,"285fbd72d4743ecefa4694ea0d21927461a6cd8c6ae951193f67c4064e74b284")
ROOT_CMAKE_PIN=(60822,"9df806d15f173b42ecac1f37a383495bc3542d7a5e9acfacef7b03efd89c1b67")
VERSION_PIN=(329,"9b66c4b3e2bbba31005384604ba22297496b39cdbb3a9ad2ced81543f1843169")
TARGETS=["AArch64","AMDGPU","ARM","NVPTX","PowerPC","RISCV","SystemZ","X86"]
META_PINS={"vars.bzl":(463,"0b11114d77f30f31ec879b968362815e44d42f911ab954c74453b4b589d29587"),
 "llvm/targets.bzl":(90,"2f7465e742d81294be7100df9ba1d76821fe7bb22ae598278d644b0d23051873"),
 "bolt/targets.bzl":(42,"2269f42f5ce9ccf111c7e41aa0c2b4e7630c943f5fc3ddc3f57572a231d1dd2a")}
class Hold(Exception):pass
def need(c,k):
    if not c:raise Hold(k)
def tick(d):need(type(d) is int and time.monotonic_ns()<=d,"stock-overlay-deadline")
def pin(b):return (len(b),hashlib.sha256(b).hexdigest())
def st9(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def canon(o):return json.dumps(o,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def rel(s,empty=False):
    need(type(s) is str and (empty and s=="" or re.fullmatch(r"[A-Za-z0-9_.+@~-]+(?:/[A-Za-z0-9_.+@~-]+)*",s))
         and len(s.encode("utf8"))<=4096,"stock-overlay-path")
    p=PurePosixPath(s);need((empty and s=="") or str(p)==s and all(v not in (".","..") for v in p.parts),"stock-overlay-path")
    return tuple() if s=="" else p.parts
def join(a,b):return a+"/"+b if a else b
def root(s):
    need(type(s) is str and s.startswith("/"),"stock-overlay-root");rel(s[1:]);return Path(s)
def under(r,p):return r.joinpath(*rel(p,True))

def extract_stock_settings(raw):
    """Source-equivalent exact configure.bzl parser, not a CMake invocation."""
    c={"CMAKE_CXX_STANDARD":None,"LLVM_VERSION_MAJOR":None,"LLVM_VERSION_MINOR":None,
       "LLVM_VERSION_PATCH":None,"LLVM_VERSION_SUFFIX":None}
    for line in raw.decode("utf8","strict").splitlines():
        pre,sep,rest=line.partition("(")
        if not sep or pre.strip().lower()!="set":continue
        kv=rest.strip();i=kv.find(" ")
        if i<0:continue
        k=kv[:i]
        if k=="LLVM_REQUIRED_CXX_STANDARD":k="CMAKE_CXX_STANDARD";c[k]=None
        if k not in c or c[k] is not None:continue
        c[k]=kv[i:].strip().partition(")")[0].partition(" ")[0]
    c["LLVM_VERSION"]="{}.{}.{}".format(c["LLVM_VERSION_MAJOR"],c["LLVM_VERSION_MINOR"],c["LLVM_VERSION_PATCH"])
    c["PACKAGE_VERSION"]="{}.{}.{}{}".format(c["LLVM_VERSION_MAJOR"],c["LLVM_VERSION_MINOR"],c["LLVM_VERSION_PATCH"],c["LLVM_VERSION_SUFFIX"])
    return c
def exact_stock_metadata(llvm_cmake,version_cmake):
    need(pin(llvm_cmake)==ROOT_CMAKE_PIN and pin(version_cmake)==VERSION_PIN,"stock-overlay-source-pin")
    v=extract_stock_settings(llvm_cmake);w=extract_stock_settings(version_cmake)
    v.update({k:z for k,z in w.items() if z is not None})
    need(v=={"CMAKE_CXX_STANDARD":"17","LLVM_VERSION_MAJOR":"21","LLVM_VERSION_MINOR":"0","LLVM_VERSION_PATCH":"0",
            "LLVM_VERSION_SUFFIX":"git","LLVM_VERSION":"21.0.0","PACKAGE_VERSION":"21.0.0git"},"stock-overlay-source-vars")
    fci="# Generated from llvm/CMakeLists.txt\n\n";fcd="\nllvm_vars={\n"
    for k,z in v.items():fci+='{} = "{}"\n'.format(k,z);fcd+='    "{}": "{}",\n'.format(k,z)
    targets="llvm_targets = "+json.dumps(TARGETS,ensure_ascii=True)
    bolt="bolt_targets = "+json.dumps([t for t in TARGETS if t in ("AArch64","X86","RISCV")],ensure_ascii=True)
    files={"vars.bzl":(fci+fcd+"}\n").encode("ascii"),"llvm/targets.bzl":targets.encode("ascii"),"bolt/targets.bzl":bolt.encode("ascii")}
    need(all(pin(files[k])==v for k,v in META_PINS.items()),"stock-overlay-source-vars")
    return files

STOCK_XLA_NAMED={"BUILD.bazel":("third_party/llvm/llvm.BUILD",0),"mlir/run_lit.sh":("third_party/llvm/run_lit.sh",894)}
STOCK_EMPTY=frozenset(("REPO.bazel","WORKSPACE"))
def stock_named_endpoint(path,src,x):
    need(type(x) is dict and set(x)=={"physicalRole","physicalRelative","physicalKind","actualResolvedStat9"} and
         x["physicalRole"] in ("llvm-raw","llvm-raw-patched","xla") and x["physicalKind"] in ("file","hard","dir") and
         type(x["actualResolvedStat9"]) is list and len(x["actualResolvedStat9"])==9,"stock-overlay-endpoint")
    rel(x["physicalRelative"],True)
    if path in STOCK_XLA_NAMED:
        canonical,size=STOCK_XLA_NAMED[path];s=x["actualResolvedStat9"]
        need(src==path and x["physicalRole"]=="xla" and x["physicalRelative"]==canonical and
             x["physicalKind"]=="file" and all(type(v) is int for v in s) and stat.S_ISREG(s[2]) and
             s[3]==1 and not s[2]&0o222 and s[6]==size,"stock-overlay-named-xla")
    else:need(x["physicalRole"]!="xla","stock-overlay-named-xla")
    if path in STOCK_EMPTY:
        s=x["actualResolvedStat9"]
        need(src==path and x["physicalRole"]=="llvm-raw-patched" and x["physicalRelative"]==path and
             x["physicalKind"]=="file" and all(type(v) is int for v in s) and stat.S_ISREG(s[2]) and
             s[3]==1 and not s[2]&0o222 and s[6]==0,"stock-overlay-derived-boundary")
    return x

def stock_overlay_plan(job,run_id,ledger_children,ledger_endpoint,source_bytes):
    """Pure exact stock os.walk/listdir semantics, from sealed role ledgers.
    ledger_children('llvm-raw-patched', logical_dir) returns exact immediate
    logical children (name,kind,physicalKind); endpoint returns known resolved
    {physicalRole,physicalRelative,physicalKind,actualResolvedStat9}. No path
    may be derived from aquery or read as source body by this formatter.
    """
    j=root(job);need(re.fullmatch(r"[0-9]{1,20}",run_id) and j.name=="lx-bazel741-host-"+run_id,"stock-overlay-run")
    patched=j/"material/target-derived/llvm-raw-patched";output=j/"material/target-derived/llvm-project-stock"
    s=source_bytes("llvm-raw-patched",SCRIPT);need(pin(s)==SCRIPT_PIN,"stock-overlay-script-pin")
    metadata=exact_stock_metadata(source_bytes("llvm-raw-patched","llvm/CMakeLists.txt"),
                                  source_bytes("llvm-raw-patched","cmake/Modules/LLVMVersion.cmake"))
    rows={};todo=[""];projection_bytes=0
    def children(p):
        ls=ledger_children("llvm-raw-patched",p)
        need(type(ls) is list and len(ls)<=ENTRY_CAP,"stock-overlay-roster")
        found={}
        for name,kind,physicalKind in ls:
            need(len(rel(name))==1 and name not in found and kind in ("dir","file","hard","sym") and
                 physicalKind in ("dir","file","hard"),"stock-overlay-roster")
            found[name]=(kind,physicalKind)
        return found
    def add(path,kind,src=None):
        nonlocal projection_bytes
        rel(path);need(path not in rows,"stock-overlay-source-collision")
        row={"path":path,"kind":kind}
        if kind=="sym":
            x=stock_named_endpoint(path,src,ledger_endpoint("llvm-raw-patched",src))
            row.update(srcRelative=src,rawLink=str(under(patched,src)),endpoint=x)
        elif kind=="file":row["pin"]=list(pin(metadata[path]))
        else:need(kind=="dir","stock-overlay-path")
        projection_bytes+=len(canon(row));rows[path]=row
        need(len(rows)<=ENTRY_CAP and projection_bytes<=PLAN_BYTES,"stock-overlay-plan-cap")
    while todo:
        q=todo.pop(0)
        # Every physical overlay dir was deliberately made real in sparse stage.
        oc=children(join(OVERLAY,q) if q else OVERLAY)
        dirs={n for n,(k,v) in oc.items() if v=="dir"}
        need(all(oc[n][0]=="dir" for n in dirs),"stock-overlay-dir-symlink")
        if q:add(q,"dir")
        for n in sorted(oc.keys()-dirs):
            add(join(q,n),"sym",join(join(OVERLAY,q) if q else OVERLAY,n))
        sc=children(q)
        # Exact stock code skips dirs only; same-name source/overlay files
        # would cause EEXIST. Never silently override the stock script.
        for n in sorted(sc.keys()-dirs):add(join(q,n),"sym",join(q,n))
        todo.extend(join(q,n) for n in sorted(dirs));need(len(todo)<=ENTRY_CAP,"stock-overlay-dir-cap")
    for name in metadata:
        need(name not in rows and ("/" not in name or rows.get(name.rsplit("/",1)[0],{}).get("kind")=="dir"),
             "stock-overlay-metadata-collision")
        add(name,"file")
    need(all(rows.get(p,{}).get("kind")=="sym" for p in STOCK_EMPTY|set(STOCK_XLA_NAMED)),"stock-overlay-named-boundary-roster")
    # Stock Python source is executed once by separately reviewed trusted
    # descriptor loader so no script reopen/cache. CWD target root, literal
    # args equivalent to stock repository_ctx.execute, no Bazel invocation.
    return {"schema":"lx-stock-llvm-overlay-plan-v1","runIdentity":run_id,"job":str(j),"patchedRaw":str(patched),
            "output":str(output),"stockScriptPin":list(SCRIPT_PIN),"stockScriptRelative":SCRIPT,
            "stockActorArgv":["--src",str(patched),"--overlay",str(under(patched,OVERLAY)),"--target","."],
            "stockActorCwd":str(output),"stockActorTimeoutSeconds":20,
            "expectedRows":[rows[x] for x in sorted(rows)],"metadataText":{k:b.decode("ascii") for k,b in metadata.items()},
            "actualNoStockActorByFormatter":True,"actualFullTargetAdmission":False}

def verify_stock_overlay(plan,terminal,guard,d,write_owned_metadata):
    """Read only actual expected named paths, plus exact physical dir rosters.
    After separate stock actor known release, write only three exact metadata
    files in fresh derived root using caller's bound owned descriptor writer.
    Then seal real dirs and return complete physical rows + explicit aliases.
    Caller must produce exact role ledger/manifest and charge existing caps."""
    need(terminal.get("status")=="GO" and type(terminal.get("rootStarts")) is int and terminal.get("rootStarts")==1 and
         type(terminal.get("rootRC")) is int and terminal.get("rootRC")==0 and
         terminal.get("rootPIDFDReady") is True and terminal.get("rootDirectOwnedWait") is True and
         terminal.get("groupEmpty") is True and terminal.get("baselineRestored") is True and
         terminal.get("unknownRelease") is False,"stock-overlay-release")
    j=root(plan["job"]);out=root(plan["output"]);patched=root(plan["patchedRaw"])
    physical={"llvm-raw":j/"material/llvm-raw","llvm-raw-patched":patched,"xla":j/"material/xla"}
    need(out==j/"material/target-derived/llvm-project-stock" and patched==j/"material/target-derived/llvm-raw-patched" and
         out.resolve(strict=True)==out,"stock-overlay-root")
    expected={x["path"]:x for x in plan["expectedRows"]}
    need(len(expected)==len(plan["expectedRows"])<=ENTRY_CAP and
         all(expected.get(p,{}).get("kind")=="sym" for p in STOCK_EMPTY|set(STOCK_XLA_NAMED)),"stock-overlay-roster")
    byparent={}
    for p,x in expected.items():byparent.setdefault("/".join(rel(p)[:-1]),set()).add(rel(p)[-1])
    def names(q):
        arr=set()
        with os.scandir(q) as it:
            for e in it:
                tick(d);arr.add(e.name);need(len(arr)<=ENTRY_CAP,"stock-overlay-roster")
        return arr
    # First exact stock topology before source-derived metadata write.
    def verify_row(p,x,metadata_present):
        tick(d);q=under(out,p);k=x["kind"]
        if k=="file" and not metadata_present:
            need(not os.path.lexists(q),"stock-overlay-metadata-collision");return None
        a=q.lstat()
        need(a.st_uid==os.getuid() and a.st_gid==os.getgid(),"stock-overlay-owner")
        sig={"stat9":st9(a),"actualResolvedRelative":None,"actualResolvedStat9":None}
        rawlink=target=fp=None;alias=None
        if k=="dir":
            need(stat.S_ISDIR(a.st_mode) and q.resolve(strict=True)==q,"stock-overlay-dir")
            exp=set(byparent.get(p,set()))
            if not metadata_present:exp={n for n in exp if expected[join(p,n)]["kind"]!="file"}
            need(names(q)==exp and st9(q.lstat())==st9(a),"stock-overlay-roster")
        elif k=="sym":
            end=stock_named_endpoint(p,x["srcRelative"],x["endpoint"]);target=end["physicalRelative"];rawlink=x["rawLink"]
            need(rawlink==str(under(patched,x["srcRelative"])),"stock-overlay-alias")
            resolved=under(physical[end["physicalRole"]],target)
            need(stat.S_ISLNK(a.st_mode) and os.readlink(q)==rawlink and
                 q.resolve(strict=True)==resolved and resolved.resolve(strict=True)==resolved and
                 st9(resolved.lstat())==end["actualResolvedStat9"] and st9(q.lstat())==st9(a),"stock-overlay-alias")
            sig.update(actualResolvedRelative=target,actualResolvedStat9=end["actualResolvedStat9"])
            alias={"logicalRole":"llvm-project-stock","logicalRelative":p,"physicalRole":end["physicalRole"],
                   "physicalRelative":target,"aliasKind":"directory-prefix" if end["physicalKind"]=="dir" else "regular-leaf",
                   "rawLink":rawlink,"actualAliasStat9":st9(a),"actualResolvedStat9":end["actualResolvedStat9"]}
        else:
            need(k=="file" and stat.S_ISREG(a.st_mode) and a.st_nlink==1 and q.resolve(strict=True)==q and
                 not a.st_mode&0o222 and a.st_size==x["pin"][0],"stock-overlay-metadata")
            fd=os.open(q,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
            with os.fdopen(fd,"rb") as f:
                need(st9(os.fstat(f.fileno()))==st9(a),"stock-overlay-metadata")
                raw=f.read(a.st_size+1);fp=list(pin(raw))
                need(fp==x["pin"] and st9(a)==st9(os.fstat(f.fileno()))==st9(q.lstat()),"stock-overlay-metadata")
        guard();return {"path":p,"kind":k,"explicit":True,"pin":fp,"rawLink":rawlink,
                        "relativeTarget":target,"physicalIdentity":sig},alias
    for p,x in sorted({"":{"kind":"dir"},**expected}.items()):verify_row(p,x,False)
    need(type(plan["metadataText"]) is dict and set(plan["metadataText"])==set(META_PINS),"stock-overlay-metadata")
    for p,text in sorted(plan["metadataText"].items()):
        need(type(text) is str,"stock-overlay-metadata");raw=text.encode("ascii","strict")
        need(pin(raw)==META_PINS[p] and p in expected and expected[p]["kind"]=="file","stock-overlay-metadata")
        write_owned_metadata(under(out,p),raw,0o400,d,guard)
    for p in sorted([p for p,x in expected.items() if x["kind"]=="dir"],key=lambda q:(-len(rel(q)),q))+[""]:
        q=under(out,p);a=q.lstat();fd=os.open(q,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
        try:
            need(st9(a)==st9(os.fstat(fd)),"stock-overlay-dir-rejoin");os.fchmod(fd,0o500)
            need(st9(os.fstat(fd))==st9(q.lstat()),"stock-overlay-dir-rejoin");os.fsync(fd)
        finally:os.close(fd)
        guard();tick(d)
    rows=[];aliases=[];projection=logical=0
    for p,x in sorted({"":{"kind":"dir"},**expected}.items()):
        row,alias=verify_row(p,x,True);rows.append(row);projection+=len(canon(row))
        if alias is not None:aliases.append(alias);projection+=len(canon(alias))
        if row["kind"]!="dir":logical+=row["physicalIdentity"]["stat9"][6]
        else:need(not row["physicalIdentity"]["stat9"][2]&0o222,"stock-overlay-mode")
        need(projection<=PLAN_BYTES and logical<=16*M,"stock-overlay-cap")
    need(len(rows)==len(expected)+1,"stock-overlay-roster");tick(d);guard()
    return {"actualCompleteStockOverlayPhysicalRows":rows,"actualExplicitCrossRoleAliasRows":aliases,
            "actualStockOverlayRootStat9":st9(out.lstat()),"actualStockDerivedMetadataPins":{k:list(v) for k,v in META_PINS.items()},
            "actualStockOverlayLogicalBytes":logical,"actualNoTargetConfigHeaderOrLinkCapabilityClaim":True,
            "actualFullTargetMaterialAdmission":False}
