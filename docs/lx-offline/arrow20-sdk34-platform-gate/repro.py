#!/usr/bin/env python3
"""Bounded public Arrow20/WASI SDK34 platform metadata candidate. No object/link/guest."""
import contextlib
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import stat
import sys

REPO=Path(__file__).resolve().parents[3]
ORIGINAL_V6=REPO/"docs/lx-offline/arrow-float16-public-repro/repro.py"
ORIGINAL_V6_BLOB="76d558b1f5d85a8abccda009a203c9b10d82d0fb"
BASE=REPO/"docs/lx-offline/duckdb130-whole-public-archive/monitor-v4.py"
BASE_BLOB="f462c4d2f4d3eead93e3b76693747ae6b9ef088e"
ROOT="lx-arrow20-sdk34-platform-gate-v2"
SDK_PATH="wasi-sdk-34.0-x86_64-linux"
LIBC="share/wasi-sysroot/lib/wasm32-wasip1/libc.a"
NM="bin/llvm-nm"
ARROW_REFS={"cpp/src/arrow/util/atfork_internal.cc":{"gitBlob":"e89b37d83456ec94a1d2579e442d944dcea84ed4","bytes":5116,"sha256":"c9aac1a28b08ae6a46bfde4d521fea58a71c1a74cd7784184e6ed6a986d46e20","readMode":"full-utf8"},"cpp/src/arrow/util/mutex.cc":{"gitBlob":"e170a8648a1fd5a40fe63fb16a68a2c7cdf8eca3","bytes":2319,"sha256":"a9ed4cb57c6736067610fe4d2540e8cb8b58a9837c003c16cffeb818b73c4203","readMode":"full-utf8"},"cpp/src/arrow/io/hdfs_internal.cc":{"gitBlob":"0f46a6faff92483b44e134d996bb81e09115a299","bytes":16830,"sha256":"d5d10029e567d13e1cd7f8d8fa3bee1278babddbc3487787ea1506679daddc2f","readMode":"full-utf8"},"cpp/src/arrow/util/io_util.cc":{"gitBlob":"18d7de64a0efdc88f03c9b8bb2ebab2030ba72ab","bytes":66735,"sha256":"fd797c396250b7b4c7c97ac28d5cfe18f83ee18f7a8f71e86b1e4b3af907af0b","readMode":"full-utf8"}}
SDK_TOOLCHAIN_REF={"gitBlob":"d44077b6cd8850f487c69ad0d09267dd940c0ca3","bytes":1426,"sha256":"6c99aa92231dbe32c0cba01974e3f4c8814454f13c5bc2dd5a7f5b7439cd5237","readMode":"full-utf8"}
SYMBOLS=("pthread_atfork","dlopen","dlsym","dlerror")
ROLES=("macro","pthread","dlfcn","libc")
CAP=256*1024
MIB=1024**2
ROLE_CAP=32*MIB
AGGREGATE_CAP=128*MIB
CONTROL_NAMES=frozenset(("argv.json","metadata.json","native.json","typed.json","metadata-H.json","native-H.json"))
class Hold(ValueError):pass
def need(ok,code):
    if not ok:raise Hold(code)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def stamp(s):return [str(getattr(s,k)) for k in ("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink","st_size","st_mtime_ns","st_ctime_ns")]
def reg(p):
    s=p.lstat()
    need(p.resolve(strict=True)==p and stat.S_ISREG(s.st_mode),"source-regular")
    return stamp(s)
def read(p,cap):
    before=reg(p)
    need(0<=int(before[6])<=cap,"read-cap")
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
    try:
        need(stamp(os.fstat(fd))==before,"read-stat")
        with os.fdopen(fd,"rb",closefd=False) as f:b=f.read(cap+1)
        need(len(b)==int(before[6]) and stamp(os.fstat(fd))==before==reg(p),"read-stat")
        return b
    finally:os.close(fd)
def enc(v):return (json.dumps(v,sort_keys=True,separators=(",",":"))+"\n").encode()
def write(p,data):
    with p.open("xb") as f:f.write(data)
    need(read(p,len(data))==data,"write-readback")
def load(p,cap=CAP):return json.loads(read(p,cap))
def base():
    original=read(ORIGINAL_V6,CAP)
    need(len(original)==64175 and git(original)==ORIGINAL_V6_BLOB and sha(original)=="c78121cd0378774ae1f4892a95718206494b788ee6106431b5b8e818a598073b","public-v6-pin")
    b=read(BASE,CAP)
    need(len(b)==72510 and git(b)==BASE_BLOB and sha(b)=="a588378f2722e2ff50998c33f430a94fecd0b6287aa0f0578421a266db451e16","public-v4-monitor-pin")
    spec=importlib.util.spec_from_file_location("lx_public_exact_v4_monitor",BASE)
    m=importlib.util.module_from_spec(spec);exec(compile(b,str(BASE),"exec"),m.__dict__)
    need((m.HARD,m.PARENT,m.PROTECTED,m.ENVELOPE,m.MAX_GAP)==(384*MIB,128*MIB,5*1024**3,896*MIB,100000000),"guard-drift")
    return m
def root_check(root,fresh=False):
    need(root.is_absolute() and root.name==ROOT and root.parent.resolve(strict=True)==root.parent and not root.is_symlink(),"root-identity")
    if fresh:need(not os.path.lexists(root),"fresh-root")
    else:need(root.resolve(strict=True)==root and root.is_dir(),"root-identity")
def pin_ref(p,expected,arch):
    b=read(p,2*MIB)
    need(len(b)==expected["bytes"] and sha(b)==expected["sha256"] and git(b)==expected["gitBlob"],"official-source-pin")
    need(arch=={"bytes":len(b),"sha256":sha(b)},"archive-source-rejoin")
def selected_sdk_file(sdk,manifest,rel,optional=False,cap=64*MIB):
    p=sdk/rel
    if not os.path.lexists(p):
        need(optional,"selected-sdk-missing");return None
    q=p.resolve(strict=True)
    need(q.is_relative_to(sdk) and q.is_file(),"selected-sdk-path")
    r=str(q.relative_to(sdk));before=reg(q)
    need(r in manifest and 0<int(before[6])<=cap and manifest[r]["bytes"]==int(before[6]),"selected-sdk-manifest")
    return {"relativeCanonicalPath":r,"pin":manifest[r],"stat9":before}
