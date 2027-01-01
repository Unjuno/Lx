#!/usr/bin/env python3
"""Public-only stock SDK34 two-header PJRT layout observation; no link or guest."""
import hashlib, importlib.util, json, os, resource, shlex, signal, stat, struct, sys, time
from pathlib import Path

HERE=Path(__file__).resolve().parent
REPO=Path(__file__).resolve().parents[3]
GATE=REPO/"docs/lx-offline/arrow20-sdk34-platform-gate/repro.py"
GATE_PIN=(41424,"bb2b7a90cb38649be61c2432f26b45e5f913de557dcf38cd879ff8e9a703ca28","de32c99de6c5553d7913dcab2947882fabf7c4cf")
ROOT="lx-public-pjrt-layout-v1"
ROLES=("xla67","iree68")
MIB=1024**2
SOURCE_FILES={"layout-probe.c":[28685,"3359df6f40f5fb4cc83e885027e76e47bb1ff856fb7804885883433968e2e62c","c3f548108afd3e4504de3006a708187a69279177"],"layout-compare.py":[14777,"803be9dfdad0daef90f85480bb36083793df72d8d5e6b2debfc0adec85add261","757e4137fad17e97c43b1c1e437a92bf2a116451"],"data-parser.py":[7052,"54f4a624acd272c444953ddd4470eb621cbf6c83d40e08a8f4b31e6f34a13104","61dc4ff77fc555bf421128a1c09c93cfef26a1d0"]}
HEADER_REL=Path("xla/pjrt/c/pjrt_c_api.h")
HEADERS={
 "xla67":{"url":"https://raw.githubusercontent.com/openxla/xla/df971129bd82e381954da0185b534220e21798a4/xla/pjrt/c/pjrt_c_api.h","bytes":98048,"sha256":"b3d82a2a1b52dab0eb5024c2e807ed66f361001683195c90a69781a2533bfe73","git":"85fcd6511dd174f3082a4cc1403ba894564f7b30","minor":67},
 "iree68":{"url":"https://raw.githubusercontent.com/iree-org/iree/358baa59dcf3a94ae3314e18828f9bc5de56fbf6/integrations/pjrt/third_party/pjrt_c_api/xla/pjrt/c/pjrt_c_api.h","bytes":98060,"sha256":"06d4ed5d94b019b793b9c9723eb60bc26c801b131d77d980bbaa0df63fbf46b5","git":"18e86b8b401b95828777b83847c51e3b19f96cc9","minor":68}}
SDK_URL="https://github.com/WebAssembly/wasi-sdk/releases/download/wasi-sdk-34/wasi-sdk-34.0-x86_64-linux.tar.gz"
SDK={"bytes":192383077,"sha256":"b761e3a0721dbae9c09a0059e5fdb2bf917d1b4a8a7b430fb3b5aafb0984b2c4"}
SDK_ROOT="wasi-sdk-34.0-x86_64-linux"
CLANG={"bytes":118616,"sha256":"061f88b9f4c48f3742434c2513d5038ab7fa4dc27abff5cb13b5eaedcb51d6ea"}
class Hold(Exception):pass
def need(v,code):
    if not v:raise Hold(code)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def file_pin(b):return {"bytes":len(b),"sha256":sha(b)}
def stamp(s):return [str(getattr(s,k)) for k in ("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink","st_size","st_mtime_ns","st_ctime_ns")]
def regular(p):
    s=p.lstat();need(p.resolve(strict=True)==p and stat.S_ISREG(s.st_mode),"regular")
    return stamp(s)
def read(p,cap):
    a=regular(p);need(0<=int(a[6])<=cap,"read-cap")
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        need(stamp(os.fstat(fd))==a,"read-stat")
        with os.fdopen(os.dup(fd),"rb") as f:b=f.read(cap+1)
        need(len(b)==int(a[6]) and stamp(os.fstat(fd))==a==regular(p),"read-stat")
        return b
    finally:os.close(fd)
