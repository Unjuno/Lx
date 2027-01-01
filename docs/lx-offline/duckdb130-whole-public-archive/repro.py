#!/usr/bin/env python3
"""One public locked DuckDB native archive and strict C API link candidate."""
import ast, atexit, ctypes, hashlib, json, os, re, resource, shlex, signal, stat, subprocess, sys, time, types
from pathlib import Path, PurePosixPath

REPO=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
BASE_V6=REPO/"docs/lx-offline/arrow-float16-public-repro/repro.py"
BASE_V6_BLOB="76d558b1f5d85a8abccda009a203c9b10d82d0fb"
BASE=HERE/"monitor-v5.py"
BASE_BLOB="a4326f27d2dad334766ca9581f2cd5739adc69a5"
INVENTORY=HERE/"owned-inventory-v5.py"
INVENTORY_BLOB="f28b9b16199c10b2c0a1a0e1d92264634d11b4da"
PR=REPO/"sites/l1/gpt-sites-runtime/recipes/duckdb"
PUBLIC_BLOBS={
 "source.lock.json":"50e8ad7927be4e10a10fe448fac69f9220a3770e",
 "stage.lock.json":"794eeb2e713680818e69739fc32aaa4e4eb27259",
 "target-candidate.lock.json":"c81e6cecf0824d7e40cecc5673f7552fd4c913e8",
 "stage_source.py":"ea4db4738a8ff850c3034e08dfd1554756f2f7a6",
 "verify_source.py":"00014996677ecc302f026c04038d653c371501b5",
 "target_candidate.py":"c778be3fc9839f56dfb539c5f813a140de622aa8",
}
DUCK_URL="https://files.pythonhosted.org/packages/source/d/duckdb/duckdb-1.3.0.tar.gz"
ROOT="lx-duckdb130-whole-public-archive-v9"
M=1024**2; G=1024**3
ARCHIVE_CAP=2*G; MODULE_CAP=256*M; TOTAL_CAP=6*G
UNIT_CAP=32*M; LOG_CAP=M; PLAN_CAP=16*M
HEAVY_HARD=2*G; HEAVY_ENVELOPE=3*G
NATIVE_HARD=2*G; NATIVE_ENVELOPE=3*G; STDERR_DIAGNOSTIC_CAP=256*1024
BUDGET_NS=19400*10**9
SUPERVISOR_SCAN_NS=2*10**9
CODES=frozenset(("public-blob","regular","lock","root","roster","wrapper","duplicate","variant","source-stat","sdk-stat","plan","role","dep","metadata","command","aggregate","disk","actor-time","actor-failure","actor-log","archive","link","wasm","host-abi","unexpected","inventory-root","inventory-directory","inventory-name","inventory-entry","inventory-unknown-disappearance","inventory-fixed-change","inventory-unstable","inventory-cap","inventory-deadline","inventory-type","inventory-close"))
class Hold(Exception):pass
def need(ok,code):
    if not ok: raise Hold(code if code in CODES else "unexpected")