def prepare(root):
    root_check(root,True)
    B=base();B.prepare(root) # two exact public archives; inherited V6 acquisition denies network before extraction
    man=B.load(root/"manifest.json",32*MIB)
    need(type(man) is list and len(man)==2,"archive-manifest")
    _,sdk,compiler=B.paths(root)
    need(sdk==root/"src"/SDK_PATH and sdk.resolve(strict=True)==sdk,"sdk-root")
    ar=root/"src"/"apache-arrow-20.0.0"
    for n,p in ARROW_REFS.items():pin_ref(ar/n,p,man[0][n])
    toolchain="share/cmake/wasi-sdk-p1.cmake"
    pin_ref(sdk/toolchain,SDK_TOOLCHAIN_REF,man[1][toolchain])
    _,recipe=B.public_inputs()
    clang=selected_sdk_file(sdk,man[1],"bin/clang-23")
    need(clang["pin"]==recipe.SDK_COMPILER and sdk/clang["relativeCanonicalPath"]==compiler,"public-compiler")
    nm=selected_sdk_file(sdk,man[1],NM,True)
    libc=selected_sdk_file(sdk,man[1],LIBC,True,32*MIB)
    (root/"roles").mkdir(mode=0o700)
    auth={"schema":"lx.public-sdk-platform-gate-authority/v1","clang":clang,"nm":nm,"libc":libc,
          "officialArrowRiskSourcePins":4,"officialSDKToolchainPin":True,"publicArchives":2}
    write(root/"gate-authority.json",enc(auth))
    B.guard(root,True)
    print(json.dumps({"stage":"sdk-gate-acquired","publicArchives":2,"exactArrowSourcePins":4,
                      "exactSDKToolchainPin":True,"selectedLibcArchiveAvailable":libc is not None,
                      "selectedNmAvailable":nm is not None,"actualMetadataStarts":0},sort_keys=True))
MACRO_SOURCE=b"""#ifdef __wasi__
LX_WASI 1
#else
LX_WASI 0
#endif
#ifdef __wasm32__
LX_WASM32 1
#else
LX_WASM32 0
#endif
LX_POINTER_BYTES __SIZEOF_POINTER__
#ifdef __SIZEOF_INT128__
LX_INT128_BYTES __SIZEOF_INT128__
#else
LX_INT128_BYTES 0
#endif
#if __has_include(<pthread.h>)
LX_PTHREAD_HEADER 1
#else
LX_PTHREAD_HEADER 0
#endif
#if __has_include(<dlfcn.h>)
LX_DLFCN_HEADER 1
#else
LX_DLFCN_HEADER 0
#endif
"""
PTHREAD_SOURCE=b"""#include <pthread.h>
#include <type_traits>
using Callback=void (*)(void);
static_assert(std::is_same<decltype(pthread_atfork((Callback)nullptr,(Callback)nullptr,(Callback)nullptr)),int>::value,"LX_PTHREAD_SIGNATURE");
"""
DLFCN_SOURCE=b"""#include <dlfcn.h>
#include <type_traits>
static_assert(std::is_same<decltype(dlopen("",RTLD_NOW|RTLD_LOCAL)),void*>::value,"LX_DLOPEN_SIGNATURE");
static_assert(std::is_same<decltype(dlsym((void*)nullptr,"")),void*>::value,"LX_DLSYM_SIGNATURE");
static_assert(std::is_same<decltype(dlerror()),char*>::value,"LX_DLERROR_SIGNATURE");
"""
def parse_macro(raw):
    need(type(raw) is bytes and len(raw)<=2048,"macro-cap")
    labels=("LX_WASI","LX_WASM32","LX_POINTER_BYTES","LX_INT128_BYTES","LX_PTHREAD_HEADER","LX_DLFCN_HEADER")
    rows=[line.split() for line in raw.decode("ascii").splitlines() if line.strip()]
    need(len(rows)==6 and all(len(r)==2 and r[0]==k and re.fullmatch(r"[0-9]{1,2}",r[1]) for k,r in zip(labels,rows)),"macro-grammar")
    v={k:int(r[1]) for k,r in zip(labels,rows)}
    need(v["LX_WASI"]==1 and v["LX_WASM32"]==1 and v["LX_POINTER_BYTES"]==4 and v["LX_INT128_BYTES"] in (0,16)
         and v["LX_PTHREAD_HEADER"] in (0,1) and v["LX_DLFCN_HEADER"] in (0,1),"target-macro")
    return {"wasi":True,"wasm32":True,"pointerBytes":4,"int128MacroBytes":v["LX_INT128_BYTES"],
            "pthreadHeader":bool(v["LX_PTHREAD_HEADER"]),"dlfcnHeader":bool(v["LX_DLFCN_HEADER"])}