def exact(p,pin):
    n,h,g=pin; b=read(p,n)
    need(len(b)==n and sha(b)==h and git(b)==g,"exact-public-source")
    return b
def public_module(p,pin,name):
    b=exact(p,pin);spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec)
    exec(compile(b,str(p),"exec"),m.__dict__);return m
def load_modules():
    G=public_module(GATE,GATE_PIN,"lx_exact_capacity_gate")
    G.ROLES=ROLES;G.AGGREGATE_CAP=64*MIB
    B=G.base()
    need((B.HARD,B.PARENT,B.PROTECTED,B.ENVELOPE,B.MAX_GAP,B.TYPED_PROTECTED,B.TYPED_ENVELOPE)==(384*MIB,128*MIB,5*1024**3,896*MIB,100000000,5905580032,640*MIB),"guard-exact")
    for n,pin in SOURCE_FILES.items():exact(HERE/n,pin)
    D=public_module(HERE/"data-parser.py",SOURCE_FILES["data-parser.py"],"lx_layout_data_parser")
    C=public_module(HERE/"layout-compare.py",SOURCE_FILES["layout-compare.py"],"lx_layout_compare")
    return G,B,D,C
def checked_root(root,fresh=False):
    need(root.is_absolute() and root.name==ROOT and root.parent.resolve(strict=True)==root.parent and not root.is_symlink(),"root")
    need(not os.path.lexists(root) if fresh else root.resolve(strict=True)==root and root.is_dir(),"root")
def sdk_root(root):return root/"src"/SDK_ROOT
def selected_header(root,role):return root/"src"/role/HEADER_REL
def controls(root,G):
    raw=read(root/"authority.json",65536);a=json.loads(raw)
    need(a.get("schema")=="lx.public-pjrt-layout-authority/v1","authority")
    m=read(root/"sdk-manifest.json",16*MIB)
    need(file_pin(m)==a["manifest"]["pin"] and regular(root/"sdk-manifest.json")==a["manifest"]["stat9"],"manifest-rejoin")
    manifest=json.loads(m)
    need(type(manifest) is dict and 0<len(manifest)<=100000,"manifest")
    return a,manifest
def acquire(root):
    G,B,D,C=load_modules();checked_root(root,True)
    need(len(os.sched_getaffinity(0))>=4 and os.uname().machine=="x86_64","runner-cpu")
    root.mkdir(mode=0o700)
    for n in ("src","tmp","out","roles"):(root/n).mkdir(mode=0o700)
    need(B.disk(root)[1]>=4*1024**3,"acquisition-disk");B.guard(root,True)
    B.HOSTS=set(B.HOSTS)|{"raw.githubusercontent.com"}
    archive=root/"sdk.tar.gz"; B.download(SDK_URL,archive,{"archiveBytes":SDK["bytes"],"sha256":SDK["sha256"]})
    for role in ROLES:
        p=selected_header(root,role);p.parent.mkdir(parents=True,mode=0o700)
        h=HEADERS[role];B.download(h["url"],p,{"archiveBytes":h["bytes"],"sha256":h["sha256"]})
        exact(p,(h["bytes"],h["sha256"],h["git"]));B.guard(root,True)
    # Public archives/headers only. No network after verified acquisition.
    B.install_policy(False)
    manifest=B.extract(archive,root/"src",SDK_ROOT,False)
    need(B.disk(root)[1]>=2*1024**3 and len(manifest)<=100000,"acquisition-disk")
    sdk=sdk_root(root);clang=sdk/"bin/clang-23"
    need(sdk.resolve(strict=True)==sdk and manifest.get("bin/clang-23")==CLANG and B.file_pin(clang)==CLANG,"compiler")
    auth={"schema":"lx.public-pjrt-layout-authority/v1","compiler":{"pin":CLANG,"stat9":regular(clang)},"headers":{}}
    for role in ROLES:
        p=selected_header(root,role);h=HEADERS[role];auth["headers"][role]={"pin":{"bytes":h["bytes"],"sha256":h["sha256"]},"stat9":regular(p),"git":h["git"]}
    m=G.enc(manifest);need(len(m)<=16*MIB,"manifest-cap");G.write(root/"sdk-manifest.json",m)
    auth["manifest"]={"pin":file_pin(m),"stat9":regular(root/"sdk-manifest.json")}
    x=G.enc(auth);need(len(x)<=65536,"authority-cap");G.write(root/"authority.json",x)
    B.guard(root,True)
    print(json.dumps({"stage":"acquisition","status":"GO","sdkArchive":SDK,"sdkFiles":len(manifest),
        "compiler":CLANG,"headerPins":{k:HEADERS[k]["sha256"] for k in ROLES},"source":SOURCE_FILES["layout-probe.c"][:2],
        "metadataChildStarts":0,"nativeChildStarts":0,"linkStarts":0,"guestStarts":0},sort_keys=True))