def enc(x):return (json.dumps(x,sort_keys=True,separators=(",",":"))+"\n").encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def git(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def stamp(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def regular(p):
    s=p.lstat()
    need(p.resolve(strict=True)==p and stat.S_ISREG(s.st_mode) and s.st_nlink>=1,"regular")
    return stamp(s)
def read(p,cap):
    p=Path(p); before=regular(p);need(0<=before[6]<=cap,"regular")
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
    try:
        need(stamp(os.fstat(fd))==before,"regular")
        with os.fdopen(fd,"rb",closefd=False) as f:b=f.read(cap+1)
        need(len(b)==before[6] and stamp(os.fstat(fd))==before==regular(p),"regular")
        return b
    finally:os.close(fd)
def write(p,b):
    p.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    with p.open("xb") as f:f.write(b)
def safe(n):
    need(type(n) is str and n and "\\" not in n and "\0" not in n and
         not n.startswith("/") and all(z not in ("",".","..") for z in n.split("/")) and
         str(PurePosixPath(n))==n,"roster")
    return n
def public(p,h,cap=512*1024):
    b=read(p,cap);need(git(b)==h,"public-blob");return b
def module(p,h):
    b=public(p,h);m=types.ModuleType("lx_public_"+p.stem);m.__file__=str(p)
    exec(compile(b,str(p),"exec"),m.__dict__)
    return m
LAST_BASE=None
INVENTORY_MODULE=None
def inventory_module():
    global INVENTORY_MODULE
    if INVENTORY_MODULE is None:INVENTORY_MODULE=module(INVENTORY,INVENTORY_BLOB)
    return INVENTORY_MODULE
def base():
    global LAST_BASE
    # Exact immutable earlier public donor plus explicitly reviewed derivative.
    public(BASE_V6,BASE_V6_BLOB)
    LAST_BASE=module(BASE,BASE_BLOB)
    return LAST_BASE
def locks():
    for name,h in PUBLIC_BLOBS.items():public(PR/name,h)
    S=json.loads(public(PR/"source.lock.json",PUBLIC_BLOBS["source.lock.json"]))
    T=json.loads(public(PR/"stage.lock.json",PUBLIC_BLOBS["stage.lock.json"]))
    L=json.loads(public(PR/"target-candidate.lock.json",PUBLIC_BLOBS["target-candidate.lock.json"]))
    need(S["schema"]=="lx.duckdb130.source-preflight/v1" and S["archive"]["size"]==11617648 and
         T["sourceListCount"]==420 and T["excludedJemallocCount"]==66 and
         L["target"]=="wasm32-wasip1" and len(L["flags"])==23 and
         len(L["includeDirs"])==47 and L["sourceStageFiles"]==4337,"lock")
    return S,T,L
def roster(native,rows,wrappers,count=354):
    need(isinstance(native,list) and len(native)==len(set(native))==count,"roster")
    listed=set(native);included=set()
    for n in native:
        safe(n)
        need(n.startswith("duckdb_build/") and n in rows and
             PurePosixPath(n).suffix in (".c",".cpp",".cc",".cxx") and
             "jemalloc" not in n,"roster")
        if PurePosixPath(n).name.startswith("ub_"):
            need(n in wrappers,"wrapper")
            names=[]
            for line in wrappers[n].decode("utf8").splitlines():
                if not line.strip() or line.lstrip().startswith("//"):continue
                m=re.fullmatch(r'\s*#include\s+"([^"]+\.(?:c|cpp|cc|cxx))"\s*',line)
                need(m is not None,"wrapper")
                k="duckdb_build/"+safe(m.group(1))
                need(k in rows and k not in listed and k not in included,"duplicate")
                included.add(k);names.append(k)
            need(names,"wrapper")
    return len(included)
def variant_specs(L):
    return [(L["scheduler"]["path"],"scheduler",L["scheduler"]),
            (L["eraVariant"]["role"],"era",L["eraVariant"])]+[
              (x["role"],"common",x) for x in L["commonVariant"]["rows"]]
def variant_bytes(t,kind,old,spec):
    fn={"scheduler":t.corrected_scheduler,"era":t.corrected_era,
        "common":t.corrected_common}[kind]
    new=fn(old,spec)
    need([len(old),sha(old)]==spec["oldPin"] and git(old)==spec["oldGit"] and
         [len(new),sha(new)]==spec["newPin"] and git(new)==spec["newGit"],"variant")
    return new
def role_flags(L,n):
    flags=list(L["flags"])
    if PurePosixPath(n).suffix==".c":
        need(flags.count("-std=c++11")==1,"lock")
        flags.remove("-std=c++11")
    return flags
def verify_root(root,fresh=False):
    need(root.is_absolute() and root==Path(os.path.normpath(str(root))) and root.name==ROOT and
         root.parent.resolve(strict=True)==root.parent and not root.is_symlink(),"root")
    if fresh:need(not root.exists(),"root")
    else:need(root.is_dir() and root.resolve(strict=True)==root,"root")
def prepare(root):
    prepare_start=time.monotonic_ns()
    verify_root(root,True)
    B=base();S,T,L=locks()
    root.mkdir(mode=0o700);(root/"tmp").mkdir(mode=0o700);(root/"input").mkdir(mode=0o700)
    (root/"sdk").mkdir(mode=0o700);(root/"units").mkdir(mode=0o700)
    (root/"control").mkdir(mode=0o700);(root/"out").mkdir(mode=0o700)
    need(len(os.sched_getaffinity(0))>=4 and os.uname().machine=="x86_64","root")
    B.guard(root,True)
    # Source acquisition controller is separate from the 128 MiB native parent.
    resource.setrlimit(resource.RLIMIT_AS,(768*M,768*M))
    inputs,recipe=B.public_inputs()
    need(len(inputs)==2,"lock")
    B.HOSTS=set(B.HOSTS)|{"files.pythonhosted.org"}
    duck=root/"input"/"duckdb.tar.gz";sdkarch=root/"input"/"sdk.tar.gz"
    B.download(DUCK_URL,duck,{"archiveBytes":S["archive"]["size"],"sha256":S["archive"]["sha256"]})
    B.guard(root,True)
    B.download(B.URLS[1],sdkarch,inputs[1])
    # Both exact archives acquired; no network in any later step.
    B.install_policy(False)
    B.guard(root,True)
    st=module(PR/"stage_source.py",PUBLIC_BLOBS["stage_source.py"])
    tc=module(PR/"target_candidate.py",PUBLIC_BLOBS["target_candidate.py"])
    payload=read(duck,16*M)
    stock=root/"stock";stage=st.stage_bytes(payload,S,T,stock)
    tc.stage_receipt(stock,L)
    receipt=read(stock/"stage-receipt.json",2*M)
    need([len(receipt),sha(receipt)]==L["sourceStageReceipt"],"lock")
    stockrows={x["path"]:x for x in stage["files"]}
    roles=stage["roles"];native=roles["listedNativeSources"]
    need(len(stockrows)==4337 and roles["includeDirectories"]==L["includeDirs"] and
         len(roles["pythonBindingSources"])==37 and roles["extensions"]==T["extensions"],"lock")
    build=root/"build";build.mkdir(mode=0o700)
    specs={n:(k,z) for n,k,z in variant_specs(L)}
    need(len(specs)==4 and set(specs)<=set(stockrows),"variant")
    wrappers={};buildrows={};variants=[]
    for n,row in stockrows.items():
        n=safe(n);old=read(stock/n,80*M)
        need([len(old),sha(old)]==[row["bytes"],row["sha256"]] and git(old)==row["gitBlob"],"source-stat")
        if n in specs:
            k,z=specs[n];new=variant_bytes(tc,k,old,z)
            variants.append({"path":n,"old":z["oldPin"],"new":z["newPin"],"oldGit":z["oldGit"],"newGit":z["newGit"]})
        else:new=old
        write(build/n,new)
        buildrows[n]={"pin":[len(new),sha(new)],"stat":regular(build/n)}
        if n in native and PurePosixPath(n).name.startswith("ub_"):wrappers[n]=new
    unity=roster(native,buildrows,wrappers)
    need(len(variants)==4 and not set(native)&set(roles["pythonBindingSources"]),"variant")
    # Independent public link-only root, not the user's original case.
    smoke=read(HERE/"link_root.c",16*1024)
    write(build/"public_link_root.c",smoke)
    buildrows["public_link_root.c"]={"pin":[len(smoke),sha(smoke)],"stat":regular(build/"public_link_root.c")}
    sdkmanifest=B.extract(sdkarch,root/"sdk",B.ROOTS[1],False)
    sdk=root/"sdk"/B.ROOTS[1]
    sdkrows={}
    for n,p in sdkmanifest.items():
        q=sdk/safe(n);sdkrows[n]={"pin":[p["bytes"],p["sha256"]],"stat":regular(q)}
    for n,p in L["sdk"]["anchors"]:need(sdkrows[n]["pin"]==p,"sdk-stat")
    need(sdkrows["bin/clang-23"]["pin"]==[recipe.SDK_COMPILER["bytes"],recipe.SDK_COMPILER["sha256"]],"sdk-stat")
    plan={"native":native,"includes":L["includeDirs"],"flags":L["flags"],
          "buildRows":buildrows,"sdkRows":sdkrows,"sdkRoot":B.ROOTS[1],"variants":variants,
          "unityImplementationCount":unity,"stockStagePin":L["sourceStageReceipt"]}
    raw=enc(plan);need(len(raw)<=PLAN_CAP,"plan")
    pinraw=enc({"bytes":len(raw),"sha256":sha(raw)})
    precharge(root,len(raw)+len(pinraw))
    write(root/"plan.json",raw);write(root/"plan-pin.json",pinraw)
    aggregate(root)
    B.guard(root,True)
    print(json.dumps({"stage":"public-roster","nativeRoles":len(native),"excludedBindings":37,
                      "exactPublicVariants":len(variants),"unityImplementationCount":unity,
                      "sourceStageFiles":len(stockrows),"sdkFiles":len(sdkrows),
                      "planPin":{"bytes":len(raw),"sha256":sha(raw)},"prepareWallNs":time.monotonic_ns()-prepare_start,"nativeStarts":0},sort_keys=True))
def load_plan(root,expected=None):
    verify_root(root)
    p=json.loads(read(root/"plan-pin.json",4096));raw=read(root/"plan.json",PLAN_CAP)
    need(len(raw)==p["bytes"] and sha(raw)==p["sha256"] and (expected is None or expected==p["sha256"]),"plan")
    x=json.loads(raw)
    need(len(x["native"])==len(set(x["native"]))==354 and len(x["variants"])==4 and
         len(x["includes"])==47 and len(x["flags"])==23,"plan")
    return x,p["sha256"]
def rejoin(path,tree,rows):
    q=path.resolve(strict=True)
    need(path.is_relative_to(tree) and q.is_relative_to(tree),"source-stat")
    n=str(q.relative_to(tree));need(n in rows and regular(q)==rows[n]["stat"],"source-stat")
    return rows[n]
def tool(root,P,name):
    sdk=root/"sdk"/P["sdkRoot"];p=sdk/"bin"/name
    row=rejoin(p,sdk,P["sdkRows"])
    return p,p.resolve(strict=True),{"bytes":row["pin"][0],"sha256":row["pin"][1]}
def role_paths(root,P,index):
    need(type(index) is int and 0<=index<=len(P["native"]),"role")
    n=P["native"][index] if index<len(P["native"]) else "public_link_root.c"
    rr=root/"units"/f"{index:04d}"
    return n,root/"build"/n,rr,rr/"out"/f"u{index:04d}.o",rr/"out"/f"u{index:04d}.d"

def driver(root,P,index):
    n,source,rr,obj,dep=role_paths(root,P,index)
    sdk=root/"sdk"/P["sdkRoot"];clang,canonical,_=tool(root,P,"clang-23")
    lang="gcc" if PurePosixPath(n).suffix==".c" else "g++"
    return [str(clang),"--driver-mode="+lang,"--target=wasm32-wasip1",
            "--sysroot="+str(sdk/"share/wasi-sysroot"),*role_flags(P,n),
            *["-I"+str(root/"build"/safe(x)) for x in P["includes"]],
            "-resource-dir",str(sdk/"lib/clang/23"),"-o",str(obj),"-c",str(source),
            "-MD","-MF",str(dep),"-MT",str(obj)]
def option(a,k,v):
    need(a.count(k)==1 and a.index(k)+1<len(a) and a[a.index(k)+1]==str(v),"metadata")
def one_expansion(raw):
    need(len(raw)<=256*1024,"metadata")
    rows=[]
    for line in raw.decode("utf8").splitlines():
        if line.lstrip().startswith('"'):
            a=shlex.split(line,posix=True)
            if a:rows.append(a)
    need(len(rows)==1,"metadata");return rows[0]
def cc1(root,P,index,raw):
    n,source,rr,obj,dep=role_paths(root,P,index)
    clang,canonical,_=tool(root,P,"clang-23")
    a=one_expansion(raw)
    need(10<len(a)<=512 and a[0]==str(clang) and a[1]=="-cc1" and a.count("-cc1")==1 and
         a.count("-emit-obj")==1 and a[-1]==str(source) and all("\0" not in x for x in a),"metadata")
    option(a,"-triple","wasm32-unknown-wasip1");option(a,"-o",obj)
    option(a,"-dependency-file",dep);option(a,"-MT",obj)
    need(not any(x.startswith("@") or x in ("-load","-plugin","-add-plugin","-fplugin","-fpass-plugin",
               "-emit-llvm","-emit-llvm-bc","-S","-E","-fsyntax-only","-fdriver-only") for x in a),"metadata")
    # Exact stock driver flags must survive expansion (user include order and macro list).
    inc=[];defs=[]
    for i,x in enumerate(a):
        if x=="-I":
            need(i+1<len(a),"metadata");inc.append(a[i+1])
        elif x.startswith("-I") and len(x)>2:inc.append(x[2:])
        elif x=="-D":
            need(i+1<len(a),"metadata");defs.append(a[i+1])
        elif x.startswith("-D") and len(x)>2:defs.append(x[2:])
    need(inc==[str(root/"build"/safe(x)) for x in P["includes"]] and
         defs==[x[2:] for x in P["flags"] if x.startswith("-D")],"metadata")
    return a
def deps(root,P,index,raw):
    n,source,rr,obj,dep=role_paths(root,P,index)
    s=raw.decode("utf8").replace("\\\n"," ")
    need("\r" not in s and "\0" not in s and s.count(":")==1,"dep")
    lhs,rhs=s.split(":",1)
    need(shlex.split(lhs)==[str(obj)],"dep")
    names=shlex.split(rhs);need(0<len(names)<=8192 and len(names)==len(set(names)) and str(source) in names,"dep")
    trees=[root/"build",root/"sdk"/P["sdkRoot"]];rows=[P["buildRows"],P["sdkRows"]]
    counts=[0,0]
    for name in names:
        p=Path(name)
        need(p.is_absolute() and p==Path(os.path.normpath(name)),"dep")
        m=[i for i,t in enumerate(trees) if p.is_relative_to(t)]
        need(len(m)==1,"dep");i=m[0]
        rejoin(p,trees[i],rows[i]);counts[i]+=1
    return {"total":len(names),"publicBuild":counts[0],"sdk":counts[1],"exactPrehashedManifestStatRejoin":True}
def base_for(root,P,source,toolname):
    B=base()
    p,canonical,expected=tool(root,P,toolname)
    sdk=root/"sdk"/P["sdkRoot"]
    B.paths=lambda ignored:(source,sdk,canonical)
    B.install_policy(False)
    I=inventory_module()
    inv=None
    def bounded(r,deadline_ns=None):
        nonlocal inv
        try:
            if inv is None:
                inv=I.OwnedInventory(r,{"out":"flat","tmp":"tree"},
                    ("argv.json","metadata.json","native.json","typed.json","metadata-H.json","native-H.json","archive.json"),
                    (),B.MAX_OUTPUT,152,((),),file_cap=B.MAX_FILE,
                    log_cap=getattr(B,"OWNED_LOG_CAP",None),role_limits=True)
            B.need(inv.root==r,"inventory-root")
            return inv.snapshot(time.monotonic_ns()+B.MAX_GAP if deadline_ns is None else deadline_ns)
        except I.InventoryHold as e:raise B.Hold(e.args[0])
    def close_inventory():
        if inv is not None:
            try:inv.close()
            except I.InventoryHold:
                # Fixed local H row makes an otherwise successful controller
                # stdout invalid, rather than claiming release/acceptance.
                try:print(json.dumps({"status":"HOLD","code":"inventory-close"}),flush=True)
                finally:os._exit(2)
    B.output_cap=bounded
    B.owned_inventory_metrics=lambda:inv.metrics() if inv is not None else None
    atexit.register(close_inventory)
    return B,p,expected
def native_compile_profile(B):
    # Distinct public whole-roster compile profile, same reviewed heavy
    # envelope. Metadata stays V6 384MiB; no reserve/monitor/guard change.
    need(B.PROTECTED==5*G and NATIVE_HARD==HEAVY_HARD and NATIVE_ENVELOPE==HEAVY_ENVELOPE,"role")
    B.HARD=NATIVE_HARD;B.ENVELOPE=NATIVE_ENVELOPE
    B.INTERNAL=B.PROTECTED+B.ENVELOPE;B.FRESH=B.INTERNAL+16*M
def public_role_path(n):
    need(isinstance(n,str) and len(n.encode())<=1024 and safe(n)==n and
         (n=="public_link_root.c" or (n.startswith("duckdb_build/") and
          PurePosixPath(n).suffix in (".c",".cpp",".cc",".cxx"))),"role")
    return n
STDERR_CLASSES=frozenset(("llvm-allocation-diagnostic","cxx-bad-alloc-diagnostic",
                         "assertion-diagnostic","source-error-diagnostic",
                         "compiler-crash-diagnostic"))
def classify_native_stderr(raw):
    need(isinstance(raw,bytes) and len(raw)<=STDERR_DIAGNOSTIC_CAP,"role")
    labels=set()
    for line in raw.splitlines():
        # Fixed bounded pattern observations only, not derived cause or text.
        ln=re.sub(rb"\x1b\[[0-9;]*m",b"",line)
        if re.match(rb"^LLVM ERROR: (out of memory|allocation failed)(?:$|[.!: ])",ln):
            labels.add("llvm-allocation-diagnostic")
        if (ln.startswith(b"terminate called after throwing an instance of 'std::bad_alloc'") or
            ln.startswith(b"libc++abi: terminating due to uncaught exception of type std::bad_alloc") or
            re.match(rb"^\s{0,16}what\(\):\s*std::bad_alloc(?:$|[ :])",ln)):
            labels.add("cxx-bad-alloc-diagnostic")
        if len(ln)<=8192 and re.match(rb"^[^\r\n]{1,4096}: Assertion .+ failed\.$",ln):
            labels.add("assertion-diagnostic")
        if len(ln)<=8192 and (re.match(rb"^.+:\d{1,10}:\d{1,10}: (?:fatal )?error:",ln) or
                              ln.startswith((b"error:",b"fatal error:"))):
            labels.add("source-error-diagnostic")
        if ln.startswith((b"PLEASE submit a bug report",b"Stack dump:")):
            labels.add("compiler-crash-diagnostic")
    return sorted(labels)
H_NUMERIC_FIELDS=("peakRSS","peakVSZ","initialAvailable","minObservedAvailableIncludingInitial",
                  "postAvailable","firstDirectWaitRC","maxGapNs","maxAcquisitionNs",
                  "maxPollWaitNs","maxWakeLatenessNs","childObservedWallNs")
def bounded_h_numbers(h):
    out={}
    for key in H_NUMERIC_FIELDS:
        if key not in h:continue
        v=h[key]
        if v is None or (type(v) is int and ((-255<=v<=255) if key=="firstDirectWaitRC" else 0<=v<2**63)):
            out[key]=v
    return out
def known_native_release(h):
    return (isinstance(h,dict) and h.get("stage")=="native" and h.get("status")=="HOLD" and
            h.get("selectedStartAttempted") is True and h.get("parentReceivedPopen") is True and
            h.get("directOwnedWaitKnown") is True and h.get("pidfdReadyObserved") is True and
            "cleanupFailure" in h and h["cleanupFailure"] is None and type(h.get("releaseRC")) is int and -255<=h["releaseRC"]<=255)
def native_failure_record(P,index,rr):
    # Read only the exact existing public selected H control and selected
    # stderr after proven owned release. Nothing is exported except fixed
    # labels, actual bounded size/hash, and public roster identity.
    role=public_role_path(P["native"][index] if index<len(P["native"]) else "public_link_root.c")
    ans={"stage":"native-diagnostic","status":"HOLD","selectedIndex":index,
         "selectedPublicRole":role,"stderrInspectionStatus":"unavailable",
         "stderrBytes":None,"stderrSHA256":None,"stderrPatternClasses":[],
         "actualAbortCauseProved":False}
    try:
        h=json.loads(read(rr/"native-H.json",64*1024))
        if not known_native_release(h):
            ans["stderrInspectionStatus"]="release-unconfirmed";return ans
        ans.update(bounded_h_numbers(h))
        q=rr/"out"/"native.stderr"
        before=regular(q);ans["stderrBytes"]=before[6]
        if before[6]>STDERR_DIAGNOSTIC_CAP:
            ans["stderrInspectionStatus"]="over-bound-not-read";return ans
        data=read(q,STDERR_DIAGNOSTIC_CAP)
        need(regular(q)==before and len(data)==before[6],"role")
        ans["stderrSHA256"]=sha(data)
        ans["stderrPatternClasses"]=classify_native_stderr(data)
        ans["stderrInspectionStatus"]="classified" if ans["stderrPatternClasses"] else "no-known-pattern"
    except Exception:
        ans["stderrInspectionStatus"]="unavailable"
        ans["stderrSHA256"]=None;ans["stderrPatternClasses"]=[]
    return ans
def unit(root,expected,index,stage):
    P,d=load_plan(root,expected)
    n,source,rr,obj,dep=role_paths(root,P,index)
    need(rr.is_dir() and rr.resolve(strict=True)==rr and stage in ("probe","compile"),"role")
    rejoin(source,root/"build",P["buildRows"])
    B,p,pin=base_for(root,P,source,"clang-23")
    if stage=="compile":native_compile_profile(B)
    B.guard(rr,True)
    anchor=B.pinned_compiler_anchor(rr,pin)
    need(not obj.exists() and not dep.exists(),"role")
    if stage=="probe":
        telemetry=B.run_once(rr,driver(root,P,index)+["-###"],"metadata",anchor)
        a=cc1(root,P,index,B.read_small(rr/"out"/"metadata.stderr",256*1024))
        need(not obj.exists() and not dep.exists(),"role")
        telemetry["sampledOwnedInventoryThroughRunOnce"]=B.owned_inventory_metrics()
        B.save_output(rr,"argv.json",a);B.save_output(rr,"metadata.json",telemetry)
        print(json.dumps({"stage":"metadata","index":index,"argc":len(a),"telemetry":telemetry,"nativeStarts":0},sort_keys=True))
    else:
        a=cc1(root,P,index,B.read_small(rr/"out"/"metadata.stderr",256*1024))
        need(B.load(rr/"argv.json")==a and B.load(rr/"metadata.json")["starts"]==1,"metadata")
        try:telemetry=B.run_once(rr,a,"native",anchor)
        except Exception:
            print(json.dumps(native_failure_record(P,index,rr),sort_keys=True),flush=True)
            raise
        need(obj.is_file() and dep.is_file(),"role")
        depSummary=deps(root,P,index,B.read_small(dep,256*1024))
        objPin=B.file_pin(obj,16*M)
        need(objPin["bytes"]>8,"role")
        fd=os.open(obj,os.O_RDONLY|os.O_NOFOLLOW)
        try:need(os.pread(fd,8,0)==b"\0asm\1\0\0\0","role")
        finally:os.close(fd)
        telemetry["sampledOwnedInventoryThroughRunOnce"]=B.owned_inventory_metrics()
        B.save_output(rr,"native.json",{"telemetry":telemetry,"object":objPin,"objectStat9":regular(obj),"dependencies":depSummary})
        B.guard(rr,False);B.output_cap(rr)
        print(json.dumps({"stage":"native","index":index,"object":objPin,"dependencies":depSummary,"telemetry":telemetry},sort_keys=True))
def global_owned_inventory(root,tracked=()):
    I=inventory_module()
    return I.OwnedInventory(root,{"units":"tree","control":"flat","archive":"tree","link":"tree",
                                 "tmp":"tree","out":"flat"},("plan.json","plan-pin.json"),
        ("input","stock","build","sdk"),TOTAL_CAP,12000,tracked)
def inventory_snapshot(inv,deadline):
    I=inventory_module()
    try:return inv.snapshot(deadline)
    except I.InventoryHold as e:raise Hold(e.args[0])
def aggregate(root):
    # No selected child is writing during standalone reservation/post checks.
    # Live controller uses one retained active inventory below.
    I=inventory_module()
    try:
        with global_owned_inventory(root) as inv:
            return inv.snapshot(time.monotonic_ns()+SUPERVISOR_SCAN_NS)
    except I.InventoryHold as e:raise Hold(e.args[0])
def active_inventory_paths(label):
    if re.fullmatch(r"[0-9]{4}-(metadata|native)",label):
        group=("units",label[:4])
    elif label=="archive":group=("archive",)
    elif label in ("link-metadata","strict-link"):group=("link",)
    else:raise Hold("inventory-root")
    return (group,("control",label+".stdout"),("control",label+".stderr"))
def precharge(root,n):
    need(type(n) is int and n>=0 and aggregate(root)+n<=TOTAL_CAP,"aggregate")
    v=os.statvfs(root)
    need(v.f_bavail*v.f_frsize>=n+2*G,"disk")
def start_clock():
    return time.monotonic_ns()
def stage_reservation(groupcap):
    need(groupcap in (UNIT_CAP,ARCHIVE_CAP+32*M,MODULE_CAP+32*M),"aggregate")
    return groupcap+2*LOG_CAP
def bounded_exit_settlement(h):
    x=h.get("exitSettlementObservation")
    keys={"method","priorValidSamples","incompleteAttemptIndex","attemptStartOffsetNs","deadlineOffsetNs",
          "pollStartOffsetNs","pollEndOffsetNs","pollTimeoutNs","pollAttempted","returnedWithinDeadline",
          "eventShape","pollReturn","sameSelectedFdEvent","eventMask","errnoCode"}
    if type(x) is not dict or set(x)!=keys or x["method"]!="ppoll-ns":return None
    n=x["priorValidSamples"];a=x["incompleteAttemptIndex"]
    if not (type(n) is int and 1<=n<=6000 and type(a) is int and a==n+1):return None
    def number(v):return type(v) is int and 0<=v<2**63
    def nullable(v):return v is None or number(v)
    if not (number(x["attemptStartOffsetNs"]) and number(x["deadlineOffsetNs"]) and
            all(nullable(x[k]) for k in ("pollStartOffsetNs","pollEndOffsetNs","pollTimeoutNs")) and
            type(x["pollAttempted"]) is bool and type(x["sameSelectedFdEvent"]) is bool and
            (x["returnedWithinDeadline"] is None or type(x["returnedWithinDeadline"]) is bool) and
            (x["pollReturn"] is None or type(x["pollReturn"]) is int and x["pollReturn"] in (-1,0,1)) and
            (x["eventMask"] is None or type(x["eventMask"]) is int and 0<=x["eventMask"]<=65535) and
            (x["errnoCode"] is None or type(x["errnoCode"]) is int and x["errnoCode"] in (1,2,3,4,5,9,11,12,13,16,22,24,28,38,110))):return None
    shape=x["eventShape"];st=x["pollStartOffsetNs"];en=x["pollEndOffsetNs"];tn=x["pollTimeoutNs"]
    rc=x["pollReturn"];mask=x["eventMask"];same=x["sameSelectedFdEvent"]
    if not x["pollAttempted"]:
        if shape!="not-started" or any(x[k] is not None for k in ("pollEndOffsetNs","pollTimeoutNs","returnedWithinDeadline","pollReturn","eventMask","errnoCode")) or same:return None
    else:
        if st is None or tn is None or not 0<=tn<=100000000 or tn!=x["deadlineOffsetNs"]-st:return None
        if shape=="not-returned":
            if en is not None or any(x[k] is not None for k in ("returnedWithinDeadline","pollReturn","eventMask","errnoCode")) or same:return None
        else:
            if en is None or x["returnedWithinDeadline"] is not (st<=en<=x["deadlineOffsetNs"]):return None
            if shape=="exact-pollin":
                if not (rc==1 and same and mask==1 and x["errnoCode"] is None):return None
            elif shape=="empty":
                if not (rc==0 and not same and mask is None and x["errnoCode"] is None):return None
            elif shape=="wrong-fd":
                if not (rc==1 and not same and mask is None):return None
            elif shape=="other-mask":
                if not (rc==1 and same and mask is not None and mask!=1):return None
            elif shape=="syscall-error":
                if rc!=-1:return None
            elif shape!="invalid-shape":return None
    return {k:x[k] for k in sorted(keys)}

def bounded_failure_rows(records,role,index):
    safe=[]
    for x in records:
        if x.get("status")!="HOLD":continue
        if x.get("stage")=="native-diagnostic":
            if (role is None or x.get("selectedPublicRole")!=role or
                type(x.get("selectedIndex")) is not int or x["selectedIndex"]!=index):
                continue
            s=x.get("stderrInspectionStatus");n=x.get("stderrBytes")
            d=x.get("stderrSHA256");labels=x.get("stderrPatternClasses")
            if not (s in ("unavailable","release-unconfirmed","over-bound-not-read","classified","no-known-pattern") and
                    (n is None or type(n) is int and 0<=n<2**63) and
                    (d is None or isinstance(d,str) and re.fullmatch(r"[0-9a-f]{64}",d)) and
                    isinstance(labels,list) and all(isinstance(v,str) for v in labels) and len(labels)==len(set(labels))<=len(STDERR_CLASSES) and
                    set(labels)<=STDERR_CLASSES and x.get("actualAbortCauseProved") is False):
                continue
            if s in ("classified","no-known-pattern"):
                if d is None or n is None or n>STDERR_DIAGNOSTIC_CAP or (s=="classified")!=bool(labels):continue
            elif d is not None or labels:continue
            safe.append({"stage":"native-diagnostic","selectedIndex":index,"selectedPublicRole":role,
                         "stderrInspectionStatus":s,"stderrBytes":n,"stderrSHA256":d,
                         "stderrPatternClasses":labels,"actualAbortCauseProved":False,
                         **bounded_h_numbers(x)})
        else:
            safe.append({k:x[k] for k in ("code","stage","selectedStageMarkerPresent","originalFailure",
                    "secondaryFailure","cleanupFailure","validSamples","sampleAttempts","waitObservations",
                    "directOwnedWaitKnown","pidfdReadyObserved","releaseRC","exitTransition") if k in x})
            safe[-1].update(bounded_h_numbers(x))
            settlement=bounded_exit_settlement(x)
            if settlement is not None:safe[-1]["exitSettlementObservation"]=settlement
    return safe
def run_stage(root,argv,label,seconds,begin,groupcap,role=None,index=None):
    if role is not None:
        public_role_path(role);need(type(index) is int and 0<=index<=354,"role")
    # One combined reservation against one current aggregate, not two
    # independently passing charges measured against the same old sum.
    precharge(root,stage_reservation(groupcap))
    control=root/"control"
    out=control/(label+".stdout");err=control/(label+".stderr")
    parent=os.getpid();proc=None
    def pdeath():
        libc=ctypes.CDLL(None,use_errno=True)
        if libc.prctl(1,signal.SIGTERM,0,0,0)!=0 or os.getppid()!=parent:
            raise OSError("parent-death")
        # Limit the Python controller's own two log descriptors, while the
        # exact V6 child policy can raise its soft limit to its reviewed cap.
        resource.setrlimit(resource.RLIMIT_FSIZE,(LOG_CAP,HEAVY_HARD))
    env={"PATH":"/usr/bin:/bin","LANG":"C","LC_ALL":"C","TZ":"UTC","HOME":str(root),"TMPDIR":str(root/"tmp")}
    deadline=min(begin+BUDGET_NS,time.monotonic_ns()+seconds*10**9)
    rc=None;supervisor_failure=None;controller_wait_known=False
    live=None;live_metrics=None;logstats=None;I=inventory_module()
    with out.open("xb") as fo,err.open("xb") as fe:
        try:
            # Freeze completed groups before Popen, retain only the selected
            # role and controller logs for all live observations.
            live=global_owned_inventory(root,active_inventory_paths(label))
            inventory_snapshot(live,min(deadline,time.monotonic_ns()+SUPERVISOR_SCAN_NS))
            proc=subprocess.Popen(argv,cwd=root,env=env,stdin=subprocess.DEVNULL,
                                  stdout=fo,stderr=fe,close_fds=True,start_new_session=True,preexec_fn=pdeath)
            while True:
                need(time.monotonic_ns()<=deadline and os.fstat(fo.fileno()).st_size<=LOG_CAP and
                     os.fstat(fe.fileno()).st_size<=LOG_CAP,"actor-time")
                inventory_snapshot(live,min(deadline,time.monotonic_ns()+SUPERVISOR_SCAN_NS))
                try:
                    rc=proc.wait(timeout=0.1)
                    controller_wait_known=proc.returncode is not None
                    break
                except subprocess.TimeoutExpired:continue
            need(time.monotonic_ns()<=deadline and os.fstat(fo.fileno()).st_size<=LOG_CAP and
                 os.fstat(fe.fileno()).st_size<=LOG_CAP,"actor-time")
            inventory_snapshot(live,min(deadline,time.monotonic_ns()+SUPERVISOR_SCAN_NS))
            logstats=(stamp(os.fstat(fo.fileno())),stamp(os.fstat(fe.fileno())))
            need(regular(out)==logstats[0] and regular(err)==logstats[1],"actor-log")
        except Exception as e:
            supervisor_failure=e.args[0] if isinstance(e,(Hold,I.InventoryHold)) and len(e.args)==1 and e.args[0] in CODES else "unexpected"
        finally:
            if proc is not None and not controller_wait_known:
                try:
                    if proc.poll() is None:
                        proc.terminate()
                        try:rc=proc.wait(timeout=5)
                        except subprocess.TimeoutExpired:
                            proc.kill();rc=proc.wait(timeout=5)
                    else:rc=proc.returncode
                    controller_wait_known=proc.returncode is not None
                except Exception:
                    controller_wait_known=False
                    if supervisor_failure is None:supervisor_failure="actor-failure"
            if live is not None:
                live_metrics=live.metrics()
                try:live.close()
                except I.InventoryHold:
                    if supervisor_failure is None:supervisor_failure="inventory-close"
    if supervisor_failure is not None:
        # The supervised Python controller is not its compiler/LLD child.
        # Its wait or parent-death policy alone cannot prove descendant release.
        print(json.dumps({"stage":"batch-supervisory-HOLD","selected":label,
            "code":supervisor_failure,"controllerPopenObserved":proc is not None,
            "controllerDirectOwnedWaitKnown":controller_wait_known,"controllerRC":rc,
            "selectedDescendantReleaseKnown":False,"noFurtherActor":True,
            "selectedPublicRole":role,"selectedIndex":index,"sampledGlobalInventory":live_metrics},sort_keys=True))
        raise Hold(supervisor_failure)
    need(controller_wait_known,"actor-failure")
    # Actor stdout contains only reviewed compact public stage rows. Do not print raw logs.
    records=[]
    need(logstats is not None and regular(out)==logstats[0] and regular(err)==logstats[1],"actor-log")
    for ln in read(out,LOG_CAP).decode("utf8").splitlines():
        x=json.loads(ln);need(isinstance(x,dict),"actor-log");records.append(x)
    need(regular(out)==logstats[0] and regular(err)==logstats[1],"actor-log")
    aggregate(root)
    if rc!=0:
        # Only fixed fields, never exception messages or raw compiler stdout/stderr.
        safe=bounded_failure_rows(records,role,index)
        print(json.dumps({"stage":"batch-actor-HOLD","selected":label,"rc":rc,"record":safe,
                          "selectedPublicRole":role,"selectedIndex":index,"sampledGlobalInventory":live_metrics},sort_keys=True))
        raise Hold("actor-failure")
    need(len(records)==1,"actor-log")
    records[0]["sampledGlobalInventory"]=live_metrics
    return records[0]
def ordered_objects(root,P):
    return [role_paths(root,P,i)[3] for i in range(len(P["native"]))]
def heavy_base(root,P,name,rr,cap):
    B,p,expected=base_for(root,P,None,name)
    B.HARD=HEAVY_HARD;B.ENVELOPE=HEAVY_ENVELOPE
    B.INTERNAL=B.PROTECTED+B.ENVELOPE;B.FRESH=B.INTERNAL+16*M
    B.MAX_FILE=cap;B.MAX_OUTPUT=cap+32*M
    B.OWNED_LOG_CAP=16*M
    return B,p,expected
def verify_ar_bytes(f,expected):
    # Streaming regular GNU ar member identity. Unique generated basenames <=16.
    h=hashlib.sha256();total=0
    def take(n):
        nonlocal total
        b=f.read(n);need(len(b)==n,"archive");h.update(b);total+=n;return b
    need(take(8)==b"!<arch>\n","archive")
    found=[];index=0;indexedOffsets=set();memberOffsets=set();symbolCount=0
    while True:
        memberOffset=total;header=f.read(60)
        if not header:break
        need(len(header)==60 and header[58:]==b"\x60\n","archive");h.update(header);total+=60
        name=header[:16].decode("ascii").rstrip()
        count=int(header[48:58].decode("ascii").strip())
        need(0<=count<=ARCHIVE_CAP and total+count<=ARCHIVE_CAP,"archive")
        idx=name in ("/","/SYM64/")
        if idx:
            index+=1;need(index==1 and not found and 0<count<=32*M,"archive")
            raw=take(count);width=8 if name=="/SYM64/" else 4
            need(len(raw)>=width,"archive");symbolCount=int.from_bytes(raw[:width],"big")
            end=width*(symbolCount+1);need(0<symbolCount<=1000000 and end<=len(raw),"archive")
            indexedOffsets={int.from_bytes(raw[i:i+width],"big") for i in range(width,end,width)}
            names=raw[end:]
            if names.endswith(b"\0\0") and names.count(b"\0")==symbolCount+1:names=names[:-1]
            need(names.endswith(b"\0") and b"\0\0" not in names and names.count(b"\0")==symbolCount,"archive")
            if count%2:need(take(1)==b"\n","archive")
            continue
        else:
            memberOffsets.add(memberOffset)
            need(name.endswith("/") and len(found)<len(expected),"archive")
            row=expected[len(found)];need(name[:-1]==row["name"] and count==row["pin"]["bytes"],"archive")
        mh=hashlib.sha256();left=count
        while left:
            b=take(min(left,65536));mh.update(b);left-=len(b)
        if not idx:
            need(mh.hexdigest()==row["pin"]["sha256"],"archive");found.append(name[:-1])
        if count%2:need(take(1)==b"\n","archive")
    need(index==1 and len(found)==len(expected) and indexedOffsets<=memberOffsets,"archive")
    return {"bytes":total,"sha256":h.hexdigest(),"memberCount":len(found),"indexCount":index,"indexedSymbolCount":symbolCount,"exactOrderedMemberBodyPins":True}
def verify_archive(path,expected):
    before=regular(path);need(before[6]<=ARCHIVE_CAP,"archive")
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
    try:
        need(stamp(os.fstat(fd))==before,"archive")
        with os.fdopen(fd,"rb",closefd=False) as f:r=verify_ar_bytes(f,expected)
        need(r["bytes"]==before[6] and before==stamp(os.fstat(fd))==regular(path),"archive")
        return r
    finally:os.close(fd)
def archive_actor(root,expected):
    P,d=load_plan(root,expected);rr=root/"archive"
    objs=ordered_objects(root,P)
    rows=[]
    for q in objs:
        record=json.loads(read(q.parent.parent/"native.json",256*1024))
        need(regular(q)==record["objectStat9"] and record["telemetry"]["rc"]==0,"archive")
        rows.append({"name":q.name,"pin":record["object"]})
    need(len(rows)==354 and len({x["name"] for x in rows})==354 and
         sum(x["pin"]["bytes"] for x in rows)<ARCHIVE_CAP-32*M,"archive")
    B,p,pin=heavy_base(root,P,"llvm-ar",rr,ARCHIVE_CAP)
    anchor=B.pinned_compiler_anchor(rr,pin);out=rr/"out"/"libduckdb.a"
    need(not out.exists(),"archive")
    B.guard(rr,True)
    telemetry=B.run_once(rr,[str(p),"rcsD",str(out),*[str(x) for x in objs]],"archive",anchor)
    res=verify_archive(out,rows);B.guard(rr,False);B.output_cap(rr)
    telemetry["sampledOwnedInventoryThroughRunOnce"]=B.owned_inventory_metrics()
    res["telemetry"]=telemetry
    res["currentStat9"]=regular(out)
    raw=enc(res)
    B.output_precharge(B.output_cap(rr),len(raw))
    precharge(root,len(raw))
    write(rr/"archive.json",raw)
    B.output_cap(rr);aggregate(root)
    print(json.dumps({"stage":"archive","archive":res},sort_keys=True))

def link_driver(root,P):
    sdk=root/"sdk"/P["sdkRoot"];clang,_,_=tool(root,P,"clang-23")
    smoke=role_paths(root,P,len(P["native"]))[3]
    lib=root/"archive"/"out"/"libduckdb.a"
    out=root/"link"/"out"/"linked.wasm"
    return [str(clang),"--driver-mode=g++","--target=wasm32-wasip1","--sysroot="+str(sdk/"share/wasi-sysroot"),
            "--no-default-config","-resource-dir",str(sdk/"lib/clang/23"),
            "-fexceptions","-fwasm-exceptions","-mllvm","-wasm-use-legacy-eh=false","-mllvm","-wasm-enable-sjlj",
            "-Wl,--gc-sections","-Wl,--fatal-warnings","-Wl,--unresolved-symbols=report-all","-Wl,--threads=1",
            str(smoke),str(lib),"-o",str(out)]
# This is a conservative, reviewed grammar for a public WASIp1 command
# link. No previous private LLD argv or guessed driver output is authority.
# The actual new stock -### expansion must match it or HOLD.
SDK_CRT_NAMES=frozenset(("crt1.o","crt1-command.o"))
SDK_ARCHIVE_NAMES=frozenset(("libc.a","libc++.a","libc++abi.a","libunwind.a","libm.a",
    "libclang_rt.builtins-wasm32.a","libwasi-emulated-mman.a","libwasi-emulated-signal.a",
    "libwasi-emulated-process-clocks.a","libwasi-emulated-getpid.a"))
LLD_REQUIRED=frozenset(("--gc-sections","--fatal-warnings","--unresolved-symbols=report-all","--threads=1"))
LLD_OPTIONAL=frozenset(("--stack-first","--export-dynamic","--no-demangle","--entry=_start",
    "--export=_start","--export-if-defined=__wasm_call_ctors"))
def sdk_library_dir(q,sdk):
    need(q.is_absolute() and q==Path(os.path.normpath(str(q))) and
         q.resolve(strict=True)==q and q.is_relative_to(sdk) and q.is_dir(),"link")
    # Only the SDK's WASI sysroot libraries and compiler runtime directory.
    rel=q.relative_to(sdk).parts
    need(len(rel)>=3 and (rel[:3]==("share","wasi-sysroot","lib") or
         rel[:4]==("lib","clang","23","lib")),"link")
    return q
def sdk_link_member(q,sdk,P,names):
    need(q.name in names and q.is_absolute() and q==Path(os.path.normpath(str(q))),"link")
    need(sdk_library_dir(q.parent,sdk)==q.parent,"link")
    return rejoin(q,sdk,P["sdkRows"])
def linker_argv(root,P,raw):
    a=one_expansion(raw)
    sdk=root/"sdk"/P["sdkRoot"];ld,canonical,_=tool(root,P,"wasm-ld")
    smoke=role_paths(root,P,len(P["native"]))[3];lib=root/"archive"/"out"/"libduckdb.a"
    out=root/"link"/"out"/"linked.wasm"
    need(5<len(a)<=512 and Path(a[0]).is_absolute() and
         Path(a[0]).resolve(strict=True)==canonical and Path(a[0]) in (ld,canonical),"link")
    # First parse the entire command, recording only reviewed absolute SDK
    # search directories. Unknown operands or options never fall through.
    seen=set();dirs=[];operands=[];libraries=[];whole=False;machine=0
    i=1
    while i<len(a):
        x=a[i];need("\0" not in x and bool(x),"link")
        if x in LLD_REQUIRED or x in LLD_OPTIONAL:
            need(x not in seen,"link");seen.add(x);i+=1;continue
        if x=="-m":
            need(machine==0 and i+1<len(a) and a[i+1]=="wasm32","link")
            machine=1;i+=2;continue
        if x=="-o":
            need(x not in seen and i+1<len(a) and a[i+1]==str(out),"link")
            seen.add(x);i+=2;continue
        if x=="-L" or x.startswith("-L"):
            if x=="-L":
                need(i+1<len(a),"link");d=a[i+1];i+=2
            else:d=x[2:];i+=1
            q=sdk_library_dir(Path(d),sdk)
            need(q not in dirs,"link");dirs.append(q);continue
        if x=="--whole-archive":
            need(not whole,"link");whole=True;i+=1;continue
        if x=="--no-whole-archive":
            need(whole,"link");whole=False;i+=1;continue
        if x.startswith("-l") and len(x)>2:
            name=x[2:]
            name=name[1:] if name.startswith(":") else "lib"+name+".a"
            need(name in SDK_ARCHIVE_NAMES,"link")
            libraries.append((name,whole));i+=1;continue
        q=Path(x)
        need(q.is_absolute() and q==Path(os.path.normpath(x)),"link")
        if q in (smoke,lib):
            need(x==str(q) and not whole,"link")
            operands.append(q)
        else:
            if q.name in SDK_CRT_NAMES:need(not whole,"link")
            sdk_link_member(q,sdk,P,SDK_CRT_NAMES|SDK_ARCHIVE_NAMES)
            operands.append(q)
        i+=1
    need(not whole and seen>=LLD_REQUIRED|{"-o"} and machine==1 and
         operands.count(smoke)==1 and operands.count(lib)==1 and
         operands.index(smoke)<operands.index(lib) and
         sum(q.name in SDK_CRT_NAMES for q in operands)==1,"link")
    # Resolve every -l against the authentic SDK-only search directories.
    # Require a unique pinned archive; ambiguity or default search unknown is H.
    for name,_ in libraries:
        choices=[d/name for d in dirs if os.path.lexists(d/name)]
        need(len(choices)==1,"link")
        sdk_link_member(choices[0],sdk,P,SDK_ARCHIVE_NAMES)
    return a
def link_inputs(root,P,archive_sha,smoke_sha):
    lib=root/"archive"/"out"/"libduckdb.a";smoke=role_paths(root,P,len(P["native"]))[3]
    ar=json.loads(read(root/"archive"/"archive.json",256*1024))
    sr=json.loads(read(smoke.parent.parent/"native.json",256*1024))
    need(ar["sha256"]==archive_sha and ar["memberCount"]==354 and regular(lib)==ar["currentStat9"] and
         sr["object"]["sha256"]==smoke_sha and regular(smoke)==sr["objectStat9"],"link")
def link_probe(root,expected,archive_sha,smoke_sha):
    P,d=load_plan(root,expected);rr=root/"link"
    link_inputs(root,P,archive_sha,smoke_sha)
    B,p,pin=base_for(root,P,None,"clang-23")
    anchor=B.pinned_compiler_anchor(rr,pin)
    B.guard(rr,True)
    telemetry=B.run_once(rr,link_driver(root,P)+["-###"],"metadata",anchor)
    a=linker_argv(root,P,B.read_small(rr/"out"/"metadata.stderr",256*1024))
    need(not (rr/"out"/"linked.wasm").exists(),"link")
    telemetry["sampledOwnedInventoryThroughRunOnce"]=B.owned_inventory_metrics()
    B.save_output(rr,"argv.json",a);B.save_output(rr,"metadata.json",telemetry)
    print(json.dumps({"stage":"link-metadata","argc":len(a),"telemetry":telemetry},sort_keys=True))

class R:
    def __init__(self,b):self.b=b;self.i=0
    def take(self,n):need(0<=n and self.i+n<=len(self.b),"wasm");x=self.b[self.i:self.i+n];self.i+=n;return x
    def byte(self):return self.take(1)[0]
    def u(self):
        x=0
        for i in range(5):
            b=self.byte();x|=(b&127)<<(7*i)
            if not b&128:need(x<=0xffffffff,"wasm");return x
        raise Hold("wasm")
    def name(self,cap=65536):
        n=self.u();need(n<=cap,"wasm");return self.take(n).decode("utf8")
    def end(self):need(self.i==len(self.b),"wasm")
def stream_u(f):
    x=0
    for i in range(5):
        b=f.read(1);need(len(b)==1,"wasm");z=b[0];x|=(z&127)<<(7*i)
        if not z&128:need(x<=0xffffffff,"wasm");return x
    raise Hold("wasm")
def inspect_sections(f,size):
    need(f.read(8)==b"\0asm\1\0\0\0","wasm")
    sections={};custom=[];standard=8
    while f.tell()<size:
        begin=f.tell();h=f.read(1);need(len(h)==1,"wasm");k=h[0]
        n=stream_u(f);p=f.tell();need(0<=k<=13 and p+n<=size,"wasm")
        if k:
            need(k not in sections,"wasm");sections[k]=(p,n);standard+=p+n-begin
        else:custom.append((p,n))
        f.seek(p+n)
    need(f.tell()==size and all(k in sections for k in (1,3,7,10)),"wasm")
    return sections,custom,standard
def wasm_types(raw):
    r=R(raw);n=r.u();need(n<=100000,"wasm");out=[]
    for _ in range(n):
        need(r.byte()==0x60,"wasm")
        a=r.u();need(a<=256,"wasm");params=list(r.take(a))
        b=r.u();need(b<=64,"wasm");results=list(r.take(b))
        need(all(v in (0x7f,0x7e,0x7d,0x7c,0x7b,0x70,0x6f) for v in params+results),"wasm")
        out.append([params,results])
    r.end();return out
def wasm_imports(raw,types):
    r=R(raw);n=r.u();need(n<=512,"host-abi");rows=[]
    for _ in range(n):
        mod,name=r.name(1024),r.name(1024);k=r.byte()
        need(mod=="wasi_snapshot_preview1" and k==0,"host-abi")
        i=r.u();need(i<len(types),"wasm")
        rows.append({"module":mod,"name":name,"kind":"function","typeIndex":i,"wire":types[i]})
    r.end();return rows
def wasm_functions(raw,types):
    r=R(raw);n=r.u();need(n<=1000000,"wasm")
    out=[r.u() for _ in range(n)];r.end();need(all(x<len(types) for x in out),"wasm");return out
def wasm_exports(raw,types,allfunctions):
    r=R(raw);n=r.u();need(n<=512,"host-abi");rows=[]
    for _ in range(n):
        name=r.name(2048);k=r.byte();ix=r.u();need(k<=4,"wasm")
        row={"name":name,"kind":k,"index":ix}
        if k==0:
            need(ix<len(allfunctions),"wasm");row["wire"]=types[allfunctions[ix]]
        rows.append(row)
    r.end()
    need(any(x["name"]=="_start" and x["kind"]==0 for x in rows),"host-abi")
    return rows
def wasm_names(raw):
    r=R(raw)
    if r.name(1024)!="name":return None
    found=False;count=0;ctor=False;bad=0
    while r.i<len(r.b):
        k=r.byte();n=r.u();sub=R(r.take(n))
        if k==1:
            need(not found,"wasm");found=True;count=sub.u();need(count<=1000000,"wasm")
            for _ in range(count):
                sub.u();name=sub.name(2*M)
                if name.startswith("undefined:"):bad+=1
                if name=="__wasm_call_ctors":ctor=True
            sub.end()
    return (count,ctor,bad) if found else None
def inspect_module(B,path):
    before=regular(path);need(8<before[6]<=MODULE_CAP,"wasm")
    pin=B.file_pin(path,MODULE_CAP)
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
    try:
        need(stamp(os.fstat(fd))==before,"wasm")
        with os.fdopen(fd,"rb",closefd=False) as f:
            sections,custom,standard=inspect_sections(f,before[6])
            def section(k,cap=8*M):
                p,n=sections[k];need(n<=cap,"wasm");f.seek(p);b=f.read(n);need(len(b)==n,"wasm");return b
            types=wasm_types(section(1));imports=wasm_imports(section(2,2*M),types) if 2 in sections else []
            funcs=wasm_functions(section(3),types)
            exports=wasm_exports(section(7,2*M),types,[x["typeIndex"] for x in imports]+funcs)
            f.seek(sections[10][0]);need(stream_u(f)==len(funcs) and f.tell()<=sections[10][0]+sections[10][1],"wasm")
            start=None
            if 8 in sections:
                r=R(section(8,16));start=r.u();r.end();need(start<len(imports)+len(funcs),"wasm")
            names=[]
            for p,n in custom:
                # Read only bounded custom metadata, not CODE/DATA bodies again.
                f.seek(p);size=stream_u(f);need(size<=1024 and f.tell()+size<=p+n,"wasm")
                label=f.read(size)
                if label==b"name":
                    need(n<=24*M,"wasm");f.seek(p);names.append(wasm_names(f.read(n)))
            need(len(names)==1 and names[0] is not None and names[0][2]==0,"host-abi")
            result={"rawPin":pin,"standardBytesIncludingHeaders":standard,"codePayloadBytes":sections[10][1],
                    "dataPayloadBytes":sections.get(11,(0,0))[1],"customSectionCount":len(custom),
                    "functionTypes":len(types),"definedFunctions":len(funcs),"actualHostImports":imports,
                    "actualExports":exports,"startSectionFunctionIndex":start,
                    "namedFunctions":names[0][0],"namedCtorFunctionPresent":names[0][1],
                    "namedUndefinedFunctionStubs":names[0][2],"strictLinkOnly":True,"guestStarts":0}
        need(before==stamp(os.fstat(fd))==regular(path),"wasm")
        return result
    finally:os.close(fd)
def link_actor(root,expected,archive_sha,smoke_sha):
    P,d=load_plan(root,expected);rr=root/"link"
    link_inputs(root,P,archive_sha,smoke_sha)
    B,p,pin=heavy_base(root,P,"wasm-ld",rr,MODULE_CAP)
    anchor=B.pinned_compiler_anchor(rr,pin)
    a=linker_argv(root,P,B.read_small(rr/"out"/"metadata.stderr",256*1024))
    need(B.load(rr/"argv.json")==a and B.load(rr/"metadata.json")["starts"]==1,"link")
    B.guard(rr,True)
    telemetry=B.run_once(rr,a,"link",anchor)
    details=inspect_module(B,rr/"out"/"linked.wasm");B.guard(rr,False);B.output_cap(rr)
    telemetry["sampledOwnedInventoryThroughPost"]=B.owned_inventory_metrics()
    print(json.dumps({"stage":"strict-link","module":details,"telemetry":telemetry,"formal":False},sort_keys=True))
def batch(root):
    P,d=load_plan(root);B=base()
    B.guard(root,True);B.install_policy(False)
    resource.setrlimit(resource.RLIMIT_AS,(128*M,HEAVY_HARD))
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    signal.signal(signal.SIGTERM,lambda sig,frame:(_ for _ in ()).throw(Hold("actor-time")))
    begin=start_clock();completed=0;peak=0;vsz=0;mint=None;objects=0
    cmd=[sys.executable,"-IB",str(Path(__file__).resolve())]
    for i in range(len(P["native"])+1):
        n,src,rr,obj,dep=role_paths(root,P,i)
        rr.mkdir(mode=0o700);(rr/"out").mkdir(mode=0o700);(rr/"tmp").mkdir(mode=0o700)
        m=run_stage(root,cmd+["unit",str(root),d,str(i),"probe"],f"{i:04d}-metadata",150,begin,UNIT_CAP,n,i)
        need(m["stage"]=="metadata" and m["index"]==i and m["nativeStarts"]==0 and m["telemetry"]["rc"]==0,"metadata")
        r=run_stage(root,cmd+["unit",str(root),d,str(i),"compile"],f"{i:04d}-native",150,begin,UNIT_CAP,n,i)
        need(r["stage"]=="native" and r["index"]==i and r["telemetry"]["rc"]==0 and r["telemetry"]["starts"]==1,"role")
        t=r["telemetry"];peak=max(peak,t["peakRSS"]);vsz=max(vsz,t["peakVSZ"])
        actual_min=t["initialAvailable"]-t["maxDecline"]
        mint=min(t["postAvailable"],actual_min) if mint is None else min(mint,t["postAvailable"],actual_min)
        completed+=1;objects+=r["object"]["bytes"]
        print(json.dumps({"stage":"unit-complete","index":i,"stockNative":i<len(P["native"]),
                          "selectedPublicRole":public_role_path(n),"nativeHardBytes":NATIVE_HARD,"nativeEnvelopeBytes":NATIVE_ENVELOPE,
                          "object":r["object"],"dependencyCounts":r["dependencies"],"childWallNs":t["childObservedWallNs"],
                          "peakRSS":t["peakRSS"],"peakVSZ":t["peakVSZ"],"samples":t["samples"],
                          "sampledOwnedInventory":t["sampledOwnedInventoryThroughRunOnce"],
                          "sampledGlobalInventory":r["sampledGlobalInventory"]},sort_keys=True),flush=True)
    need(completed==355,"roster")
    rr=root/"archive"
    rr.mkdir(mode=0o700);(rr/"out").mkdir(mode=0o700);(rr/"tmp").mkdir(mode=0o700)
    ar=run_stage(root,cmd+["archive",str(root),d],"archive",150,begin,ARCHIVE_CAP+32*M)
    need(ar["stage"]=="archive" and ar["archive"]["memberCount"]==354 and ar["archive"]["indexCount"]==1,"archive")
    print(json.dumps(ar,sort_keys=True),flush=True)
    rr=root/"link"
    rr.mkdir(mode=0o700);(rr/"out").mkdir(mode=0o700);(rr/"tmp").mkdir(mode=0o700)
    archive_sha=ar["archive"]["sha256"];smoke_sha=r["object"]["sha256"]
    lm=run_stage(root,cmd+["link-probe",str(root),d,archive_sha,smoke_sha],"link-metadata",150,begin,UNIT_CAP)
    need(lm["stage"]=="link-metadata" and lm["telemetry"]["rc"]==0,"link")
    lr=run_stage(root,cmd+["link",str(root),d,archive_sha,smoke_sha],"strict-link",150,begin,MODULE_CAP+32*M)
    need(lr["stage"]=="strict-link" and lr["telemetry"]["rc"]==0,"link")
    print(json.dumps(lr,sort_keys=True),flush=True)
    print(json.dumps({"stage":"public-archive-closure","stockNativeRoles":354,"publicLinkRoot":1,
                      "acceptedNativeStarts":completed,"stockMetadataStarts":completed+1,
                      "unitObjectBytes":objects,"unitPeakRSS":peak,"unitPeakVSZ":vsz,
                      "unitMinObservedAvailable":mint,"aggregateOwnedBytes":aggregate(root),
                      "wallNs":time.monotonic_ns()-begin,"completeStrictNativeLink":True,
                      "guestStarts":0,"privateProfileEquivalent":False,"capacityFitClaim":False},sort_keys=True))

def selftest():
    import io
    S,T,L=locks()
    B=base()
    B.selftest()
    positives=negative=0
    def ok(test):
        nonlocal positives
        need(test,"lock");positives+=1
    def bad(fn):
        nonlocal negative
        try:fn()
        except (Hold,ValueError,UnicodeError,KeyError,FileNotFoundError):negative+=1
        else:raise Hold("lock")
    rows={"duckdb_build/ub_src.cpp":{},"duckdb_build/src/a.cpp":{},"duckdb_build/b.c":{}}
    native=["duckdb_build/ub_src.cpp","duckdb_build/b.c"]
    wrappers={"duckdb_build/ub_src.cpp":b'#include "src/a.cpp"\n'}
    ok(roster(native,rows,wrappers,2)==1)
    bad(lambda:roster([native[0],native[0]],rows,wrappers,2))
    bad(lambda:roster([*native,"duckdb_build/src/a.cpp"],rows,wrappers,3))
    bad(lambda:roster(native,rows,{native[0]:b'#include "../src/a.cpp"\n'},2))
    bad(lambda:roster(native,rows,{native[0]:b'not a wrapper\n'},2))
    ok(role_flags(L,"x.cpp")==L["flags"] and len(role_flags(L,"x.c"))==22 and "-std=c++11" not in role_flags(L,"x.c"))
    ok(len(variant_specs(L))==4)
    ok(one_expansion(b'"clang" "-cc1"\n')==["clang","-cc1"])
    bad(lambda:one_expansion(b'"clang" "-cc1"\n"clang" "-cc1"\n'))
    bad(lambda:safe("../unsafe"))
    def arhead(name,n):
        return (name.ljust(16)+"0".ljust(12)+"0".ljust(6)+"0".ljust(6)+"644".ljust(8)+str(n).ljust(10)).encode()+b"\x60\n"
    body=b"abc";sym=(1).to_bytes(4,"big")+(78).to_bytes(4,"big")+b"x\0"
    ar=b"!<arch>\n"+arhead("/",len(sym))+sym+arhead("u0000.o/",len(body))+body+b"\n"
    ex=[{"name":"u0000.o","pin":{"bytes":len(body),"sha256":sha(body)}}]
    rr=verify_ar_bytes(io.BytesIO(ar),ex)
    ok(rr["memberCount"]==1 and rr["indexedSymbolCount"]==1 and rr["sha256"]==sha(ar))
    bad(lambda:verify_ar_bytes(io.BytesIO(ar),[{"name":"u0000.o","pin":{"bytes":3,"sha256":"0"*64}}]))
    bad(lambda:verify_ar_bytes(io.BytesIO(ar.replace((78).to_bytes(4,"big"),(77).to_bytes(4,"big"),1)),ex))
    # Fabricated public wasm ABI metadata, no execution.
    types=wasm_types(b"\x01\x60\x00\x00")
    ok(types==[[[],[]]])
    ok(wasm_functions(b"\x01\x00",types)==[0])
    exraw=b"\x01\x06_start\x00\x00"
    ok(wasm_exports(exraw,types,[0])[0]["wire"]==[[],[]])
    bad(lambda:wasm_exports(b"\x01\x01x\x00\x00",types,[0]))
    imp=b"\x01\x16wasi_snapshot_preview1\x03foo\x00\x00"
    ok(wasm_imports(imp,types)[0]["module"]=="wasi_snapshot_preview1")
    bad(lambda:wasm_imports(b"\x01\x03env\x03foo\x00\x00",types))
    names=b"\x04name\x01\x09\x01\x00\x06_start"
    ok(wasm_names(names)==(1,False,0))
    # Independent command/dep/link parser synthetics, never executing a tool.
    from unittest.mock import patch
    fict=Path("/public-source-only-fixture")
    fake_tool=Path(__file__).resolve(strict=True)
    fp={"native":["duckdb_build/x.cpp"],"includes":["duckdb_build/include"],"flags":["-DTEST=1"],"sdkRoot":"sdk",
        "buildRows":{"duckdb_build/x.cpp":{},"duckdb_build/h.hpp":{}},
        "sdkRows":{"header.hpp":{}}}
    _,sr,dr,obj,depf=role_paths(fict,fp,0)
    mk=lambda arr:" ".join(json.dumps(x) for x in arr).encode()+b"\n"
    line=[str(fake_tool),"-cc1","-triple","wasm32-unknown-wasip1","-emit-obj",
          "-o",str(obj),"-dependency-file",str(depf),"-MT",str(obj),
          "-I",str(fict/"build"/"duckdb_build/include"),"-D","TEST=1",str(sr)]
    with patch(__name__+".tool",return_value=(fake_tool,fake_tool,{})):
        ok(cc1(fict,fp,0,mk(line))==line)
        bad(lambda:cc1(fict,fp,0,mk(line[:-1]+["-load",str(sr)])))
        bad(lambda:cc1(fict,fp,0,mk([x if x!="TEST=1" else "OTHER=1" for x in line])))
        smoke=role_paths(fict,fp,1)[3];lib=fict/"archive"/"out"/"libduckdb.a";module=fict/"link"/"out"/"linked.wasm"
        sdk=fict/"sdk"/"sdk";ldir=sdk/"share"/"wasi-sysroot"/"lib"/"wasm32-wasip1"
        crt=ldir/"crt1-command.o";clib=ldir/"libc.a"
        args=[str(fake_tool),"-m","wasm32","--gc-sections","--fatal-warnings","--threads=1",
              "--unresolved-symbols=report-all",str(crt),str(smoke),str(lib),"-L"+str(ldir),"-lc","-o",str(module)]
        def fake_libdir(q,s):
            need(q==ldir and s==sdk,"link");return q
        def fake_member(q,s,P,names):
            need(q in (crt,clib) and q.name in names and s==sdk,"link");return {}
        with patch(__name__+".sdk_library_dir",side_effect=fake_libdir), \
             patch(__name__+".sdk_link_member",side_effect=fake_member), \
             patch("os.path.lexists",side_effect=lambda q:q==clib):
            ok(linker_argv(fict,fp,mk(args))==args)
            direct=args[:-3]+[str(clib)]+args[-2:]
            ok(linker_argv(fict,fp,mk(direct))==direct)
            for extra in ("--allow-undefined","other.o","../other.o","--script=other.ld","--noinhibit-exec",
                          "-Tother.ld","@other.rsp","--unresolved-symbols=ignore-all","--no-entry",
                          "-lunknown","-L/other","--unknown",str(ldir/"unexpected.o"),
                          str(fict/"unselected"/"libc.a")):
                bad(lambda extra=extra:linker_argv(fict,fp,mk(args+[extra])))
            bad(lambda:linker_argv(fict,fp,mk(args[:9]+["--whole-archive"]+args[9:])))
            bad(lambda:linker_argv(fict,fp,mk([x for x in args if x!=str(crt)])))
            bad(lambda:linker_argv(fict,fp,mk([x if x!="wasm32" else "wasm64" for x in args])))
            bad(lambda:linker_argv(fict,fp,mk(args+["-o",str(module)])))
            with patch("os.path.lexists",return_value=False):
                bad(lambda:linker_argv(fict,fp,mk(args)))
    # Descriptor inventory synthetics use only small newly owned files.
    # Reproduce the exact old 6GiB arithmetic counterexample via a mocked
    # bound fstat size on one tiny regular file; no large allocation.
    from types import SimpleNamespace
    import tempfile
    inventory_tests=inventory_module().selftest()
    need(inventory_tests["actualActorStarts"]==0 and inventory_tests["syntheticDescriptorIdentityAndBoundedRejoin"] and
         inventory_tests["continuousKernelQuotaClaim"] is False,"lock")
    # Independent V5 atexit counterexample: diagnostic write failure must
    # not admit a controller that previously emitted one success record.
    # Exercise the actual registered callback without exiting this process.
    for close_fails,print_fails in ((False,False),(True,False),(True,True)):
        callbacks=[];calls=[]
        class FakeInventory:
            def __init__(self,r,*a,**kw):self.root=r
            def snapshot(self,due):return 0
            def close(self):
                calls.append("close")
                if close_fails:raise inventory_module().InventoryHold("inventory-close")
        actual_inventory=inventory_module()
        fake_inventory_module=SimpleNamespace(OwnedInventory=FakeInventory,InventoryHold=actual_inventory.InventoryHold)
        fake_base=SimpleNamespace(install_policy=lambda value:None,need=need,Hold=Hold,
             MAX_OUTPUT=UNIT_CAP,MAX_FILE=16*M,MAX_GAP=100000000)
        def fatal_exit(rc):calls.append(("exit",rc));raise SystemExit(rc)
        def fixed_print(*args,**kw):
            calls.append(("print",args,kw))
            if print_fails:raise OSError("synthetic-stdout")
        with patch(__name__+".base",return_value=fake_base),patch(__name__+".tool",return_value=(fake_tool,fake_tool,{})), \
             patch(__name__+".inventory_module",return_value=fake_inventory_module), \
             patch("atexit.register",side_effect=lambda fn:callbacks.append(fn)), \
             patch("os._exit",side_effect=fatal_exit),patch("builtins.print",side_effect=fixed_print):
            Btest,_,_=base_for(fict,fp,None,"synthetic")
            ok(Btest.output_cap(fict,100)==0 and len(callbacks)==1)
            if close_fails:
                try:callbacks[0]()
                except SystemExit as e:ok(e.code==2)
                else:raise Hold("lock")
                ok(calls==["close",("print",(json.dumps({"status":"HOLD","code":"inventory-close"}),),{"flush":True}),("exit",2)])
            else:
                callbacks[0]();ok(calls==["close"])
    with tempfile.TemporaryDirectory(prefix="public-aggregate-boundary-") as td:
        froot=Path(td)
        for name in ("units","tmp","out","input"): (froot/name).mkdir()
        big=froot/"units"/"u0000.o";big.write_bytes(b"x")
        for name in ("plan.json","plan-pin.json","tmp/unaccounted","out/unaccounted","input/source"):
            (froot/name).write_bytes(b"x")
        exact_inode=big.stat().st_ino
        oldf=os.fstat;fake_size=TOTAL_CAP-1
        def bounded_fake_fstat(fd):
            s=oldf(fd)
            if s.st_ino!=exact_inode:return s
            return SimpleNamespace(st_dev=s.st_dev,st_ino=s.st_ino,st_mode=s.st_mode,st_uid=s.st_uid,
                  st_gid=s.st_gid,st_nlink=s.st_nlink,st_size=fake_size,
                  st_mtime_ns=s.st_mtime_ns,st_ctime_ns=s.st_ctime_ns)
        with patch("os.fstat",side_effect=bounded_fake_fstat):
            bad(lambda:aggregate(froot))
            fake_size=TOTAL_CAP-4
            ok(aggregate(froot)==TOTAL_CAP)
            fake_size=0
            ok(aggregate(froot)==4)
    for groupcap in (ARCHIVE_CAP+32*M,MODULE_CAP+32*M):
        with patch(__name__+".aggregate",return_value=TOTAL_CAP-groupcap):
            bad(lambda groupcap=groupcap:precharge(fict,stage_reservation(groupcap)))
        with patch(__name__+".aggregate",return_value=TOTAL_CAP-stage_reservation(groupcap)), \
             patch("os.statvfs",return_value=SimpleNamespace(f_bavail=TOTAL_CAP,f_frsize=1)):
            precharge(fict,stage_reservation(groupcap));ok(True)
    ok(stage_reservation(UNIT_CAP)==UNIT_CAP+2*LOG_CAP)
    seen=[]
    def fake_rejoin(path,tree,rows):
        need(str(path.relative_to(tree)) in rows,"dep");seen.append(path)
    dh=fict/"build"/"duckdb_build/h.hpp";sh=fict/"sdk"/"sdk"/"header.hpp"
    with patch(__name__+".rejoin",side_effect=fake_rejoin):
        ok(deps(fict,fp,0,(str(obj)+": "+str(sr)+" "+str(dh)+" "+str(sh)).encode())["total"]==3 and len(seen)==3)
        bad(lambda:deps(fict,fp,0,(str(obj)+": "+str(sr)+" "+str(sr)).encode()))
        bad(lambda:deps(fict,fp,0,(str(obj)+": "+str(sr)+" "+"/unselected/other.h").encode()))
    # V3 profile uses the existing reviewed heavy native envelope, not the
    # heavy output profile or any weaker reserve/monitor configuration.
    mock_profile=SimpleNamespace(PROTECTED=5*G,HARD=384*M,ENVELOPE=896*M,
         INTERNAL=5*G+896*M,FRESH=5*G+912*M,MAX_FILE=16*M,MAX_OUTPUT=UNIT_CAP,
         MAX_GAP=100000000,MAX_ROWS=6000,PARENT=128*M)
    native_compile_profile(mock_profile)
    ok((mock_profile.HARD,mock_profile.ENVELOPE,mock_profile.INTERNAL,mock_profile.FRESH)==
       (2*G,3*G,8*G,8*G+16*M))
    ok((mock_profile.PROTECTED,mock_profile.MAX_FILE,mock_profile.MAX_OUTPUT,
        mock_profile.MAX_GAP,mock_profile.MAX_ROWS,mock_profile.PARENT)==
       (5*G,16*M,32*M,100000000,6000,128*M))
    invalid_profile=SimpleNamespace(PROTECTED=4*G)
    bad(lambda:native_compile_profile(invalid_profile))
    for raw,label in ((b"LLVM ERROR: out of memory\n","llvm-allocation-diagnostic"),
        (b"terminate called after throwing an instance of 'std::bad_alloc'\n","cxx-bad-alloc-diagnostic"),
        (b"libc++abi: terminating due to uncaught exception of type std::bad_alloc\n","cxx-bad-alloc-diagnostic"),
        (b"clang: foo.cpp: Assertion 'x' failed.\n","assertion-diagnostic"),
        (b"\x1b[31mfoo.cpp:12:4: fatal error: x\x1b[0m\n","source-error-diagnostic"),
        (b"Stack dump:\n","compiler-crash-diagnostic")):
        ok(classify_native_stderr(raw)==[label])
    ok(classify_native_stderr(b"unknown abort\n")==[])
    ok(classify_native_stderr(b'printf("LLVM ERROR: out of memory")\n')==[])
    ok(classify_native_stderr(b"LLVM ERROR: out of memory\nStack dump:\n")==
       ["compiler-crash-diagnostic","llvm-allocation-diagnostic"])
    bad(lambda:classify_native_stderr(b"a"*(STDERR_DIAGNOSTIC_CAP+1)))
    h={"stage":"native","status":"HOLD","selectedStartAttempted":True,"parentReceivedPopen":True,
        "directOwnedWaitKnown":True,"pidfdReadyObserved":True,"cleanupFailure":None,"releaseRC":-6,
        "peakRSS":33554432,"peakVSZ":67108864,"initialAvailable":1234567890,
        "postAvailable":None,"maxGapNs":1234,"firstDirectWaitRC":-6,
        "unexpectedRaw":"private-synthetic-not-emitted"}
    ok(known_native_release(h))
    for hbad in ({**h,"directOwnedWaitKnown":False},{**h,"pidfdReadyObserved":False},
                 {**h,"cleanupFailure":{"code":"unknown"}},{k:v for k,v in h.items() if k!="cleanupFailure"},
                 {**h,"releaseRC":True}):
        ok(not known_native_release(hbad))
    rootrr=fict/"units"/"0000";hf=rootrr/"native-H.json";sf=rootrr/"out"/"native.stderr"
    emitted=b"LLVM ERROR: out of memory\n";reads=[]
    def diag_read(path,cap):
        reads.append(path)
        return enc(h) if path==hf else emitted
    def diag_stat(path):return [1,2,3,4,5,6,len(emitted),7,8]
    with patch(__name__+".read",side_effect=diag_read),patch(__name__+".regular",side_effect=diag_stat):
        dr=native_failure_record(fp,0,rootrr)
        ok(reads==[hf,sf] and dr["stderrSHA256"]==sha(emitted) and
           dr["stderrPatternClasses"]==["llvm-allocation-diagnostic"] and
           dr["selectedPublicRole"]=="duckdb_build/x.cpp" and dr["actualAbortCauseProved"] is False)
    reads.clear()
    with patch(__name__+".read",side_effect=lambda path,cap:(reads.append(path),enc({**h,"pidfdReadyObserved":False}))[1]), \
         patch(__name__+".regular",side_effect=AssertionError("must not inspect stderr")):
        u=native_failure_record(fp,0,rootrr)
        ok(reads==[hf] and u["stderrInspectionStatus"]=="release-unconfirmed" and u["stderrSHA256"] is None)
    reads.clear()
    with patch(__name__+".read",side_effect=diag_read), \
         patch(__name__+".regular",return_value=[1,2,3,4,5,6,STDERR_DIAGNOSTIC_CAP+1,7,8]):
        u=native_failure_record(fp,0,rootrr)
        ok(reads==[hf] and u["stderrInspectionStatus"]=="over-bound-not-read" and u["stderrSHA256"] is None)
    rrrows=bounded_failure_rows([h,dr],"duckdb_build/x.cpp",0)
    ok(len(rrrows)==2 and rrrows[0]["peakRSS"]==33554432 and rrrows[0]["firstDirectWaitRC"]==-6 and
       "unexpectedRaw" not in rrrows[0] and rrrows[1]["stderrSHA256"]==sha(emitted))
    ok(len(bounded_failure_rows([h,{**dr,"selectedPublicRole":"/unselected/raw"}],"duckdb_build/x.cpp",0))==1)
    ok(len(bounded_failure_rows([h,{**dr,"stderrPatternClasses":["untrusted raw path"]}],"duckdb_build/x.cpp",0))==1)
    ok(len(bounded_failure_rows([h,{**dr,"stderrPatternClasses":[{}]}],"duckdb_build/x.cpp",0))==1)
    ok("peakRSS" not in bounded_h_numbers({**h,"peakRSS":"arbitrary"}))
    bad(lambda:public_role_path("/unselected/absolute.cpp"))
    bad(lambda:public_role_path("duckdb_build/../secret.cpp"))
    # Only fixed selected-PIDFD settlement shape/timing can reach public H.
    obs={"method":"ppoll-ns","priorValidSamples":95,"incompleteAttemptIndex":96,
         "attemptStartOffsetNs":100,"deadlineOffsetNs":1000000,"pollStartOffsetNs":250000,
         "pollEndOffsetNs":1000000,"pollTimeoutNs":750000,"pollAttempted":True,
         "returnedWithinDeadline":True,"eventShape":"empty","pollReturn":0,
         "sameSelectedFdEvent":False,"eventMask":None,"errnoCode":None}
    o={"exitSettlementObservation":obs}
    ok(bounded_exit_settlement(o)==obs)
    ok(bounded_failure_rows([{"status":"HOLD","stage":"native",**o}],None,None)[0]["exitSettlementObservation"]==obs)
    for invalid in ({**obs,"raw":"private-synthetic"}, {**obs,"eventShape":"raw-synthetic"},
         {**obs,"priorValidSamples":0}, {**obs,"pollTimeoutNs":750001},
         {**obs,"returnedWithinDeadline":False}, {**obs,"eventMask":1},
         {**obs,"pollReturn":1}, {**obs,"errnoCode":999}, {**obs,"sameSelectedFdEvent":True}):
        ok(bounded_exit_settlement({"exitSettlementObservation":invalid}) is None)
    late={**obs,"pollEndOffsetNs":1000001,"returnedWithinDeadline":False}
    ok(bounded_exit_settlement({"exitSettlementObservation":late})==late)
    err={**obs,"eventShape":"syscall-error","pollReturn":-1,"errnoCode":4}
    ok(bounded_exit_settlement({"exitSettlementObservation":err})==err)
    # Exact supervisory control path with synthetic Popen only. The active
    # generated tree can grow; a changed immutable group must stop and release
    # the artificial controller without claiming its descendant release.
    import contextlib,io
    with tempfile.TemporaryDirectory(prefix="public-supervisor-synthetic-") as td:
        def supervisor_root(name):
            tr=Path(td)/name;tr.mkdir()
            for n in ("units","control","tmp","out"):(tr/n).mkdir()
            ur=tr/"units"/"0000";ur.mkdir();(ur/"out").mkdir();(ur/"tmp").mkdir()
            return tr
        calls=[]
        class FakeController:
            def __init__(self,argv,**kw):
                self.returncode=None;self.stdout=kw["stdout"];self.cwd=kw["cwd"]
                calls.append("synthetic-popen")
                (self.cwd/"units"/"0000"/"out"/"u0000.o").write_bytes(b"synthetic")
                self.stdout.write(b'{"stage":"synthetic-success"}\n');self.stdout.flush()
            def wait(self,timeout=None):
                calls.append("synthetic-wait")
                if self.returncode is None:self.returncode=0
                return self.returncode
            def poll(self):return self.returncode
            def terminate(self):calls.append("synthetic-terminate");self.returncode=-15
            def kill(self):calls.append("synthetic-kill");self.returncode=-9
        with patch("subprocess.Popen",side_effect=FakeController), \
             patch("os.statvfs",return_value=SimpleNamespace(f_bavail=TOTAL_CAP,f_frsize=1)):
            q=run_stage(supervisor_root("ok"),["synthetic"],"0000-native",150,time.monotonic_ns(),
                        UNIT_CAP,"duckdb_build/x.cpp",0)
            ok(q["stage"]=="synthetic-success" and q["sampledGlobalInventory"]["completeSnapshots"]>=3 and
               q["sampledGlobalInventory"]["continuousKernelQuotaClaim"] is False and calls==["synthetic-popen","synthetic-wait"])
        class FakeControllerEscape(FakeController):
            def __init__(self,argv,**kw):
                super().__init__(argv,**kw)
                (self.cwd/"out"/"outside-active.o").write_bytes(b"x")
        calls.clear();buf=io.StringIO()
        with patch("subprocess.Popen",side_effect=FakeControllerEscape), \
             patch("os.statvfs",return_value=SimpleNamespace(f_bavail=TOTAL_CAP,f_frsize=1)),contextlib.redirect_stdout(buf):
            bad(lambda:run_stage(supervisor_root("escaped"),["synthetic"],"0000-native",150,
                                 time.monotonic_ns(),UNIT_CAP,"duckdb_build/x.cpp",0))
        hr=json.loads(buf.getvalue().strip())
        ok(hr["stage"]=="batch-supervisory-HOLD" and hr["code"]=="inventory-fixed-change" and
           hr["controllerDirectOwnedWaitKnown"] and hr["selectedDescendantReleaseKnown"] is False and
           "synthetic-terminate" in calls)
    # Source roster and parser fixtures are independent of actual sdist bodies.
    print(json.dumps({"stage":"source-only-archive-selftest","positive":positives,"negative":negative,
                      "exactPublicLocks":True,"descriptorInventorySynthetic":inventory_tests,
                      "actualCompilerStarts":0,"actualDownloads":0,"actualLinks":0,"actualGuestStarts":0},sort_keys=True))
def main():
    need(len(sys.argv)>=2,"root")
    stage=sys.argv[1]
    if stage=="selftest":
        need(len(sys.argv)==2,"root");selftest();return
    need(len(sys.argv)>=3,"root");root=Path(sys.argv[2])
    if stage=="prepare":
        need(len(sys.argv)==3,"root");prepare(root)
    elif stage=="batch":
        need(len(sys.argv)==3,"root");batch(root)
    elif stage=="unit":
        need(len(sys.argv)==6 and re.fullmatch(r"[0-9a-f]{64}",sys.argv[3]) is not None and
             re.fullmatch(r"[0-9]{1,4}",sys.argv[4]) is not None,"role")
        unit(root,sys.argv[3],int(sys.argv[4]),sys.argv[5])
    elif stage=="archive":
        need(len(sys.argv)==4 and re.fullmatch(r"[0-9a-f]{64}",sys.argv[3]) is not None,"role");archive_actor(root,sys.argv[3])
    elif stage in ("link-probe","link"):
        need(len(sys.argv)==6 and all(re.fullmatch(r"[0-9a-f]{64}",x) is not None for x in sys.argv[3:]),"role")
        {"link-probe":link_probe,"link":link_actor}[stage](root,*sys.argv[3:])
    else:raise Hold("root")
if __name__=="__main__":
    try:main()
    except Hold as e:
        print(json.dumps({"status":"HOLD","code":e.args[0] if len(e.args)==1 and e.args[0] in CODES else "unexpected"}))
        sys.exit(2)
    except Exception as e:
        # Fixed codes/known V6 allowlist only. Never emit paths, raw errors, compiler output.
        B=LAST_BASE
        if B is not None and isinstance(e,B.Hold):
            print(json.dumps({"status":"HOLD","code":B.safe_hold_code(e),
                              "originalFailure":B.ORIGINAL_FAILURE,"secondaryFailure":B.SECONDARY_FAILURE},sort_keys=True))
        else:
            print(json.dumps({"status":"HOLD","code":"unexpected"}))
        sys.exit(2)