def syntax_error_classes(raw,role,source):
    # Only actual primary diagnostics at the exact generated source operand
    # and matching source statement may count. Never serialize a matched line.
    need(type(raw) is bytes and len(raw)<=CAP and role in ("pthread","dlfcn") and source.is_absolute(),"syntax-class-input")
    name_lines={b"pthread_atfork":3} if role=="pthread" else {b"dlopen":3,b"RTLD_NOW":3,b"RTLD_LOCAL":3,b"dlsym":4,b"dlerror":5}
    sig_lines={b"LX_PTHREAD_SIGNATURE":3} if role=="pthread" else {b"LX_DLOPEN_SIGNATURE":3,b"LX_DLSYM_SIGNATURE":4,b"LX_DLERROR_SIGNATURE":5}
    primary=re.compile(re.escape(os.fsencode(str(source)))+rb":([1-9][0-9]{0,3}):([1-9][0-9]{0,4}): (error|fatal error): (.{1,8192})")
    # Unknown located/nonlocated compiler primary must not be ignored.
    any_primary=re.compile(rb"^(?:(?:.{1,4096}?:[0-9]{1,10}(?::[0-9]{1,10})?: )|(?:[^:\r\n]{1,512}: ))?(?:fatal )?error:")
    summary=re.compile(rb"(?:(\d{1,4}) warnings? and )?(\d{1,4}) errors? generated\.")
    found=set();primary_count=0;summary_count=None
    for line in raw.splitlines():
        need(len(line)<=8192,"syntax-diagnostic-grammar")
        ln=re.sub(rb"\x1b\[[0-9;]*m",b"",line).strip()
        if not ln:continue
        need(summary_count is None,"syntax-diagnostic-grammar")
        count=summary.fullmatch(ln)
        if count:
            summary_count=int(count[2]);continue
        m=primary.fullmatch(ln)
        if m:
            need(m[3]==b"error","syntax-unclassified-primary")
            lineno=int(m[1]);message=m[4];label=None
            name=re.fullmatch(rb"use of undeclared identifier '([A-Za-z_][A-Za-z_0-9]*)'(?:; did you mean '[A-Za-z_][A-Za-z_0-9]*'\?)?",message)
            if name is None:name=re.fullmatch(rb"no matching function for call to '([A-Za-z_][A-Za-z_0-9]*)'",message)
            if name and name[1] in name_lines and name_lines[name[1]]==lineno:
                label="unavailable-or-incompatible-"+name[1].decode("ascii")
            sig=re.fullmatch(rb"static assertion failed(?: due to requirement '.{1,4096}')?: (LX_[A-Z0-9_]+_SIGNATURE)",message)
            if sig and sig[1] in sig_lines and sig_lines[sig[1]]==lineno:
                label="signature-incompatible-"+sig[1].decode("ascii")
            need(label is not None,"syntax-unclassified-primary")
            found.add(label);primary_count+=1;need(primary_count<=1000,"syntax-diagnostic-grammar")
        elif any_primary.match(ln) or re.search(rb": (?:fatal )?error:",ln) and not re.search(rb": note:",ln):
            # Includes other files, driver/linker errors and fatal errors.
            # Source excerpts/notes do not become a positive label.
            raise Hold("syntax-unclassified-primary")
    need(primary_count>0 and summary_count==primary_count,"syntax-diagnostic-count")
    return {"fixedClasses":sorted(found),"primaryErrorCount":primary_count}

class BoundedMonitorCapture:
    def __init__(self):self.parts=[];self.size=0
    def write(self,s):
        need(type(s) is str and len(self.parts)<16 and self.size+len(s.encode("utf8"))<=CAP,"monitor-emitted-cap")
        self.parts.append(s);self.size+=len(s.encode("utf8"));return len(s)
    def flush(self):pass
    def text(self):return "".join(self.parts)
def strict_json(raw):
    def unique(rows):
        out={}
        for k,v in rows:
            need(k not in out,"monitor-emitted-shape");out[k]=v
        return out
    def nonfinite(_):raise Hold("monitor-emitted-shape")
    return json.loads(raw,object_pairs_hook=unique,parse_constant=nonfinite)
def emitted_hold(capture):
    s=capture.text()
    need(len(s.encode("utf8"))<=CAP and len(s.splitlines())==1,"monitor-emitted-shape")
    h=strict_json(s)
    need(type(h) is dict and h.get("stage")=="metadata" and h.get("status")=="HOLD","monitor-emitted-shape")
    return h
def rejoin_negative_control(saved,emitted):
    need(type(saved) is dict and type(emitted) is dict and emitted.get("localReleaseControlSaved") is True and
         "releaseControlFailure" not in emitted and "localReleaseControlSaved" not in saved,"monitor-sticky-control-H")
    row=dict(emitted);row.pop("localReleaseControlSaved")
    need(enc(saved)==enc(row),"monitor-saved-emitted-mismatch")
    need(negative_syntax_release(saved),"monitor-negative-release")
    return saved
def monitor_projection(B,h):
    # The V4 monitor is exact public code, but only validated compact fields
    # are re-emitted. No captured text, exception args, filenames or tuple.
    out={"stage":"sdk-syntax-monitor-HOLD","status":"HOLD","noRetry":True}
    for k in ("selectedStartAttempted","parentReceivedPopen","directOwnedWaitKnown","pidfdReadyObserved","localReleaseControlSaved"):
        if type(h.get(k)) is bool:out[k]=h[k]
    for k in ("firstDirectWaitRC","releaseRC"):
        if type(h.get(k)) is int and -255<=h[k]<=255:out[k]=h[k]
    for k in ("originalFailure","secondaryFailure","cleanupFailure","releaseControlFailure"):
        if k not in h:continue
        v=h[k]
        if v is None:out[k]=None;continue
        if (type(v) is dict and set(v)=={"phase","classCode","errnoCode","holdCode"}
            and type(v["phase"]) is str and v["phase"] in B.PHASES
            and type(v["classCode"]) is str and v["classCode"] in ("hold","file-not-found","process-lookup","permission","timeout","unicode","value","key","index","os","other")
            and (v["errnoCode"] is None or type(v["errnoCode"]) is int and v["errnoCode"] in B.SAFE_ERRNO)
            and (v["holdCode"] is None if v["classCode"]!="hold" else type(v["holdCode"]) is str and (v["holdCode"] in B.SAFE_HOLD_CODES or v["holdCode"]=="hold-unclassified"))):
            out[k]=v
    return out
def negative_syntax_release(h):
    n=lambda k: h.get(k) if type(h.get(k)) is int else -1
    return (type(h) is dict and h.get("stage")=="metadata" and h.get("status")=="HOLD"
            and all(h.get(k) is True for k in ("selectedStartAttempted","parentReceivedPopen","directOwnedWaitKnown","pidfdReadyObserved"))
            and h.get("cleanupFailure","missing") is None and h.get("secondaryFailure","missing") is None
            and type(h.get("firstDirectWaitRC")) is int and h["firstDirectWaitRC"]==1
            and type(h.get("releaseRC")) is int and h["releaseRC"]==1
            and h.get("originalFailure")=={"phase":"post-validation","classCode":"hold","errnoCode":None,"holdCode":"selected-child-nonzero"}
            and type(h.get("validSamples")) is int and 0<h["validSamples"]<=6000
            and n("postAvailable")>=5*1024**3 and n("initialAvailable")>=5*1024**3
            and 0<=n("peakRSS")<=n("peakVSZ")<=384*MIB
            and 0<=n("maxGapNs")<=100000000 and 0<=n("maxAcquisitionNs")<=100000000
            and 0<=n("maxPollWaitNs")<=100000000 and 0<=n("maxWakeLatenessNs")<=100000000
            and 0<=n("childObservedWallNs")<=120*10**9
            and 0<=n("initialAvailable")-min(n("minObservedAvailableIncludingInitial"),n("postAvailable"))<=896*MIB)