def context(root,role,G,B,fresh_role=False):
    checked_root(root);need(role in ROLES,"role")
    rr=root/"roles"/role
    if fresh_role:
        total,_=G.aggregate_roles(root);G.reserve_role(total)
        need(not os.path.lexists(rr),"fresh-role")
        rr.mkdir(mode=0o700)
        (rr/"out").mkdir(mode=0o700);(rr/"tmp").mkdir(mode=0o700)
    else:need(rr.resolve(strict=True)==rr and rr.is_dir(),"role-root")
    G.bind_role_output_cap(B,root,rr)
    B.paths=lambda local:(HERE/"layout-probe.c",sdk_root(root),sdk_root(root)/"bin/clang-23")
    return rr
def source_rejoin(root,role,G,B,read_header=True):
    a,m=controls(root,G);sdk=sdk_root(root);clang=sdk/"bin/clang-23";p=selected_header(root,role)
    h=HEADERS[role];row=a["headers"][role]
    need(row["pin"]=={"bytes":h["bytes"],"sha256":h["sha256"]} and row["git"]==h["git"] and
         regular(p)==row["stat9"],"header-stat-pin")
    if read_header:exact(p,(h["bytes"],h["sha256"],h["git"]))
    need(a["compiler"]["pin"]==CLANG==m["bin/clang-23"] and regular(clang)==a["compiler"]["stat9"],"compiler-stat-pin")
    return a,m
def command(root,rr,role):
    sdk=sdk_root(root);clang=sdk/"bin/clang-23";src=HERE/"layout-probe.c"
    obj=rr/"out/layout.o";dep=rr/"out/layout.d"
    return [str(clang),"--driver-mode=gcc","--target=wasm32-wasip1","--sysroot="+str(sdk/"share/wasi-sysroot"),
            "--no-default-config","-resource-dir",str(sdk/"lib/clang/23"),"-std=c11","-Oz","-DNDEBUG",
            "-ffunction-sections","-fdata-sections","-fvisibility=hidden","-fno-color-diagnostics","-fPIC",
            "-fwasm-exceptions","-I"+str(root/"src"/role),"-x","c","-o",str(obj),"-c",str(src),
            "-MD","-MF",str(dep),"-MT",str(obj)]