def accepted_negative_telemetry(B,h):
    # Only observed numeric/null and the exact V4 fixed transition projection.
    # The caller has already joined saved and emitted controls + all release
    # predicates. Missing or malformed evidence is H, never a guessed sample.
    need(negative_syntax_release(h),"syntax-telemetry-evidence")
    numbers=("validSamples","sampleAttempts","waitObservations","allowedCPUCount","monitorCPU","childCPU",
             "peakRSS","peakVSZ","initialAvailable","minObservedAvailableIncludingInitial","postAvailable",
             "maxGapNs","maxAcquisitionNs","maxPollWaitNs","maxWakeLatenessNs","childObservedWallNs")
    t={}
    for k in numbers:
        n=h.get(k);need(type(n) is int and 0<=n<2**63,"syntax-telemetry-evidence");t[k]=n
    cpus=h.get("allowedCPUIds")
    need(type(cpus) is list and 4<=len(cpus)<=4096 and all(type(n) is int and 0<=n<2**31 for n in cpus)
         and len(set(cpus))==len(cpus)==t["allowedCPUCount"] and t["monitorCPU"]!=t["childCPU"]
         and t["monitorCPU"] in cpus and t["childCPU"] in cpus,"syntax-telemetry-evidence")
    t["allowedCPUIds"]=list(cpus)
    need(t["validSamples"]<=t["sampleAttempts"]<=B.MAX_ROWS and t["waitObservations"]<=B.MAX_ROWS,
         "syntax-telemetry-evidence")
    for k in ("firstDirectWaitRC","releaseRC"):t[k]=h[k]
    for k in ("selectedStartAttempted","parentReceivedPopen","directOwnedWaitKnown","pidfdReadyObserved"):
        t[k]=h[k]
    for k in ("originalFailure","secondaryFailure","cleanupFailure"):t[k]=h[k]
    t["localReleaseControlSaved"]=True
    t["exactSavedAndEmittedControlRejoined"]=True
    need("exitTransition" in h,"syntax-telemetry-evidence")
    z=h["exitTransition"]
    if z is None:
        t["exitTransition"]=None
        return t
    numeric_keys=("priorValidSamples","incompleteAttemptIndex","lastValidStartOffsetNs","lastValidCompletionOffsetNs",
                  "scheduledDueOffsetNs","sameScheduledIntervalNs","attemptStartOffsetNs","deadlineOffsetNs",
                  "readyObservedOffsetNs","settlementWaitNs","pollTimeoutMs","eventMask","finalStopObservedOffsetNs",
                  "firstOwnedWaitCompletionOffsetNs")
    bool_keys=("incompleteAttemptNotCounted","sameSelectedPidfd","compilerAnchorRejoined")
    required=set(numeric_keys)|set(bool_keys)|{"trigger"}
    need(type(z) is dict and (set(z)==required or set(z)==required|{"terminalIdentityObservation"}),
         "syntax-telemetry-evidence")
    result={}
    for k in numeric_keys:
        n=z[k];need(type(n) is int and 0<=n<2**63,"syntax-telemetry-evidence");result[k]=n
    for k in bool_keys:
        need(z[k] is True,"syntax-telemetry-evidence");result[k]=True
    trigger=monitor_projection(B,{"originalFailure":z["trigger"]}).get("originalFailure")
    need(type(trigger) is dict and enc(trigger)==enc(z["trigger"]),"syntax-telemetry-evidence")
    result["trigger"]=trigger
    if "terminalIdentityObservation" in z:
        literal={"state":"Z","exactFullIdentityRejoined":True,"samePidfdPidRejoined":True,"sameChildAffinityRejoined":True}
        need(enc(z["terminalIdentityObservation"])==enc(literal),"syntax-telemetry-evidence")
        result["terminalIdentityObservation"]=literal
    t["exitTransition"]=result
    return t

def parse_nm(raw,archive):
    # Exact chosen SDK libc only; reject unrecognized grammar instead of claiming absence.
    need(type(raw) is bytes and len(raw)<=CAP and type(archive) is str and archive.startswith("/"),"nm-bound")
    counts={n:{} for n in SYMBOLS};rows=0;members=0;in_member=False
    prefixes=(archive,Path(archive).name)
    for ln in raw.decode("utf8").splitlines():
        if not ln.strip():continue
        if ln.endswith(":"):
            name=ln[:-1].strip()
            member=None
            for prefix in prefixes:
                if name.startswith(prefix+"[") and name.endswith("]"):member=name[len(prefix)+1:-1]
                if name.startswith(prefix+"(") and name.endswith(")"):member=name[len(prefix)+1:-1]
            if member is None and re.fullmatch(r"[A-Za-z0-9_.+-]+\.o",name):member=name
            need(member is not None and len(member)<=512 and not member.startswith("/") and "\x00" not in member
                 and all(s not in ("",".","..") for s in member.split("/")),"nm-header")
            members+=1;need(members<=100000,"nm-count");in_member=True;continue
        need(in_member,"nm-member")
        m=re.fullmatch(r"(\S+)\s+([A-Za-z?])\s+([0-9a-fA-F]+)(?:\s+([0-9a-fA-F]+))?\s*",ln)
        need(m is not None and m[2] not in ("U","u"),"nm-grammar")
        rows+=1;need(rows<=100000,"nm-count")
        if m[1] in counts:counts[m[1]][m[2]]=counts[m[1]].get(m[2],0)+1
    need(rows>0 and members>0,"nm-empty")
    return {"selectedArchiveOnly":True,"observedMemberHeaders":members,"observedDefinedSymbolRows":rows,
            "exactSelectedSymbolTypeCounts":counts,"physicalWasmWireOrLinkResolutionProved":False}
def role_result(root,role):
    p=root/"roles"/role/"metadata.json";r=load(p)
    need(r.get("role")==role and r.get("scope")=="public-sdk-metadata-only" and type(r.get("metadataStarts")) is int and r["metadataStarts"] in (0,1),"role-proof")
    return r
def full_role_usage(rr):
    # Exact superset of V4 output_cap: its direct out<=16, six controls,
    # regular/per-file/total bounds; additionally count generated probe and
    # entire scratch tree once. Any unknown/raced path is H.
    need(rr.resolve(strict=True)==rr and rr.is_dir(),"role-output")
    total=0;seen=0
    def visit(q,allow_dir=False,probe=False):
        nonlocal total,seen
        seen+=1;need(seen<=128,"role-output")
        st=q.lstat()
        if stat.S_ISDIR(st.st_mode):
            need(allow_dir,"role-output");return True
        need(stat.S_ISREG(st.st_mode) and 0<=st.st_size<=16*MIB,"role-output")
        if probe:need(st.st_size<=2048,"role-output")
        total+=st.st_size;need(total<=ROLE_CAP,"role-output-role-cap")
        return False
    names=set();scratch=[]
    for q in rr.iterdir():
        n=q.name;need(n not in names and n in CONTROL_NAMES|{"out","tmp","probe.cc"},"role-output")
        names.add(n)
        if n=="out":
            need(visit(q,True),"role-output")
            for i,child in enumerate(q.iterdir()):
                need(i<16,"role-output");visit(child)
        elif n=="tmp":
            need(visit(q,True),"role-output");scratch.append((q,0))
        else:visit(q,probe=(n=="probe.cc"))
    need({"out","tmp"}<=names,"role-output")
    while scratch:
        q,depth=scratch.pop();need(depth<=8,"role-output")
        for child in q.iterdir():
            if visit(child,True):scratch.append((child,depth+1))
    return total,seen
def aggregate_roles(root):
    roles=root/"roles";need(roles.resolve(strict=True)==roles and roles.is_dir(),"role-output")
    total=0;seen=0;by={}
    for rr in roles.iterdir():
        need(rr.name in ROLES and rr.name not in by and rr.resolve(strict=True)==rr and rr.is_dir(),"role-output")
        size,n=full_role_usage(rr);by[rr.name]=size;total+=size;seen+=n
        need(seen<=128 and total<=AGGREGATE_CAP,"role-output-aggregate")
    return total,by
def reserve_role(old):
    need(type(old) is int and 0<=old and old+ROLE_CAP<=AGGREGATE_CAP,"role-output-reservation")
def bind_role_output_cap(B,root,rr):
    need(B.MAX_OUTPUT==ROLE_CAP and B.MAX_FILE==16*MIB,"guard-drift")
    def selected(local):
        need(local==rr,"role-output")
        try:
            _,by=aggregate_roles(root)
            need(rr.name in by,"role-output")
            return by[rr.name]
        except Hold as e:
            # Preserve the exact V4 fixed output failure vocabulary.
            raise B.Hold("output-total" if e.args and e.args[0] in ("role-output-role-cap","role-output-aggregate") else "output-file") from None
    # V4 run_once/output_precharge/save_output call this exact stronger
    # complete live cap in the selected role, not only a final wrapper scan.
    B.output_cap=selected
def emit(B,rr,role,starts,**fields):
    result={"role":role,"scope":"public-sdk-metadata-only","metadataStarts":starts,
            "nativeObjectStarts":0,"linkStarts":0,"guestStarts":0,**fields}
    B.save_output(rr,"metadata.json",result)
    B.output_cap(rr);print(json.dumps(result,sort_keys=True),flush=True)
def rejoin_selected(sdk,row,cap):
    need(type(row) is dict,"sdk-role")
    q=sdk/row["relativeCanonicalPath"]
    need(q.resolve(strict=True)==q and q.is_relative_to(sdk) and reg(q)==row["stat9"] and
         0<int(row["stat9"][6])<=cap,"sdk-stat")
    return q