def expansion(raw,root,rr,role,B):
    need(len(raw)<=256*1024,"metadata-cap")
    rows=[]
    for line in raw.decode("utf8").splitlines():
        if line.lstrip().startswith('"'):
            rows.append(shlex.split(line,posix=True))
    need(len(rows)==1,"one-cc1")
    a=rows[0];sdk=sdk_root(root);src=HERE/"layout-probe.c";obj=rr/"out/layout.o";dep=rr/"out/layout.d"
    need(10<len(a)<=256 and all(isinstance(x,str) and "\0" not in x for x in a) and
         a[:2]==[str(sdk/"bin/clang-23"),"-cc1"] and a.count("-cc1")==1 and a.count("-emit-obj")==1 and a[-1]==str(src),"cc1")
    for name,value in (("-triple","wasm32-unknown-wasip1"),("-o",obj),("-dependency-file",dep),("-MT",obj),("-x","c"),("-I",root/"src"/role)):
        B.unique_option(a,name,value)
    need(not any(x.startswith("@") or x in ("-load","-plugin","-add-plugin","-fplugin","-fpass-plugin",
            "-include-pch","-emit-llvm","-emit-llvm-bc","-S","-E","-fsyntax-only","-fdriver-only") for x in a),"cc1-option")
    return a
def role_stage(root,role,stage):
    G,B,D,C=load_modules();B.install_policy(False)
    rr=context(root,role,G,B,fresh_role=stage=="metadata")
    B.guard(rr,True);B.output_cap(rr)
    auth,m=source_rejoin(root,role,G,B)
    obj=rr/"out/layout.o";dep=rr/"out/layout.d"
    need(not os.path.lexists(obj) and not os.path.lexists(dep),"fresh-output")
    anchor=B.pinned_compiler_anchor(rr,CLANG)
    if stage=="metadata":
        t=B.run_once(rr,command(root,rr,role)+["-###"],"metadata",anchor)
        need(t.get("starts")==1 and t.get("rc")==0,"metadata-release")
        a=expansion(B.read_small(rr/"out/metadata.stderr",256*1024),root,rr,role,B)
        need(not os.path.lexists(obj) and not os.path.lexists(dep),"unexpected-native")
        B.save_output(rr,"argv.json",a);B.save_output(rr,"metadata.json",t)
        B.guard(rr,False);B.output_cap(rr)
        print(json.dumps({"stage":"metadata","role":role,"status":"GO","unexecutedCC1":1,
                          "actualArgvCount":len(a),"telemetry":t,"nativeChildStarts":0},sort_keys=True))
    else:
        mt=B.load(rr/"metadata.json");need(mt.get("starts")==1 and mt.get("rc")==0,"metadata-proof")
        a=expansion(B.read_small(rr/"out/metadata.stderr",256*1024),root,rr,role,B)
        need(a==B.load(rr/"argv.json"),"metadata-rejoin")
        t=B.run_once(rr,a,"native",anchor)
        need(t.get("starts")==1 and t.get("rc")==0,"native-release")
        need(obj.is_file() and dep.is_file() and not obj.is_symlink() and not dep.is_symlink(),"native-output")
        B.save_output(rr,"native.json",t);B.guard(rr,False);B.output_cap(rr)
        print(json.dumps({"stage":"native","role":role,"status":"GO","nativeChildStarts":1,"telemetry":t},sort_keys=True))
def dependencies(root,rr,role,raw,m,B):
    text=raw.decode("utf8").replace("\\\n"," ")
    need("\r" not in text and "\0" not in text and text.count(":")==1,"dep-syntax")
    lhs,rhs=text.split(":",1);need(shlex.split(lhs)==[str(rr/"out/layout.o")],"dep-target")
    names=shlex.split(rhs);need(0<len(names)<=256 and len(set(names))==len(names),"dep-count")
    src=HERE/"layout-probe.c";h=selected_header(root,role);sdk=sdk_root(root);seen=set();sdk_count=0
    for name in names:
        p=Path(name);need(p.is_absolute() and p==Path(os.path.normpath(name)),"dep-path")
        a=p.resolve(strict=True)
        if p==src and a==src:
            exact(src,SOURCE_FILES["layout-probe.c"]);seen.add("source")
        elif p==h and a==h:
            hp=HEADERS[role];exact(h,(hp["bytes"],hp["sha256"],hp["git"]));seen.add("header")
        else:
            need(p.is_relative_to(sdk) and a.is_relative_to(sdk),"unexpected-dependency")
            k=str(a.relative_to(sdk));need(k in m and B.file_pin(a)==m[k],"dep-pin");sdk_count+=1
    need(seen=={"source","header"},"selected-dep-missing")
    return {"total":len(names),"selectedProbe":1,"selectedHeader":1,"sdk":sdk_count,"allExact":True}