def probe(root,role):
    root_check(root);need(role in ROLES,"role")
    B=base();B.install_policy(False)
    auth=load(root/"gate-authority.json")
    need(auth.get("schema")=="lx.public-sdk-platform-gate-authority/v1","authority")
    prior,_=aggregate_roles(root);reserve_role(prior)
    rr=root/"roles"/role
    need(not os.path.lexists(rr),"fresh-role")
    rr.mkdir(mode=0o700);(rr/"out").mkdir(mode=0o700);(rr/"tmp").mkdir(mode=0o700)
    bind_role_output_cap(B,root,rr)
    B.guard(rr,True);B.output_cap(rr)
    sdk=root/"src"/SDK_PATH
    if role!="macro":
        macro=role_result(root,"macro");need(macro.get("status")=="observed-target-macros","macro-gate")
    if role in ("pthread","dlfcn"):
        if not macro["observed"]["pthreadHeader" if role=="pthread" else "dlfcnHeader"]:
            emit(B,rr,role,0,status="header-absent-in-stock-preprocessor",declarationAccepted=False,providerProved=False);return
    if role=="libc":
        p=role_result(root,"pthread");q=role_result(root,"dlfcn")
        if not (p.get("declarationAccepted") is True or q.get("declarationAccepted") is True):
            emit(B,rr,role,0,status="not-selected-no-positive-declaration",providerProved=False);return
        if auth["libc"] is None or auth["nm"] is None:
            emit(B,rr,role,0,status="selected-sdk-file-unavailable",providerProved=False);return
        tool=rejoin_selected(sdk,auth["nm"],64*MIB);archive=rejoin_selected(sdk,auth["libc"],32*MIB)
        need(archive.name=="libc.a" and B.file_pin(archive,32*MIB)==auth["libc"]["pin"] and reg(archive)==auth["libc"]["stat9"],"libc-pin")
        afd=os.open(archive,os.O_RDONLY|os.O_NOFOLLOW)
        try:need(stamp(os.fstat(afd))==auth["libc"]["stat9"] and os.pread(afd,8,0)==b"!<arch>\n","libc-ar-magic")
        finally:os.close(afd)
        B.paths=lambda local:(None,sdk,tool)
        anchor=B.pinned_compiler_anchor(rr,auth["nm"]["pin"])
        arg=[str(tool),"--defined-only","--extern-only","--format=posix",str(archive)]
        t=B.run_once(rr,arg,"metadata",anchor)
        need(reg(archive)==auth["libc"]["stat9"] and t["starts"]==1 and t["rc"]==0,"nm-release")
        raw=B.read_small(rr/"out/metadata.stdout",CAP)
        emit(B,rr,role,1,status="selected-libc-nm-observed",observed=parse_nm(raw,str(archive)),telemetry=t,providerProved=False)
        return
    clang=rejoin_selected(sdk,auth["clang"],2*MIB);_,recipe=B.public_inputs()
    need(auth["clang"]["pin"]==recipe.SDK_COMPILER,"compiler-pin")
    source=rr/"probe.cc"
    payload={"macro":MACRO_SOURCE,"pthread":PTHREAD_SOURCE,"dlfcn":DLFCN_SOURCE}[role]
    need(len(payload)<=2048,"probe-cap");write(source,payload);sp=reg(source)
    B.paths=lambda local:(source,sdk,clang)
    anchor=B.pinned_compiler_anchor(rr,recipe.SDK_COMPILER)
    argv=[str(clang),"--driver-mode=g++","--target=wasm32-wasip1","--sysroot="+str(sdk/"share/wasi-sysroot"),
          *recipe.FLAGS_BEFORE_INCLUDE,"--no-default-config","-resource-dir",str(sdk/"lib/clang/23"),
          *recipe.FLAGS_AFTER_RESOURCE,"-x","c++"]
    argv+=["-E","-P",str(source)] if role=="macro" else ["-fsyntax-only",str(source)]
    if role=="macro":
        t=B.run_once(rr,argv,"metadata",anchor)
    else:
        capture=BoundedMonitorCapture()
        try:
            with contextlib.redirect_stdout(capture):
                t=B.run_once(rr,argv,"metadata",anchor)
        except Exception as monitor_error:
            # A saved file alone is insufficient: V4 emits a sticky flag after
            # its write+post-cap. Never accept a late recovered cap as evidence.
            try:emitted=emitted_hold(capture)
            except Exception:
                print(json.dumps({"stage":"sdk-syntax-monitor-HOLD","status":"HOLD","control":"unavailable-or-unclassified","noRetry":True},sort_keys=True))
                raise Hold("monitor-emitted-shape") from None
            print(json.dumps({**monitor_projection(B,emitted),"role":role},sort_keys=True),flush=True)
            if not isinstance(monitor_error,B.Hold):raise Hold("monitor-negative-release") from None
            h=rejoin_negative_control(strict_json(B.read_small(rr/"metadata-H.json",CAP)),emitted)
            telemetry=accepted_negative_telemetry(B,h)
            raw=B.read_small(rr/"out/metadata.stderr",CAP)
            observed=syntax_error_classes(raw,role,source)
            need(reg(source)==sp and read(source,len(payload))==payload,"probe-rejoin")
            B.guard(rr,False);B.output_cap(rr)
            emit(B,rr,role,1,status="stock-syntax-negative-H-observed",declarationAccepted=False,
                 providerProved=False,originalMonitorHoldPreserved=True,monitorReleaseControlSaved=True,
                 exactSavedAndEmittedControlRejoined=True,fixedDiagnosticClasses=observed["fixedClasses"],
                 exactPrimaryErrorCount=observed["primaryErrorCount"],
                 actualChildRC=1,directOwnedWaitKnown=True,pidfdReadyObserved=True,telemetry=telemetry)
            return
        need(capture.text()=="","monitor-emitted-shape")
    need(t["starts"]==1 and t["rc"]==0 and reg(source)==sp and read(source,len(payload))==payload,"compiler-release")
    if role=="macro":
        observed=parse_macro(B.read_small(rr/"out/metadata.stdout",2048))
        emit(B,rr,role,1,status="observed-target-macros",observed=observed,telemetry=t)
    else:
        emit(B,rr,role,1,status="stock-syntax-declaration-accepted",declarationAccepted=True,providerProved=False,telemetry=t)
def summary(root):
    root_check(root);B=base();B.install_policy(False)
    aggregate,by=aggregate_roles(root)
    rows=[role_result(root,r) for r in ROLES]
    need(rows[0]["status"]=="observed-target-macros" and sum(r["metadataStarts"] for r in rows)<=4,"summary-scope")
    print(json.dumps({"stage":"public-sdk-platform-metadata-gate","roles":[{"role":r["role"],"status":r["status"],
             "starts":r["metadataStarts"]} for r in rows],"actualMetadataStarts":sum(r["metadataStarts"] for r in rows),
             "nativeObjectStarts":0,"linkStarts":0,"guestStarts":0,"actualCMakeConfigure":0,"physicalProviderWireProved":False,
             "observedAggregateGeneratedRoleBytes":aggregate,"observedGeneratedBytesByRole":by,
             "privateRuntimeOrFormalPass":False},sort_keys=True))
def selftest():
    from types import SimpleNamespace
    B=base();B.selftest()
    pos=neg=0
    def ok(v):
        nonlocal pos
        need(v,"test-positive");pos+=1
    def bad(fn):
        nonlocal neg
        try:fn()
        except (Hold,ValueError,KeyError,FileNotFoundError):neg+=1
        else:raise Hold("test-negative-accepted")
    macro=b"LX_WASI 1\nLX_WASM32 1\nLX_POINTER_BYTES 4\nLX_INT128_BYTES 16\nLX_PTHREAD_HEADER 1\nLX_DLFCN_HEADER 0\n"
    ok(parse_macro(macro)["int128MacroBytes"]==16);ok(parse_macro(macro.replace(b"16",b"0"))["int128MacroBytes"]==0)
    lib="/public/sdk/libc.a";nm=(lib+"[foo.o]:\npthread_atfork T 0 10\ndlopen W 1 4\nother T 2 1\n").encode()
    v=parse_nm(nm,lib);ok(v["exactSelectedSymbolTypeCounts"]=={"pthread_atfork":{"T":1},"dlopen":{"W":1},"dlsym":{},"dlerror":{}})
    source=Path("/public-fixture/generated/probe.cc");prefix=os.fsencode(str(source))
    err=prefix+b":3:37: error: use of undeclared identifier 'pthread_atfork'\n"
    one=b"1 error generated.\n"
    ok(syntax_error_classes(err+one,"pthread",source)=={"fixedClasses":["unavailable-or-incompatible-pthread_atfork"],"primaryErrorCount":1})
    sig=prefix+b":4:10: error: static assertion failed due to requirement 'x': LX_DLSYM_SIGNATURE\n"
    ok(syntax_error_classes(sig+one,"dlfcn",source)=={"fixedClasses":["signature-incompatible-LX_DLSYM_SIGNATURE"],"primaryErrorCount":1})
    ok(syntax_error_classes(err+b"note: unrelated example error: use of undeclared identifier 'not_a_primary'\n"+one,"pthread",source)["primaryErrorCount"]==1)
    h={"stage":"metadata","status":"HOLD","selectedStartAttempted":True,"parentReceivedPopen":True,"directOwnedWaitKnown":True,
       "pidfdReadyObserved":True,"cleanupFailure":None,"secondaryFailure":None,"firstDirectWaitRC":1,"releaseRC":1,"originalFailure":
       {"phase":"post-validation","classCode":"hold","errnoCode":None,"holdCode":"selected-child-nonzero"},"validSamples":2,"postAvailable":6*1024**3,
       "initialAvailable":6*1024**3,"peakRSS":12*MIB,"peakVSZ":20*MIB,"maxGapNs":10000000,"maxAcquisitionNs":1000,
       "maxPollWaitNs":1000,"maxWakeLatenessNs":1000,"childObservedWallNs":100000000,"minObservedAvailableIncludingInitial":6*1024**3-1000,
       "sampleAttempts":3,"waitObservations":2,"allowedCPUCount":4,"allowedCPUIds":[0,1,2,3],"monitorCPU":0,"childCPU":1,"exitTransition":None}
    ok(negative_syntax_release(h))
    good=dict(h,localReleaseControlSaved=True);c=BoundedMonitorCapture()
    c.write(enc(good).decode());ok(rejoin_negative_control(h,emitted_hold(c))==h)
    ok(monitor_projection(B,dict(good,rawPath="/fixture/no-output",rawText="secret-fixture"))["localReleaseControlSaved"] is True and
       "rawPath" not in monitor_projection(B,dict(good,rawPath="/fixture/no-output")))
    tel=accepted_negative_telemetry(B,dict(h,rawPath="/fixture/no-output"))
    ok(tel["allowedCPUIds"]==[0,1,2,3] and tel["validSamples"]==2 and tel["exitTransition"] is None and
       tel["localReleaseControlSaved"] is True and "rawPath" not in tel and "actorWallNs" not in tel)
    transition={"trigger":{"phase":"sample-initial-identity","classCode":"hold","errnoCode":None,
                 "holdCode":"process-identity-zombie"},"priorValidSamples":2,"incompleteAttemptIndex":3,
                "lastValidStartOffsetNs":1,"lastValidCompletionOffsetNs":2,"scheduledDueOffsetNs":3,
                "sameScheduledIntervalNs":2000000,"attemptStartOffsetNs":4,"deadlineOffsetNs":9,
                "readyObservedOffsetNs":5,"settlementWaitNs":1,"pollTimeoutMs":0,"eventMask":1,
                "finalStopObservedOffsetNs":6,"firstOwnedWaitCompletionOffsetNs":7,
                "incompleteAttemptNotCounted":True,"sameSelectedPidfd":True,"compilerAnchorRejoined":True,
                "terminalIdentityObservation":{"state":"Z","exactFullIdentityRejoined":True,
                 "samePidfdPidRejoined":True,"sameChildAffinityRejoined":True}}
    ok(accepted_negative_telemetry(B,dict(h,exitTransition=transition))["exitTransition"]==transition)
    for k,y in (("allowedCPUIds",[0,1,1,3]),("allowedCPUIds",[0,1,2,"private"]),("monitorCPU",1),
                ("sampleAttempts",1),("peakRSS",True),("allowedCPUCount",5),("waitObservations",-1),
                ("exitTransition",{"rawPath":"/fixture/no-output"}),
                ("exitTransition",dict(transition,rawTuple=[1,2,3])),
                ("exitTransition",dict(transition,finalStopObservedOffsetNs="unknown")),
                ("exitTransition",dict(transition,trigger=dict(transition["trigger"],rawText="secret")))):
        bad(lambda k=k,y=y:accepted_negative_telemetry(B,dict(h,**{k:y})))
    missing=dict(h);del missing["exitTransition"];bad(lambda:accepted_negative_telemetry(B,missing))
    for raw in (macro.replace(b"LX_WASI 1",b"LX_WASI 0"),macro.replace(b"LX_POINTER_BYTES 4",b"LX_POINTER_BYTES 8"),
                macro+b"LX_EXTRA 1\n",macro.replace(b"LX_INT128_BYTES 16",b"LX_INT128_BYTES X")):
        bad(lambda raw=raw:parse_macro(raw))
    for raw in (nm.replace(b"foo.o",b"../foo.o"),nm+b"bad row\n",nm.replace(b" T 0",b" U 0"),b"",nm.replace(lib.encode(),b"/outside/libc.a")):
        bad(lambda raw=raw:parse_nm(raw,lib))
    for raw in (b"note: unrelated narrative error: use of undeclared identifier 'pthread_atfork'\n"+one,
                err+b"/other/header.hpp:1:2: fatal error: header missing\n2 errors generated.\n",
                err+prefix+b":3:9: error: unexpected other compiler failure\n2 errors generated.\n",
                err.replace(prefix,b"/different/probe.cc")+one,err.replace(b":3:",b":4:")+one,
                err+b"2 errors generated.\n",err,err+one+b"unexpected tail\n",
                err+prefix+b":3:9: fatal error: text\n2 errors generated.\n",
                b"clang-23: error: unrelated driver failure\n"+one,
                err.replace(b"pthread_atfork",b"unknown_name")+one):
        bad(lambda raw=raw:syntax_error_classes(raw,"pthread",source))
    for k,y in (("directOwnedWaitKnown",False),("pidfdReadyObserved",False),("cleanupFailure",{}),
                ("releaseRC",0),("validSamples",0),("postAvailable",1),("originalFailure",{}),("secondaryFailure",{}),
                ("maxGapNs",100000001),("peakVSZ",385*MIB),("minObservedAvailableIncludingInitial",1)):
        bad(lambda k=k,y=y:rejoin_negative_control(dict(h,**{k:y}),dict(h,**{k:y},localReleaseControlSaved=True)))
    bad(lambda:rejoin_negative_control(h,dict(good,localReleaseControlSaved=False)))
    bad(lambda:rejoin_negative_control(h,dict(good,releaseControlFailure={})))
    bad(lambda:rejoin_negative_control(dict(h,validSamples=3),good))
    bad(lambda:rejoin_negative_control(h,h))
    for raw in (enc(good)+enc(good),b'{"stage":"metadata","stage":"metadata","status":"HOLD"}\n',b"raw compiler text\n"):
        z=BoundedMonitorCapture();z.write(raw.decode());bad(lambda z=z:emitted_hold(z))
    # Fabricated stat-only paths. No actual file, compiler or PIDFD used.
    D=stat.S_IFDIR;F=stat.S_IFREG;L=stat.S_IFLNK
    rootname="/fixture";rolepath=rootname+"/roles/macro"
    def fs(out=16*MIB,tmp=16*MIB-1024,probe=1024):
        return {rootname:(D,0),rootname+"/roles":(D,0),rolepath:(D,0),
                rolepath+"/out":(D,0),rolepath+"/out/log":(F,out),
                rolepath+"/tmp":(D,0),rolepath+"/tmp/spill":(F,tmp),
                rolepath+"/probe.cc":(F,probe)}
    class P:
        def __init__(self,n,tree):self.n=n;self.tree=tree
        @property
        def name(self):return self.n.rsplit("/",1)[-1]
        def __truediv__(self,n):return P(self.n+"/"+n,self.tree)
        def __eq__(self,other):return isinstance(other,P) and other.n==self.n and other.tree is self.tree
        def resolve(self,strict=True):
            if self.n not in self.tree:raise FileNotFoundError(self.n)
            return self
        def is_dir(self):return stat.S_ISDIR(self.lstat().st_mode)
        def lstat(self):
            if self.n not in self.tree:raise FileNotFoundError(self.n)
            mode,size=self.tree[self.n];return SimpleNamespace(st_mode=mode,st_size=size)
        def iterdir(self):
            pre=self.n+"/"
            return iter([P(k,self.tree) for k in sorted(self.tree) if k.startswith(pre) and "/" not in k[len(pre):]])
    tree=fs();rr=P(rolepath,tree);root=P(rootname,tree)
    ok(full_role_usage(rr)[0]==ROLE_CAP and aggregate_roles(root)[0]==ROLE_CAP)
    fake=SimpleNamespace(MAX_OUTPUT=ROLE_CAP,MAX_FILE=16*MIB,Hold=Hold)
    bind_role_output_cap(fake,root,rr);ok(fake.output_cap(rr)==ROLE_CAP)
    tree[rolepath+"/tmp/spill"]=(F,16*MIB);bad(lambda:fake.output_cap(rr))
    tree=fs(out=0,tmp=12*MIB,probe=1024);tree[rolepath+"/tmp/b"]=(F,12*MIB);tree[rolepath+"/tmp/c"]=(F,12*MIB)
    bad(lambda:full_role_usage(P(rolepath,tree)))
    for name,mode,size in (("metadata.json",F,1),("unexpected",F,1),("tmp/symlink",L,0),("tmp/socket",stat.S_IFSOCK,0),
                           ("tmp/oversize",F,16*MIB+1),("probe.cc",F,2049)):
        tree=fs();tree[rolepath+"/"+name]=(mode,size);bad(lambda tree=tree:full_role_usage(P(rolepath,tree)))
    tree=fs(out=0,tmp=0,probe=0)
    for i in range(17):tree[rolepath+"/out/f"+str(i)]=(F,0)
    bad(lambda:full_role_usage(P(rolepath,tree)))
    tree=fs();tree[rootname+"/roles/extra"]=(D,0);bad(lambda:aggregate_roles(P(rootname,tree)))
    tree=fs(out=0,tmp=0,probe=0)
    for i in range(128):tree[rolepath+"/tmp/f"+str(i)]=(F,0)
    bad(lambda:aggregate_roles(P(rootname,tree)))
    reserve_role(96*MIB);pos+=1;bad(lambda:reserve_role(96*MIB+1))
    print(json.dumps({"sourceOnlySelftest":True,"positive":pos,"negative":neg,"actualMetadataStarts":0},sort_keys=True))