def prove(root,role):
    G,B,D,C=load_modules();rr=context(root,role,G,B)
    start=time.monotonic_ns()
    signal.signal(signal.SIGTERM,B.kill_signal)
    cpu,_,allowed=B.fresh_cpu();os.sched_setaffinity(0,{cpu});need(os.sched_getaffinity(0)=={cpu},"typed-cpu")
    resource.setrlimit(resource.RLIMIT_AS,(B.PARENT,B.PARENT));resource.setrlimit(resource.RLIMIT_CORE,(0,0));resource.setrlimit(resource.RLIMIT_FSIZE,(B.MAX_FILE,B.MAX_FILE))
    B.install_policy(True);initial=B.guard(rr,True,True)
    nt=B.load(rr/"native.json");need(nt.get("starts")==1 and nt.get("rc")==0,"native-proof")
    a,m=source_rejoin(root,role,G,B,read_header=False);deps=dependencies(root,rr,role,B.read_small(rr/"out/layout.d",256*1024),m,B)
    inner=B.guard(rr,True,True,external=False);need(initial-min(initial,inner)<=B.TYPED_ENVELOPE,"typed-decline")
    mark=b"one public object read\n";B.output_precharge(B.output_cap(rr),len(mark))
    with (rr/"out/typed-read.started").open("xb") as f:f.write(mark)
    B.output_cap(rr)
    obj=B.read_small(rr/"out/layout.o",MIB)
    try:data,evidence=D.extract_physical_data(obj)
    except D.Hold as e:raise Hold("data-"+e.args[0]) from None
    try:words=C.unpack(data,HEADERS[role]["minor"])
    except C.Hold as e:raise Hold("record-"+e.args[0]) from None
    after=B.guard(rr,False,True);B.output_cap(rr)
    hwm=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024;wall=time.monotonic_ns()-start
    need(initial-min(initial,inner,after)<=B.TYPED_ENVELOPE and hwm<=B.PARENT and wall<=30*10**9,"typed-resource")
    r={"stage":"physical-data","role":role,"status":"GO","header":a["headers"][role]["pin"],
       "dependencies":deps,"object":file_pin(obj),"physicalData":evidence,
       "actualWords":words,"typedResource":{"initial":initial,"internal":inner,"post":after,"wallNs":wall,"peakRSS":hwm,"cpu":cpu,"allowedCPUCount":len(allowed)},
       "nativeChildStarts":1,"linkStarts":0,"guestStarts":0}
    B.save_output(rr,"typed.json",r)
    final=B.guard(rr,False,True);total=B.output_cap(rr);finalwall=time.monotonic_ns()-start;finalhwm=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024
    need(finalwall<=30*10**9 and finalhwm<=B.PARENT and initial-min(initial,inner,after,final)<=B.TYPED_ENVELOPE,"typed-final")
    r["typedFinalGuard"]={"available":final,"ownedOutputBytes":total,"wallNs":finalwall,"peakRSS":finalhwm}
    print(json.dumps(r,sort_keys=True))