def main():
    try:
        args=sys.argv[1:]
        if args==["selftest"]:selftest()
        elif len(args)==2 and args[0]=="prepare":prepare(Path(args[1]))
        elif len(args)==3 and args[0]=="probe":probe(Path(args[1]),args[2])
        elif len(args)==2 and args[0]=="summary":summary(Path(args[1]))
        else:raise Hold("cli")
        return 0
    except Exception as e:
        fixed={"source-regular","read-cap","read-stat","write-readback","public-v6-pin","public-v4-monitor-pin","guard-drift",
               "root-identity","fresh-root","official-source-pin","archive-source-rejoin","selected-sdk-missing",
               "selected-sdk-path","selected-sdk-manifest","archive-manifest","sdk-root","public-compiler",
               "macro-cap","macro-grammar","target-macro","syntax-class-input","syntax-diagnostic-grammar","syntax-unclassified-primary","syntax-diagnostic-count","monitor-emitted-cap","monitor-emitted-shape","monitor-sticky-control-H","monitor-saved-emitted-mismatch","monitor-negative-release","syntax-telemetry-evidence","nm-bound","nm-header","nm-count","nm-member",
               "nm-grammar","nm-empty","role-proof","sdk-role","sdk-stat","role","authority","fresh-role","macro-gate",
               "libc-pin","libc-ar-magic","role-output","role-output-role-cap","role-output-aggregate","role-output-reservation","nm-release","compiler-pin","probe-cap","probe-rejoin","compiler-release","summary-scope","cli"}
        code=e.args[0] if isinstance(e,Hold) and len(e.args)==1 and e.args[0] in fixed else "bounded-stage-H"
        print(json.dumps({"stage":"sdk-gate-HOLD","code":code,"noRetry":True,"nativeObjectStarts":0,"linkStarts":0,"guestStarts":0},sort_keys=True))
        return 2
if __name__=="__main__":sys.exit(main())