def summary(root):
    G,B,D,C=load_modules();checked_root(root);start=time.monotonic_ns()
    cpu,_,_=B.fresh_cpu();os.sched_setaffinity(0,{cpu});need(os.sched_getaffinity(0)=={cpu},"typed-cpu")
    resource.setrlimit(resource.RLIMIT_AS,(B.PARENT,B.PARENT));resource.setrlimit(resource.RLIMIT_CORE,(0,0));B.install_policy(True);B.guard(root,True,True)
    records=[]
    for role in ROLES:
        rr=root/"roles"/role;r=G.load(rr/"typed.json")
        h=HEADERS[role];d=r["physicalData"];words=r["actualWords"]
        need(r["status"]=="GO" and r["role"]==role and r["header"]=={"bytes":h["bytes"],"sha256":h["sha256"]} and
             r["nativeChildStarts"]==1 and r["linkStarts"]==r["guestStarts"]==0 and len(words)==248 and
             all(type(x) is int and 0<=x<2**32 for x in words) and d["symbol"]=="lx_pjrt_layout_v1" and d["kind"]==1 and
             d["allNameCandidates"]==1 and d["definedDataCount"]==1 and d["actualFunctionBodyCount"]==d["actualRelocationSections"]==0 and
             r["object"]=={"bytes":d["objectBytes"],"sha256":d["objectSHA256"]},"role-data-proof")
        raw=struct.pack("<248I",*words);need(d["dataBytes"]==len(raw)==992 and d["dataSHA256"]==sha(raw),"data-pin")
        records.append(raw)
    try:result=C.compare(*records)
    except C.Hold as e:raise Hold("record-"+e.args[0]) from None
    need(result["matchingWords"]==247,"layout-comparison")
    aggregate,roles=G.aggregate_roles(root);final=B.guard(root,False,True)
    hwm=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024;wall=time.monotonic_ns()-start
    need(hwm<=B.PARENT and wall<=30*10**9,"summary-resource")
    print(json.dumps({"stage":"final-pjrt-layout","status":"GO","actualLayout":result,
                      "aggregateOwnedBytes":aggregate,"roleOwnedBytes":roles,"metadataChildStarts":2,
                      "nativeChildStarts":2,"linkStarts":0,"guestStarts":0,"runtimeCompatibilityClaim":False,
                      "summaryResource":{"wallNs":wall,"peakRSS":hwm,"available":final}},sort_keys=True))
def candidate_selftest(D,C):
    def u(v):
        out=[]
        while v>=128:out.append((v&127)|128);v>>=7
        return bytes(out+[v])
    def nm(v):
        b=v.encode();return u(len(b))+b
    def sec(k,b):return bytes([k])+u(len(b))+b
    def values(minor):
        labels=C.LABELS;words=[0x4c58504a,1,0,minor,4,4,4]+[0]*(len(labels)-7);groups={}
        for i,label in enumerate(labels[7:],7):
            t=label.split(".");groups.setdefault(t[1],[]).append((i,t[0]))
        for rows in groups.values():
            size=4*sum(k=="offsetof" for i,k in rows);off=0
            for i,k in rows:
                if k=="offsetof":words[i]=off;off+=4
                else:words[i]=4 if k=="alignof" else size
        return struct.pack("<248I",*words)
    def fixture(data,flags=128,size=992,dup=False,off=0):
        row=b"\x01"+u(flags)+nm("lx_pjrt_layout_v1")+(b"" if flags&16 else b"\0"+u(off)+u(size))
        tab=u(2 if dup else 1)+row*(2 if dup else 1)
        return b"\0asm\x01\0\0\0"+sec(11,b"\x01\0\x41\0\x0b"+u(len(data))+data)+sec(0,nm("linking")+b"\x02\x08"+u(len(tab))+tab)
    a,b=values(67),values(68)
    aa,ea=D.extract_physical_data(fixture(a));bb,eb=D.extract_physical_data(fixture(b))
    need(aa==a and bb==b and ea["dataBytes"]==eb["dataBytes"]==992 and C.compare(aa,bb)["matchingWords"]==247,"candidate-selftest")
    negatives=0
    for kw in ({"flags":1},{"flags":2},{"flags":16},{"flags":512},{"size":991},{"off":1},{"dup":True}):
        try:D.extract_physical_data(fixture(a,**kw))
        except D.Hold:negatives+=1
        else:raise Hold("candidate-selftest")
    try:C.compare(a,a)
    except C.Hold:negatives+=1
    else:raise Hold("candidate-selftest")
    return {"syntheticPositive":1,"syntheticNegative":negatives,"realObjects":0}

def selftest():
    G,B,D,C=load_modules()
    # Full source-only monitor and cap donor tests, no child/guest. Additional
    # independently reviewed parser/record synthetic tests are separate.
    B.selftest()
    # Exact donor fixture expects its own original four roles/cap.
    G.ROLES=("macro","pthread","dlfcn","libc");G.AGGREGATE_CAP=128*MIB
    G.selftest()
    check=candidate_selftest(D,C)
    print(json.dumps({"stage":"source-only-layout-preflight","status":"GO","candidatePure":check,"compilerStarts":0,"linkStarts":0,"guestStarts":0},sort_keys=True))
def main():
    a=sys.argv[1:]
    try:
        if a==["selftest"]:selftest()
        elif len(a)==2 and a[0]=="prepare":acquire(Path(a[1]))
        elif len(a)==3 and a[0] in ("metadata","native"):role_stage(Path(a[1]),a[2],a[0])
        elif len(a)==3 and a[0]=="prove":prove(Path(a[1]),a[2])
        elif len(a)==2 and a[0]=="summary":summary(Path(a[1]))
        else:raise Hold("cli")
        return 0
    except Exception as e:
        # Exact underlying monitor emits its bounded known-release H itself.
        # Never publish raw exception strings, paths, argv or stderr.
        fixed=["candidate-selftest","metadata-release","native-release","summary-resource","regular","read-cap","read-stat","exact-public-source","guard-exact","root","authority","manifest-rejoin","manifest","runner-cpu","acquisition-disk","compiler","manifest-cap","authority-cap","role","fresh-role","role-root","compiler-stat-pin","metadata-cap","one-cc1","fresh-output","unexpected-native","metadata-proof","metadata-rejoin","native-output","dep-syntax","dep-target","dep-count","dep-path","unexpected-dependency","dep-pin","selected-dep-missing","typed-cpu","native-proof","typed-decline","typed-resource","typed-final","data-pin","layout-comparison","data-bounds","data-leb-width","data-uleb-overflow","data-uleb-length","data-sleb-overflow","data-sleb-length","data-name-cap","data-name-utf8","data-trailing-region","data-object-header","data-section-cap","data-duplicate-custom","data-unexpected-relocation","data-duplicate-or-unknown-section","data-data-linking-required","data-unexpected-nonempty-module-section","data-unexpected-start","data-import-count","data-unexpected-import","data-unexpected-memory-limits","data-memory-limits-order","data-data-segment-count","data-data-count-mismatch","data-data-segment-flags","data-data-memory-index","data-data-offset-expression","data-linking-version","data-duplicate-linking-subsection","data-symbol-table-required","data-segment-info-count","data-segment-info","data-unselected-linking-subsection","data-symbol-count","data-data-symbol-range","data-section-symbol-index","data-unsupported-symbol-kind","data-unique-name-before-filter","data-strong-exact-data","data-unexpected-function-or-other-symbol","data-unselected-data-definition","data-physical-data-bounds","record-selected-layout-extent","record-selected-layout-header","record-group-count","record-layout-size-align","record-layout-field-offsets","record-layout-extra-difference","record-selected-record-file","record-selected-record-changed","cli"]
        code=e.args[0] if type(e) is Hold and len(e.args)==1 and e.args[0] in fixed else "bounded-stage-H"
        stage=a[0] if a and a[0] in ("selftest","prepare","metadata","native","prove","summary") else "cli"
        role=a[2] if len(a)==3 and a[2] in ROLES else None
        print(json.dumps({"stage":"bounded-pjrt-layout-HOLD","selectedStage":stage,"role":role,"code":code,"status":"HOLD","noRetry":True,
                          "linkStarts":0,"guestStarts":0},sort_keys=True),flush=True)
        return 2
if __name__=="__main__":raise SystemExit(main())
