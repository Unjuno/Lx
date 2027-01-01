#!/usr/bin/env python3
"""One public-only, guarded Float16 object experiment; no link or guest."""
import ctypes
import hashlib
import importlib.util
import json
import os
import posixpath
from pathlib import Path, PurePosixPath
import re
import resource
import select
import shlex
import signal
import stat
import subprocess
import sys
import tarfile
import time
import urllib.parse
import urllib.request

REPO = Path(__file__).resolve().parents[3]
RECIPES = REPO / "sites/l1/gpt-sites-runtime/recipes"
RECIPE = RECIPES / "arrow-stock-builder-wasip1"
PARSER = RECIPES / "pyscf-ordinary-h2/verify.py"
BLOB = {
    RECIPE / "recipe.json": "6d3e43497262e07665f6d3a06a337638fe2c680c",
    RECIPE / "prepare.py": "000e610455e05fed64bf3aa47f718a96dc734748",
    PARSER: "4fd74576830bda395675bdef3f1a53194265eff0",
}
URLS = (
    "https://archive.apache.org/dist/arrow/arrow-20.0.0/apache-arrow-20.0.0.tar.gz",
    "https://github.com/WebAssembly/wasi-sdk/releases/download/wasi-sdk-34/wasi-sdk-34.0-x86_64-linux.tar.gz",
)
HOSTS = {"archive.apache.org", "github.com", "release-assets.githubusercontent.com",
         "objects.githubusercontent.com"}
ROOTS = ("apache-arrow-20.0.0", "wasi-sdk-34.0-x86_64-linux")
ROLE = "cpp/src/arrow/util/float16.cc"
# Itanium encoding of the public C++ spelling arrow::util::Float16::ToFloat() const.
SYMBOL = "_ZNK" + "".join(str(len(x)) + x for x in ("arrow","util","Float16","ToFloat")) + "Ev"
# wasm32 implicit this pointer and C++ float result; compare actual physical wire.
WIRE = [[0x7f], [0x7d]]
MIB = 1024**2
PROTECTED = 5 * 1024**3
HARD = 384 * MIB
PARENT = 128 * MIB
ENVELOPE = 896 * MIB
INTERNAL = PROTECTED + ENVELOPE
FRESH = INTERNAL + 16 * MIB
TYPED_PROTECTED = 11 << 29
TYPED_ENVELOPE = 640 * MIB
TYPED_INTERNAL = TYPED_PROTECTED + TYPED_ENVELOPE
TYPED_FRESH = TYPED_INTERNAL + 16*MIB
MAX_ROWS = 6000
MAX_OUTPUT = 32*MIB
MAX_OBJECT = MIB
MAX_METADATA = 256 * 1024
MAX_FILE = 16 * MIB
MAX_GAP = 100_000_000
FAST = 2_000_000
SLOW = 25_000_000
FIRST = 1_000_000_000
# This candidate is for one owned process only, never a process family.
PAUSE_MAX_STATE_OBSERVATIONS=128
PAUSE_WAIT_STEP_NS=100_000
PAUSE_LIVE_STATES=frozenset(("R","S","D","I"))
PAUSE_STATS={}
class Hold(Exception):
    pass

class InitialZombie(Hold):
    # Exact selected PIDFD/identity/affinity already rejoined by actor_sample.
    pass

# Fixed public diagnostic vocabulary only. Never serialize exception text,
# traceback, filename, args of foreign exceptions, stderr, or argv.
PHASES=frozenset(["entry","unknown","prepare-entry","probe-entry","compile-entry","prove-entry","probe-preflight","native-preflight","child-preflight","child-marker","compiler-anchor-preflight","compiler-anchor-prestart","exit-anchor-rejoin","exit-settlement-window","exit-pidfd-settle","child-spawn","parent-hard-limit","pidfd-open","pidfd-poll-register","initial-child-identity","monitor-live","sample-initial-identity","sample-fdinfo-affinity","sample-zombie-fdinfo-affinity","sample-executable","sample-process-executable","sample-compiler-executable","sample-status","sample-statm","sample-prlimit","sample-guard","sample-output-cap","sample-pause-preflight","sample-pause-stop-request","sample-pause-stop-observe","sample-pause-stopped-guard","sample-pause-post-snapshot","sample-pause-resume-request","sample-pause-resume-observe","sample-pause-final","sample-second-identity","sample-acquisition","sample-exit-readiness","sample-commit","absolute-wait","exit-gap-wall","child-wait","post-guard","post-output-cap","post-validation","release-wait","release-pidfd","release-close","release-verify","release-control-save","metadata-expansion","metadata-control-save","native-output-check","native-control-save"])
SAFE_HOLD_CODES=frozenset(["exit-ppoll-abi","exit-ppoll-syscall","test-precise-pidfd-poll","pause-deadline","pause-pidfd","pause-identity","pause-state","pause-policy","pause-compiler","pause-attempt-bound","pause-sample-count","test-paused-snapshot","exit-transition-final-stop","exit-transition-owned-wait","test-exit-transition-final-order","compiler-anchor-identity","compiler-anchor-changed","exit-transition-ineligible","exit-transition-context","exit-transition-deadline","exit-transition-not-ready","exit-transition-pidfd","test-exit-transition","test-exit-transition-negative","absolute-wait-bound","acquisition-disk","actor-outer-timeout","actor-wall","actual-code-body","actual-code-extent","archive-absolute-link","archive-expanded-cap","archive-filter","archive-kind-or-duplicate","archive-length","archive-link","archive-link-target","archive-member-cap","archive-parent","archive-path","archive-pin","archive-root","bounded-read","cc1-no-plugin","cc1-operand","cgroup-membership","cgroup-memory-floor","cgroup-path","child-ancestry","child-release-unknown","child-wall","cli","cli-stage","controlled-root","defined-code","dependency-count","dependency-outside-public-archives","dependency-path","dependency-pin","dependency-source","dependency-syntax","dependency-target","disk-floor","download-time","expansion-quote","expansion-size","file-change","file-limit","fresh-log","fresh-root","import-kind","linking-bounds","linking-version","linux-policy","live-decline","manifest-shape","memory-dynamic","memory-fields","memory-floor","metadata-fresh","metadata-produced-native","metadata-rejoin","metadata-start-count","missing-output","monitor-affinity","monitor-affinity-live","monitor-deadline","monitor-gap","native-fresh","native-start-count","negative-test-accepted","no-sample-or-exit-gap","official-role","one-cc1-object","one-expansion","one-start","output-file","output-file-count","output-name","output-total","parent-death-policy","parent-hard-limit","pidfd-affinity","policy-architecture","policy-readback","poll-clock","post-decline","process-executable","process-file-cap","inventory-wrapper-required","inventory-root","inventory-directory","inventory-name","inventory-entry","inventory-unknown-disappearance","inventory-fixed-change","inventory-unstable","inventory-cap","inventory-deadline","inventory-type","inventory-close","process-identity","process-identity-mismatch","process-identity-zombie","test-zombie-transition","process-memory","process-policy","public-compiler","public-recipe-blob","public-recipe-shape","public-url","read-change","regular-file-limit","runner-cpu","sample-acquisition","sample-row-cap","selected-child-nonzero","strong-code-wire","symbol-flags-rejoin","symbol-kind","test-child-wall","test-count","test-disk","test-one-expansion","test-output-cap","test-schedule","test-strong","test-typed","test-typed-disk","test-diagnostic-classes","test-original-sticky","test-diagnostic-bound","test-safe-hold","typed-affinity","typed-decline","typed-decline-final","typed-resource","typed-resource-final","unexpected-bounded-stage-failure","unique-strong-before-filter"])
SAFE_ERRNO=frozenset((1,2,3,4,5,9,11,12,13,16,22,24,28,38,110))
CURRENT_PHASE="entry"
ORIGINAL_FAILURE=None
SECONDARY_FAILURE=None
LAST_CHILD_SUMMARY=None
EXIT_SETTLEMENT_OBSERVATION=None

def set_phase(name):
    global CURRENT_PHASE
    CURRENT_PHASE=name if name in PHASES else "unknown"

def reset_child_diagnostics():
    global ORIGINAL_FAILURE,SECONDARY_FAILURE,LAST_CHILD_SUMMARY,EXIT_SETTLEMENT_OBSERVATION
    ORIGINAL_FAILURE=SECONDARY_FAILURE=LAST_CHILD_SUMMARY=EXIT_SETTLEMENT_OBSERVATION=None
    set_phase("child-preflight")

def safe_hold_code(e):
    candidate=e.args[0] if isinstance(e,Hold) and len(e.args)==1 else None
    return candidate if type(candidate) is str and candidate in SAFE_HOLD_CODES else "hold-unclassified"

def diagnostic(e, phase=None):
    p=CURRENT_PHASE if phase is None else phase
    p=p if type(p) is str and p in PHASES else "unknown"
    if isinstance(e,Hold): kind="hold"
    elif isinstance(e,FileNotFoundError): kind="file-not-found"
    elif isinstance(e,ProcessLookupError): kind="process-lookup"
    elif isinstance(e,PermissionError): kind="permission"
    elif isinstance(e,(TimeoutError,subprocess.TimeoutExpired)): kind="timeout"
    elif isinstance(e,UnicodeError): kind="unicode"
    elif isinstance(e,ValueError): kind="value"
    elif isinstance(e,KeyError): kind="key"
    elif isinstance(e,IndexError): kind="index"
    elif isinstance(e,OSError): kind="os"
    else: kind="other"
    n=e.errno if isinstance(e,OSError) else None
    return {"phase":p,"classCode":kind,
            "errnoCode":n if type(n) is int and n in SAFE_ERRNO else None,
            "holdCode":safe_hold_code(e) if kind=="hold" else None}

def remember_failure(e,phase=None):
    global ORIGINAL_FAILURE
    if ORIGINAL_FAILURE is None:
        ORIGINAL_FAILURE=diagnostic(e,phase)
    return ORIGINAL_FAILURE

def need(test, code):
    if not test:
        raise Hold(code)

def pin(data):
    return {"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()}

def file_pin(p, limit=512*MIB):
    st = p.lstat()
    need(stat.S_ISREG(st.st_mode) and st.st_size <= limit, "regular-file-limit")
    h = hashlib.sha256()
    n = 0
    fd = os.open(p, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        fst = os.fstat(fd)
        need((fst.st_dev, fst.st_ino, fst.st_size, fst.st_mtime_ns) ==
             (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns), "file-change")
        with os.fdopen(fd, "rb", closefd=False) as f:
            while True:
                b = f.read(65536)
                if not b: break
                n += len(b)
                need(n <= limit, "file-limit")
                h.update(b)
        e = os.fstat(fd)
        need((e.st_size,e.st_mtime_ns,e.st_ctime_ns) ==
             (fst.st_size,fst.st_mtime_ns,fst.st_ctime_ns) and n == fst.st_size, "file-change")
    finally:
        os.close(fd)
    return {"bytes":n,"sha256":h.hexdigest()}

def read_small(p, limit):
    st = p.lstat()
    need(stat.S_ISREG(st.st_mode) and st.st_size <= limit, "bounded-read")
    fd = os.open(p, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        f = os.fstat(fd)
        need((f.st_dev,f.st_ino,f.st_size,f.st_mtime_ns)==
             (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns), "read-change")
        with os.fdopen(fd,"rb",closefd=False) as stream:
            b = stream.read(limit+1)
        e=os.fstat(fd)
        need(len(b)==f.st_size and len(b)<=limit and
             (e.st_size,e.st_mtime_ns,e.st_ctime_ns)==(f.st_size,f.st_mtime_ns,f.st_ctime_ns), "read-change")
        return b
    finally:
        os.close(fd)

def enc(x):
    return (json.dumps(x, sort_keys=True, separators=(",", ":")) + "\n").encode()

def save(p, x):
    with p.open("xb") as f:
        f.write(enc(x))

def load(p, limit=MAX_METADATA):
    return json.loads(read_small(p, limit))

def public_source(p):
    b = read_small(p, MAX_METADATA)
    sha = hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
    need(sha == BLOB[p], "public-recipe-blob")
    return b

def public_module(p):
    b = public_source(p)
    spec = importlib.util.spec_from_file_location("lx_public_" + p.parent.name.replace("-","_"), p)
    mod = importlib.util.module_from_spec(spec)
    exec(compile(b, str(p), "exec"), mod.__dict__)
    return mod

def public_inputs():
    r = json.loads(public_source(RECIPE/"recipe.json"))
    need(r["target"]=="wasm32-wasip1" and r["stage"]=="compile-only" and
         len(r["publicInputs"])==2, "public-recipe-shape")
    p = public_module(RECIPE/"prepare.py")
    return r["publicInputs"],p

class Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        public_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)

def public_url(url):
    u=urllib.parse.urlsplit(url)
    need(u.scheme=="https" and u.hostname in HOSTS and
         not u.username and not u.password and u.port in (None,443), "public-url")

def download(url, dst, expect):
    public_url(url)
    # No proxy/credential input; the two exact public archives are the only requests.
    op=urllib.request.build_opener(urllib.request.ProxyHandler({}),Redirect())
    deadline=time.monotonic()+180
    h=hashlib.sha256(); n=0
    with op.open(url, timeout=20) as r, dst.open("xb") as f:
        public_url(r.geturl())
        while True:
            need(time.monotonic()<deadline,"download-time")
            b=r.read(65536)
            if not b: break
            n+=len(b)
            need(n<=expect["archiveBytes"],"archive-length")
            h.update(b); f.write(b)
    need(n==expect["archiveBytes"] and h.hexdigest()==expect["sha256"],"archive-pin")

def relative_member(name, root):
    q=PurePosixPath(name)
    need(not q.is_absolute() and q.parts and q.parts[0]==root and
         ".." not in q.parts and "." not in q.parts and "\\" not in name and
         "\x00" not in name and str(q)==name.rstrip("/"),"archive-path")
    return q

def extract(archive, dest, root, arrow):
    # Exact complete archive verified before extraction. Only public source tree / SDK.
    manifest={}; records={}; total=0; count=0
    with tarfile.open(archive,"r:gz") as tf:
        for m in tf:
            count+=1
            need(count<=100000 and m.size>=0 and m.size<=512*MIB,"archive-member-cap")
            q=relative_member(m.name,root)
            rel="/".join(q.parts[1:])
            if arrow and not (rel=="cpp" or rel=="cpp/src" or
                              rel.startswith("cpp/src/")):
                continue
            need(m.name not in records and (m.isdir() or m.isreg() or m.issym() or m.islnk()),
                 "archive-kind-or-duplicate")
            if m.issym() or m.islnk():
                need(not PurePosixPath(m.linkname).is_absolute(),"archive-absolute-link")
                target=posixpath.normpath(posixpath.join(posixpath.dirname(m.name),m.linkname)
                                         if m.issym() else m.linkname)
                relative_member(target,root)
            if len(q.parts)>1:
                need((dest/m.name).parent.resolve().is_relative_to(dest/root),"archive-parent")
            records[m.name]=m
            total+=m.size
            need(total<=2048*MIB,"archive-expanded-cap")
            # Python3.12 data_filter rejects paths/links escaping dest, special files.
            filtered=tarfile.data_filter(m,str(dest))
            need(filtered is not None,"archive-filter")
            tf.extract(filtered,path=dest,filter="data")
            p=dest/m.name
            if m.isreg():
                manifest[rel]=file_pin(p)
    base=dest/root
    need(base.is_dir() and not base.is_symlink(),"archive-root")
    # Links must resolve into this exact archive. All regular bytes pinned before use.
    for name,m in records.items():
        if m.issym() or m.islnk():
            p=(dest/name).resolve(strict=True)
            need(p.is_relative_to(base),"archive-link")
            if p.is_file():
                r=str(p.relative_to(base))
                need(r in manifest,"archive-link-target")
    return manifest

def mem():
    d={}
    with open("/proc/meminfo") as f:
        for line in f:
            k,_,v=line.partition(":")
            if k in ("MemTotal","MemAvailable"):
                d[k]=int(v.split()[0])*1024
    need(set(d)=={"MemTotal","MemAvailable"},"memory-fields")
    total,available=d["MemTotal"],d["MemAvailable"]
    # Standard runners can expose cgroup v2. A finite cap is an extra guard,
    # never a substitute for the host-global current protections.
    cg_total=None; cg_available=None
    cgroup=Path("/sys/fs/cgroup")
    if (cgroup/"cgroup.controllers").exists():
        raw=Path("/proc/self/cgroup").read_text().splitlines()
        rows=[x.split(":",2)[2] for x in raw if x.startswith("0::")]
        need(len(rows)==1,"cgroup-membership")
        q=(cgroup/rows[0].lstrip("/")).resolve()
        need(q.is_relative_to(cgroup),"cgroup-path")
        while True:
            if q==cgroup and not (q/"memory.max").exists(): break
            limit=(q/"memory.max").read_text().strip()
            if limit!="max":
                cap=int(limit); usage=int((q/"memory.current").read_text())
                left=max(0,cap-usage)
                cg_total=cap if cg_total is None else min(cg_total,cap)
                cg_available=left if cg_available is None else min(cg_available,left)
            if q==cgroup: break
            q=q.parent
    return total,available,cg_total,cg_available

def disk(p):
    st=p.stat()
    v=os.statvfs(p)
    return st.st_dev,v.f_bavail*v.f_frsize

def disk_ok(w,t,fresh,typed=False):
    wf=1025*MIB if fresh else 1024*MIB
    tf=528*MIB if typed else 544*MIB if fresh else 512*MIB
    if w[0]==t[0]:
        return min(w[1],t[1])>=wf+tf
    return w[1]>=wf and t[1]>=tf

def memory_ok(m, fresh, typed=False, external=True):
    total,avail,ct,ca=m
    protected=TYPED_PROTECTED if typed else PROTECTED
    envelope=TYPED_ENVELOPE if typed else ENVELOPE
    floor=protected+envelope+(16*MIB if external else 0) if fresh else protected
    need(0<avail<=total and avail>=floor,"memory-floor")
    # Native ongoing dynamic check is an additional conservative check;
    # typed dynamic check is required at every stage.
    need(total-avail+envelope<=protected,"memory-dynamic")
    if ca is not None:
        need(ca>=floor and ct is not None and ct>0,"cgroup-memory-floor")

def guard(root, fresh, typed=False, external=True):
    m=mem()
    memory_ok(m,fresh,typed,external)
    need(disk_ok(disk(root),disk(root/"tmp"),fresh,typed),"disk-floor")
    return m[1]

def output_cap(root,deadline_ns=None):
    # V5 public whole-archive adapter must install its exact anchored
    # descriptor inventory before any selected child. No old path-scan
    # fallback or stand-alone unreviewed actor is permitted.
    raise Hold("inventory-wrapper-required")

def output_precharge(total,n):
    need(0<=total<=MAX_OUTPUT and 0<=n<=MAX_FILE and total+n<=MAX_OUTPUT,"output-total")
    return total+n

def save_output(root,name,x):
    need(name in ("argv.json","metadata.json","native.json","typed.json","metadata-H.json","native-H.json"),"output-name")
    b=enc(x)
    output_precharge(output_cap(root),len(b))
    with (root/name).open("xb") as f: f.write(b)
    return output_cap(root)

def child_wall_ok(begin,stop):
    return 0<=stop-begin<=120*10**9

def kill_signal(signum,frame):
    raise Hold("actor-outer-timeout")

def prepare(root):
    need(not root.exists() and not root.is_symlink(),"fresh-root")
    original=set(os.sched_getaffinity(0))
    need(len(original)>=4 and os.uname().machine=="x86_64","runner-cpu")
    root.mkdir(mode=0o700)
    (root/"tmp").mkdir(mode=0o700); (root/"src").mkdir(mode=0o700)
    (root/"out").mkdir(mode=0o700)
    need(disk(root)[1]>=4*1024**3,"acquisition-disk")
    guard(root,True)
    inputs,p=public_inputs()
    archives=[]
    for i,(url,r) in enumerate(zip(URLS,inputs)):
        dst=root/("archive"+str(i)+".tar.gz")
        download(url,dst,r)
        archives.append(dst)
        guard(root,True)
    # Both complete public archives are verified; no kernel network from here.
    install_policy(False)
    manifests=[]
    for i,dst in enumerate(archives):
        manifests.append(extract(dst,root/"src",ROOTS[i],i==0))
        need(disk(root)[1]>=2*1024**3,"acquisition-disk")
        guard(root,True)
    src,sdk,compiler=paths(root)
    need(ROLE in manifests[0] and file_pin(src)==manifests[0][ROLE],"official-role")
    need("bin/clang-23" in manifests[1] and
         file_pin(compiler)==manifests[1]["bin/clang-23"]==p.SDK_COMPILER,"public-compiler")
    save(root/"manifest.json",manifests)
    print(json.dumps({"stage":"public-acquisition","verifiedArchives":2,
                      "publicSource":manifests[0][ROLE],"compiler":p.SDK_COMPILER,
                      "sourceManifestFiles":len(manifests[0]),"sdkManifestFiles":len(manifests[1])},
                     sort_keys=True))

def paths(root):
    src=root/"src"/ROOTS[0]/ROLE
    sdk=root/"src"/ROOTS[1]
    return src,sdk,sdk/"bin/clang-23"

def command(root):
    _,p=public_inputs()
    src,sdk,clang=paths(root)
    obj=root/"out"/"float16.o"; dep=root/"out"/"float16.d"
    base=[str(clang),"--driver-mode=g++","--target=wasm32-wasip1",
          "--sysroot="+str(sdk/"share/wasi-sysroot"),*p.FLAGS_BEFORE_INCLUDE,
          "-I"+str(root/"src"/ROOTS[0]/"cpp/src"),"--no-default-config",
          "-resource-dir",str(sdk/"lib/clang/23"),*p.FLAGS_AFTER_RESOURCE,
          "-o",str(obj),"-c",str(src),"-MD","-MF",str(dep),"-MT",str(obj)]
    return base

def fresh_cpu():
    cpus=sorted(os.sched_getaffinity(0))
    need(len(cpus)>=4 and os.uname().machine=="x86_64","runner-cpu")
    return cpus[0],cpus[1],cpus

def clean_env(root):
    return {"PATH":"/usr/bin:/bin","HOME":str(root),"TMPDIR":str(root/"tmp"),
            "LANG":"C","LC_ALL":"C","TZ":"UTC"}

def limits_parent():
    resource.setrlimit(resource.RLIMIT_AS,(PARENT,HARD))
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))

def install_policy(deny_process):
    # Public Linux x86_64 policy, fail closed. Parent stages deny network
    # and io_uring; actual compiler and typed proof additionally deny clone.
    need(os.uname().machine=="x86_64","policy-architecture")
    class Filter(ctypes.Structure):
        _fields_=[("code",ctypes.c_ushort),("jt",ctypes.c_ubyte),
                  ("jf",ctypes.c_ubyte),("k",ctypes.c_uint32)]
    class Program(ctypes.Structure):
        _fields_=[("len",ctypes.c_ushort),("filter",ctypes.POINTER(Filter))]
    KILL=0x80000000; ALLOW=0x7fff0000; ERRNO=0x00050001
    denied=(41,42,43,44,45,46,47,48,49,50,51,52,53,54,55,
            288,299,307,425,426,427)
    if deny_process:
        denied+=(56,57,58,435)
    rows=[(0x20,0,0,4),(0x15,1,0,0xc000003e),(0x06,0,0,KILL),
          (0x20,0,0,0),(0x35,0,1,0x40000000),(0x06,0,0,KILL)]
    for n in denied:
        rows.extend([(0x15,0,1,n),(0x06,0,0,ERRNO)])
    rows.append((0x06,0,0,ALLOW))
    filt=(Filter*len(rows))(*(Filter(*x) for x in rows))
    prog=Program(len(rows),filt)
    libc=ctypes.CDLL(None,use_errno=True)
    need(libc.prctl(38,1,0,0,0)==0 and libc.prctl(22,2,ctypes.byref(prog),0,0)==0,
         "linux-policy")
    status=dict(line.split(":",1) for line in Path("/proc/self/status").read_text().splitlines() if ":" in line)
    need(status.get("Seccomp","").strip()=="2" and status.get("NoNewPrivs","").strip()=="1",
         "policy-readback")

def child_policy(cpu,parent):
    libc=ctypes.CDLL(None,use_errno=True)
    # Parent death sends SIGKILL; rejoin ppid after installing the protection.
    need(libc.prctl(1,signal.SIGKILL,0,0,0)==0 and os.getppid()==parent,"parent-death-policy")
    os.sched_setaffinity(0,{cpu})
    os.setsid()
    resource.setrlimit(resource.RLIMIT_AS,(HARD,HARD))
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    resource.setrlimit(resource.RLIMIT_FSIZE,(MAX_FILE,MAX_FILE))
    resource.setrlimit(resource.RLIMIT_CPU,(120,120))
    install_policy(True)

def proc_identity(pid):
    s=Path("/proc")/str(pid)
    raw=(s/"stat").read_text()
    tail=raw[raw.rindex(")")+2:].split()
    return (int(tail[19]),int(tail[1]),int(tail[2]),int(tail[3])),tail[0]

def compiler_anchor(root):
    # Stat-only rejoin of the one public SDK compiler, no object/body replay.
    _,sdk,p=paths(root)
    st=p.lstat()
    exact=p.resolve(strict=True)
    same=exact.stat()
    def stat9(x):
        return (x.st_dev,x.st_ino,x.st_mode,x.st_uid,x.st_gid,x.st_nlink,
                x.st_size,x.st_mtime_ns,x.st_ctime_ns)
    need(exact.is_relative_to(sdk) and stat.S_ISREG(st.st_mode) and
         stat.S_ISREG(same.st_mode) and stat9(st)==stat9(same),"compiler-anchor-identity")
    return exact,stat9(st)

def pinned_compiler_anchor(root,expected):
    # Same one existing exact compiler body pin, bracketed by stat identity.
    set_phase("compiler-anchor-preflight")
    before=compiler_anchor(root)
    need(file_pin(paths(root)[2])==expected,"public-compiler")
    after=compiler_anchor(root)
    need(before==after,"compiler-anchor-changed")
    return after

def pause_reset(enabled):
    global PAUSE_STATS
    need(type(enabled) is bool,"pause-state")
    PAUSE_STATS={"enabled":enabled,"attempts":0,"stopRequests":0,
                 "stoppedVerified":0,"snapshotsCompleted":0,"resumeRequests":0,
                 "resumedVerified":0,"completed":0,"maxStopWaitNs":0,
                 "maxResumeWaitNs":0,"maxPausedNs":0,"maxCycleNs":0}

def pause_tick(deadline):
    n=time.monotonic_ns()
    need(n<=deadline,"pause-deadline")
    return n

def pause_state(pid,identity,fd,poller,deadline):
    # Nothing in this transition calls wait()/poll() on Popen or reaps a child.
    # No ready, HUP, ERR, NVAL, wrong FD, or unknown event is admitted.
    pause_tick(deadline)
    need(poller.poll(0)==[],"pause-pidfd")
    pause_tick(deadline)
    observed,state=proc_identity(pid)
    need(observed==identity,"pause-identity")
    need(state in PAUSE_LIVE_STATES or state=="T","pause-state")
    pause_tick(deadline)
    return state

def pause_policy(pid,fd,childcpu,root,anchor,deadline):
    # Rejoin the exact one-owned child, its thread/process policy, compiler
    # anchor, resource limits, and current protected host readings. No bodies.
    pause_tick(deadline)
    fdinfo=Path("/proc/self/fdinfo")/str(fd)
    observed=[int(x.split(":")[1]) for x in fdinfo.read_text().splitlines() if x.startswith("Pid:")]
    need(observed==[pid] and os.sched_getaffinity(pid)=={childcpu},"pidfd-affinity")
    pause_tick(deadline)
    need(compiler_anchor(root)==anchor and
         (Path("/proc")/str(pid)/"exe").resolve(strict=True)==anchor[0],"pause-compiler")
    pause_tick(deadline)
    status=dict(line.split(":",1) for line in (Path("/proc")/str(pid)/"status").read_text().splitlines() if ":" in line)
    need(status.get("Seccomp","").strip()=="2" and status.get("NoNewPrivs","").strip()=="1" and
         status.get("Threads","").strip()=="1","pause-policy")
    a=(Path("/proc")/str(pid)/"statm").read_text().split()
    vsize,rss=int(a[0])*os.sysconf("SC_PAGE_SIZE"),int(a[1])*os.sysconf("SC_PAGE_SIZE")
    need(0<=rss<=vsize<=HARD and resource.prlimit(pid,resource.RLIMIT_AS)==(HARD,HARD),"process-memory")
    need(resource.prlimit(pid,resource.RLIMIT_FSIZE)==(MAX_FILE,MAX_FILE),"process-file-cap")
    available=guard(root,False)
    pause_tick(deadline)
    return available,rss,vsize

def pause_wait(pid,identity,fd,poller,deadline,stopped):
    need(type(stopped) is bool,"pause-state")
    for _ in range(PAUSE_MAX_STATE_OBSERVATIONS):
        state=pause_state(pid,identity,fd,poller,deadline)
        if (state=="T" if stopped else state in PAUSE_LIVE_STATES):
            return pause_tick(deadline)
        n=pause_tick(deadline)
        need(n<deadline,"pause-deadline")
        time.sleep(min(PAUSE_WAIT_STEP_NS,deadline-n)/1e9)
    raise Hold("pause-attempt-bound")

def paused_output_cap(pid,identity,fd,childcpu,root,anchor,deadline):
    # Never pause a PID inferred from a name or a family root. Only the
    # original owner-selected PIDFD may be signaled. On any exception the
    # existing run_once finally kills/reaps the exact selected child; do not
    # resume a child after an incomplete or failed protected snapshot.
    set_phase("sample-pause-preflight")
    begin=pause_tick(deadline)
    need(PAUSE_STATS["enabled"] and PAUSE_STATS["attempts"]<MAX_ROWS,"pause-attempt-bound")
    PAUSE_STATS["attempts"]+=1
    q=select.poll()
    q.register(fd,select.POLLIN)
    need(pause_state(pid,identity,fd,q,deadline) in PAUSE_LIVE_STATES,"pause-state")
    a0,r0,v0=pause_policy(pid,fd,childcpu,root,anchor,deadline)
    need(pause_state(pid,identity,fd,q,deadline) in PAUSE_LIVE_STATES,"pause-state")
    set_phase("sample-pause-stop-request")
    stop_request=pause_tick(deadline)
    signal.pidfd_send_signal(fd,signal.SIGSTOP)
    PAUSE_STATS["stopRequests"]+=1
    set_phase("sample-pause-stop-observe")
    stopped_at=pause_wait(pid,identity,fd,q,deadline,True)
    PAUSE_STATS["stoppedVerified"]+=1
    PAUSE_STATS["maxStopWaitNs"]=max(PAUSE_STATS["maxStopWaitNs"],stopped_at-stop_request)
    set_phase("sample-pause-stopped-guard")
    a1,r1,v1=pause_policy(pid,fd,childcpu,root,anchor,deadline)
    need(pause_state(pid,identity,fd,q,deadline)=="T","pause-state")
    set_phase("sample-output-cap")
    output_cap(root,deadline_ns=deadline)
    set_phase("sample-pause-post-snapshot")
    need(pause_state(pid,identity,fd,q,deadline)=="T","pause-state")
    a2,r2,v2=pause_policy(pid,fd,childcpu,root,anchor,deadline)
    need(pause_state(pid,identity,fd,q,deadline)=="T","pause-state")
    PAUSE_STATS["snapshotsCompleted"]+=1
    set_phase("sample-pause-resume-request")
    resume_request=pause_tick(deadline)
    signal.pidfd_send_signal(fd,signal.SIGCONT)
    PAUSE_STATS["resumeRequests"]+=1
    set_phase("sample-pause-resume-observe")
    resumed_at=pause_wait(pid,identity,fd,q,deadline,False)
    PAUSE_STATS["resumedVerified"]+=1
    set_phase("sample-pause-final")
    a3,r3,v3=pause_policy(pid,fd,childcpu,root,anchor,deadline)
    need(pause_state(pid,identity,fd,q,deadline) in PAUSE_LIVE_STATES,"pause-state")
    end=pause_tick(deadline)
    PAUSE_STATS["maxResumeWaitNs"]=max(PAUSE_STATS["maxResumeWaitNs"],resumed_at-resume_request)
    PAUSE_STATS["maxPausedNs"]=max(PAUSE_STATS["maxPausedNs"],resumed_at-stopped_at)
    PAUSE_STATS["maxCycleNs"]=max(PAUSE_STATS["maxCycleNs"],end-begin)
    PAUSE_STATS["completed"]+=1
    # Worst observed memory from every guard observation is credited, not
    # just the initial reading. Original live/post decline checks consume this.
    return min(a0,a1,a2,a3),max(r0,r1,r2,r3),max(v0,v1,v2,v3)

def actor_sample(pid, identity, fd, childcpu, root, pause_deadline=None,pause_anchor=None):
    start=time.monotonic_ns()
    set_phase("sample-initial-identity")
    before,state=proc_identity(pid)
    need(before==identity,"process-identity-mismatch")
    set_phase("sample-zombie-fdinfo-affinity" if state=="Z" else "sample-fdinfo-affinity")
    fdinfo=Path("/proc/self/fdinfo")/str(fd)
    observed=[int(x.split(":")[1]) for x in fdinfo.read_text().splitlines() if x.startswith("Pid:")]
    need(observed==[pid] and os.sched_getaffinity(pid)=={childcpu},"pidfd-affinity")
    if state=="Z":
        # No live sample or HWM credit for this incomplete terminal attempt.
        # Exact full tuple equality, literal Z, fdinfo Pid, and CPU affinity
        # must all precede the sole bounded pre-reap PIDFD settlement.
        set_phase("sample-initial-identity")
        raise InitialZombie("process-identity-zombie")
    set_phase("sample-process-executable")
    observed_executable=(Path("/proc")/str(pid)/"exe").resolve(strict=True)
    set_phase("sample-compiler-executable")
    expected_executable=paths(root)[2].resolve(strict=True)
    need(observed_executable==expected_executable,"process-executable")
    set_phase("sample-status")
    status=dict(line.split(":",1) for line in (Path("/proc")/str(pid)/"status").read_text().splitlines() if ":" in line)
    need(status.get("Seccomp","").strip()=="2" and status.get("NoNewPrivs","").strip()=="1" and
         status.get("Threads","").strip()=="1","process-policy")
    set_phase("sample-statm")
    a=(Path("/proc")/str(pid)/"statm").read_text().split()
    vsize,rss=int(a[0])*os.sysconf("SC_PAGE_SIZE"),int(a[1])*os.sysconf("SC_PAGE_SIZE")
    set_phase("sample-prlimit")
    need(0<=rss<=vsize<=HARD and resource.prlimit(pid,resource.RLIMIT_AS)==(HARD,HARD),"process-memory")
    need(resource.prlimit(pid,resource.RLIMIT_FSIZE)==(MAX_FILE,MAX_FILE),"process-file-cap")
    set_phase("sample-guard")
    available=guard(root,False)
    if pause_deadline is None:
        set_phase("sample-output-cap")
        output_cap(root,deadline_ns=start+MAX_GAP)
    else:
        need(pause_anchor is not None,"pause-compiler")
        pause_deadline=min(start+MAX_GAP,pause_deadline)
        pa,prss,pvs=paused_output_cap(pid,identity,fd,childcpu,root,pause_anchor,pause_deadline)
        available=min(available,pa);rss=max(rss,prss);vsize=max(vsize,pvs)
    set_phase("sample-second-identity")
    after,state=proc_identity(pid)
    need(after==identity and state!="Z","process-identity")
    set_phase("sample-acquisition")
    end=time.monotonic_ns()
    need(end-start<=MAX_GAP,"sample-acquisition")
    if pause_deadline is not None:need(end<=pause_deadline,"pause-deadline")
    return start,end,available,rss,vsize

def next_tick(origin,completed):
    # Absolute due based on the previous completed sample, no early sampling.
    return completed+(FAST if completed-origin<FIRST else SLOW)

def wait_due(poller,due):
    max_wait=0
    while True:
        start=time.monotonic_ns()
        if start>=due:
            return False,max_wait,start-due
        wait=due-start
        ready=poller.poll((wait+999999)//1000000)
        end=time.monotonic_ns()
        need(end>=start,"poll-clock")
        max_wait=max(max_wait,end-start)
        if ready: return True,max_wait,max(0,end-due)
        if end>=due: return False,max_wait,end-due

def exit_transition_eligible(origin,e):
    return ((origin=="sample-process-executable" and type(e) is FileNotFoundError and e.errno==2) or
            (origin=="sample-initial-identity" and type(e) is InitialZombie and
             e.args==("process-identity-zombie",)))

def exit_transition_deadline(begin,last,completed,attempt,due,interval,valid,attempts):
    need(all(type(x) is int for x in (begin,last,completed,attempt,due,interval,valid,attempts)) and
         1<=valid<=MAX_ROWS and attempts==valid+1 and
         begin<=last<=completed<=due<=attempt<begin+120*10**9 and
         interval==(FAST if completed-begin<FIRST else SLOW) and
         due==min(next_tick(begin,completed),begin+120*10**9),"exit-transition-context")
    return min(due+interval,last+MAX_GAP,attempt+MAX_GAP,begin+120*10**9)

def prepare_pidfd_ppoll(fd):
    # Same one already selected PIDFD, one Linux x86_64 ppoll. Prepare the
    # ABI/objects before observing the remaining absolute settlement window.
    need(type(fd) is int and 0<=fd<=2147483647 and os.uname().machine=="x86_64" and
         ctypes.sizeof(ctypes.c_int)==4 and ctypes.sizeof(ctypes.c_short)==2 and
         ctypes.sizeof(ctypes.c_long)==8 and ctypes.sizeof(ctypes.c_ulong)==8,"exit-ppoll-abi")
    class PollFD(ctypes.Structure):
        _fields_=[("fd",ctypes.c_int),("events",ctypes.c_short),("revents",ctypes.c_short)]
    class TimeSpec(ctypes.Structure):
        _fields_=[("tv_sec",ctypes.c_long),("tv_nsec",ctypes.c_long)]
    need(ctypes.sizeof(PollFD)==8 and PollFD.fd.offset==0 and PollFD.events.offset==4 and
         PollFD.revents.offset==6 and ctypes.sizeof(TimeSpec)==16 and
         TimeSpec.tv_sec.offset==0 and TimeSpec.tv_nsec.offset==8,"exit-ppoll-abi")
    libc=ctypes.CDLL(None,use_errno=True)
    try:fn=libc.ppoll
    except AttributeError:raise Hold("exit-ppoll-abi")
    fn.argtypes=[ctypes.POINTER(PollFD),ctypes.c_ulong,ctypes.POINTER(TimeSpec),ctypes.c_void_p]
    fn.restype=ctypes.c_int
    watched=PollFD(fd,select.POLLIN,0);timeout=TimeSpec(0,0);used=False
    def invoke(ns):
        nonlocal used
        need(not used and type(ns) is int and 0<=ns<=MAX_GAP,"exit-transition-deadline")
        used=True
        timeout.tv_sec,timeout.tv_nsec=divmod(ns,1000000000)
        ctypes.set_errno(0)
        rc=fn(ctypes.byref(watched),1,ctypes.byref(timeout),None)
        err=ctypes.get_errno() if rc<0 else None
        events=[(int(watched.fd),int(watched.revents))] if rc==1 or watched.revents else []
        return rc,events,err
    return invoke

def settlement_event_record(fd,rc,events,err):
    # Never emit the actual descriptor or an arbitrary exception/path.
    mask=None
    same=False
    one=(type(events) is list and len(events)==1 and type(events[0]) is tuple and
         len(events[0])==2 and type(events[0][0]) is int and type(events[0][1]) is int)
    if one:
        same=events[0][0]==fd
        if same and 0<=events[0][1]<=65535:mask=events[0][1]
    if type(rc) is not int:shape="invalid-shape"
    elif rc==-1:shape="syscall-error"
    elif rc==0 and type(events) is list and not events:shape="empty"
    elif rc==1 and one and same and mask==select.POLLIN:shape="exact-pollin"
    elif rc==1 and one and not same:shape="wrong-fd"
    elif rc==1 and one and same and mask is not None:shape="other-mask"
    else:shape="invalid-shape"
    return {"eventShape":shape,"pollReturn":rc if type(rc) is int and rc in (-1,0,1) else None,
            "sameSelectedFdEvent":same,"eventMask":mask,
            "errnoCode":err if type(err) is int and err in SAFE_ERRNO else None}

def settle_exit_transition(root,poller,fd,anchor,origin,error,valid,attempts,
                           begin,last,completed,attempt,due,interval):
    global EXIT_SETTLEMENT_OBSERVATION
    # Same two narrow eligible origins and exact original absolute deadline.
    need(exit_transition_eligible(origin,error),"exit-transition-ineligible")
    need(type(fd) is int and fd>=0,"exit-transition-pidfd")
    set_phase("exit-settlement-window")
    deadline=exit_transition_deadline(begin,last,completed,attempt,due,interval,valid,attempts)
    set_phase("exit-anchor-rejoin")
    need(compiler_anchor(root)==anchor,"compiler-anchor-changed")
    set_phase("exit-pidfd-settle")
    obs={"method":"ppoll-ns","priorValidSamples":valid,"incompleteAttemptIndex":attempts,
         "attemptStartOffsetNs":attempt-begin,"deadlineOffsetNs":deadline-begin,
         "pollStartOffsetNs":None,"pollEndOffsetNs":None,"pollTimeoutNs":None,
         "pollAttempted":False,"returnedWithinDeadline":None,"eventShape":"not-started",
         "pollReturn":None,"sameSelectedFdEvent":False,"eventMask":None,"errnoCode":None}
    EXIT_SETTLEMENT_OBSERVATION=obs
    invoke=prepare_pidfd_ppoll(fd)
    start=time.monotonic_ns();obs["pollStartOffsetNs"]=start-begin
    need(attempt<=start<=deadline,"exit-transition-deadline")
    timeout_ns=deadline-start
    obs["pollTimeoutNs"]=timeout_ns;obs["pollAttempted"]=True;obs["eventShape"]="not-returned"
    # Exactly one call, remaining nanoseconds (not integer-ms floor), no
    # retry on EINTR/empty/other status, no additional or extended deadline.
    rc,events,err=invoke(timeout_ns)
    end=time.monotonic_ns();obs["pollEndOffsetNs"]=end-begin
    obs["returnedWithinDeadline"]=start<=end<=deadline
    obs.update(settlement_event_record(fd,rc,events,err))
    need(obs["returnedWithinDeadline"],"exit-transition-deadline")
    need(rc!=-1,"exit-ppoll-syscall")
    need(type(rc) is int and rc==1 and err is None and obs["eventShape"]=="exact-pollin" and
         events==[(fd,select.POLLIN)],"exit-transition-not-ready")
    result={"trigger":diagnostic(error,origin),"priorValidSamples":valid,
            "incompleteAttemptIndex":attempts,"incompleteAttemptNotCounted":True,
            "lastValidStartOffsetNs":last-begin,"lastValidCompletionOffsetNs":completed-begin,
            "scheduledDueOffsetNs":due-begin,"sameScheduledIntervalNs":interval,
            "attemptStartOffsetNs":attempt-begin,"deadlineOffsetNs":deadline-begin,
            "readyObservedOffsetNs":end-begin,"settlementWaitNs":end-start,
            "pollTimeoutNs":timeout_ns,"pollMethod":"ppoll-ns","sameSelectedPidfd":True,
            "eventMask":select.POLLIN,"compilerAnchorRejoined":True}
    if type(error) is InitialZombie:
        result["terminalIdentityObservation"]={"state":"Z","exactFullIdentityRejoined":True,
            "samePidfdPidRejoined":True,"sameChildAffinityRejoined":True}
    return result

def exit_transition_stop_ok(begin,stop,transition):
    # Same original settlement deadline, not a newly sliding boundary.
    return 0<=transition["readyObservedOffsetNs"]<=stop-begin<=transition["deadlineOffsetNs"]

def exit_transition_owned_wait_ok(begin,stop,waited,transition):
    return 0<=transition["readyObservedOffsetNs"]<=stop-begin<=waited-begin<=transition["deadlineOffsetNs"]

def run_once(root, argv, label, anchor):
    global SECONDARY_FAILURE,LAST_CHILD_SUMMARY
    reset_child_diagnostics()
    pause_reset(label in ("native","archive","link"))
    monitorcpu,childcpu,allowed=fresh_cpu()
    need(not (root/"out"/(label+".started")).exists(),"one-start")
    need(not (root/"out"/(label+".stderr")).exists(),"fresh-log")
    os.sched_setaffinity(0,{monitorcpu})
    need(os.sched_getaffinity(0)=={monitorcpu} and monitorcpu!=childcpu,"monitor-affinity")
    set_phase("compiler-anchor-prestart")
    need(compiler_anchor(root)==anchor,"compiler-anchor-changed")
    limits_parent()
    # Separate final internal fresh admission after process policy preparation.
    available=guard(root,True,external=False)
    output_cap(root)
    signal.signal(signal.SIGTERM,kill_signal)
    parent=os.getpid()
    set_phase("child-marker")
    marker=b"one selected child\n"
    output_precharge(output_cap(root),len(marker))
    with (root/"out"/(label+".started")).open("xb") as f:
        f.write(marker)
    output_cap(root)
    proc=None; fd=None; poller=None; succeeded=False
    samples=0; peakrss=0; peakvs=0; minglobal=available; maxgap=0; maxacq=0
    sample_attempts=0; wait_observations=0
    maxwake=0; maxpoll=0
    stop=None; post=None; observed_wait_rc=None
    last_completed=None; scheduled_due=None; scheduled_interval=None
    exit_transition=None
    begin=time.monotonic_ns(); last=begin
    with (root/"out"/(label+".stdout")).open("xb") as out, \
         (root/"out"/(label+".stderr")).open("xb") as err:
        try:
            set_phase("child-spawn")
            proc=subprocess.Popen(argv,cwd=root/"out",env=clean_env(root),
                                  stdin=subprocess.DEVNULL,stdout=out,stderr=err,
                                  close_fds=True,preexec_fn=lambda:child_policy(childcpu,parent))
            set_phase("parent-hard-limit")
            resource.setrlimit(resource.RLIMIT_AS,(PARENT,PARENT))
            need(resource.getrlimit(resource.RLIMIT_AS)==(PARENT,PARENT),"parent-hard-limit")
            set_phase("pidfd-open")
            fd=os.pidfd_open(proc.pid,0)
            set_phase("pidfd-poll-register")
            poller=select.poll()
            poller.register(fd,select.POLLIN)
            set_phase("initial-child-identity")
            identity,state=proc_identity(proc.pid)
            need(identity[1:]==(os.getpid(),proc.pid,proc.pid),"child-ancestry")
            # Extremely short jobs cannot waive actual sample evidence.
            while True:
                set_phase("monitor-live")
                now=time.monotonic_ns()
                need(os.sched_getaffinity(0)=={monitorcpu},"monitor-affinity-live")
                gap=now-last
                maxgap=max(maxgap,gap)
                need(gap<=MAX_GAP and now-begin<120*10**9,"monitor-deadline")
                if poller.poll(0):
                    break
                need(samples<MAX_ROWS,"sample-row-cap")
                sample_attempts+=1
                attempt_start=time.monotonic_ns()
                try:
                    if PAUSE_STATS["enabled"]:
                        st,en,a,rss,vs=actor_sample(proc.pid,identity,fd,childcpu,root,
                                                   min(last+MAX_GAP,begin+120*10**9),anchor)
                    else:
                        st,en,a,rss,vs=actor_sample(proc.pid,identity,fd,childcpu,root)
                except (FileNotFoundError,ProcessLookupError,InitialZombie) as e:
                    origin=CURRENT_PHASE
                    # Exact selected proc-exe ENOENT or initial literal Z with
                    # full identity/fdinfo/affinity, prior complete sample and
                    # the same absolute pre-reap readiness/owned-wait bounds.
                    if not exit_transition_eligible(origin,e):
                        raise
                    try:
                        exit_transition=settle_exit_transition(root,poller,fd,anchor,origin,e,
                            samples,sample_attempts,begin,last,last_completed,attempt_start,
                            scheduled_due,scheduled_interval)
                    except Exception as readiness_error:
                        remember_failure(e,origin)
                        SECONDARY_FAILURE=diagnostic(readiness_error)
                        raise
                    # The failed acquisition contributes no resource sample.
                    maxpoll=max(maxpoll,exit_transition["settlementWaitNs"])
                    need(maxpoll<=MAX_GAP,"absolute-wait-bound")
                    break
                set_phase("sample-commit")
                need(st-last<=MAX_GAP,"monitor-gap")
                maxgap=max(maxgap,st-last); maxacq=max(maxacq,en-st)
                last=st; samples+=1
                need(samples<=MAX_ROWS,"sample-row-cap")
                peakrss=max(peakrss,rss); peakvs=max(peakvs,vs)
                minglobal=min(minglobal,a)
                need(available-minglobal<=ENVELOPE,"live-decline")
                tick=min(next_tick(begin,en),begin+120*10**9)
                last_completed=en
                scheduled_due=tick
                scheduled_interval=FAST if en-begin<FIRST else SLOW
                set_phase("absolute-wait")
                ready,pollwait,wake=wait_due(poller,tick)
                wait_observations+=1
                maxpoll=max(maxpoll,pollwait);maxwake=max(maxwake,wake)
                need(maxpoll<=MAX_GAP and maxwake<=MAX_GAP,"absolute-wait-bound")
                if ready: break
            set_phase("exit-gap-wall")
            stop=time.monotonic_ns()
            if exit_transition is not None:
                exit_transition["finalStopObservedOffsetNs"]=stop-begin
                need(exit_transition_stop_ok(begin,stop,exit_transition),"exit-transition-final-stop")
            maxgap=max(maxgap,stop-last)
            need(samples>0 and maxgap<=MAX_GAP,"no-sample-or-exit-gap")
            need(child_wall_ok(begin,stop),"child-wall")
            set_phase("child-wait")
            code=proc.wait(timeout=1)
            observed_wait_rc=code
            if exit_transition is not None:
                waited_at=time.monotonic_ns()
                exit_transition["firstOwnedWaitCompletionOffsetNs"]=waited_at-begin
                need(exit_transition_owned_wait_ok(begin,stop,waited_at,exit_transition),
                     "exit-transition-owned-wait")
            set_phase("post-guard")
            post=guard(root,False)
            set_phase("post-output-cap")
            total=output_cap(root)
            set_phase("post-validation")
            need(available-min(minglobal,post)<=ENVELOPE,"post-decline")
            need(time.monotonic_ns()-begin<=145*10**9,"actor-wall")
            need(code==0,"selected-child-nonzero")
            need(not PAUSE_STATS["enabled"] or PAUSE_STATS["completed"]==samples,
                 "pause-sample-count")
            result={"starts":1,"samples":samples,"sampleAttempts":sample_attempts,
                    "waitObservations":wait_observations,"exitTransition":exit_transition,
                    "peakRSS":peakrss,"peakVSZ":peakvs,
                    "maxGapNs":maxgap,"maxAcquisitionNs":maxacq,
                    "maxPollWaitNs":maxpoll,"maxWakeLatenessNs":maxwake,
                    "ownedOutputBytes":total,"monitorCPU":monitorcpu,"childCPU":childcpu,
                    "allowedCPUIds":allowed,"allowedCPUCount":len(allowed),
                    "monitorAssignedCPUCount":1,"childAssignedCPUCount":1,
                    "parentHardAS":PARENT,"childHardAS":HARD,
                    "initialAvailable":available,"postAvailable":post,
                    "maxDecline":available-min(minglobal,post),"rc":code,
                    "childObservedWallNs":stop-begin,"actorWallNs":time.monotonic_ns()-begin,
                    "directOwnedWaitKnown":True,"pidfdReadyObserved":True}
            if PAUSE_STATS["enabled"]:result["pauseSnapshot"]=dict(PAUSE_STATS)
            succeeded=True
            return result
        except Exception as original_error:
            remember_failure(original_error)
            raise
        finally:
            release_rc=None; direct_wait=False; pidfd_ready=False
            cleanup_failure=None
            try:
                set_phase("release-wait")
                if proc is not None:
                    if proc.poll() is None:
                        if fd is not None:
                            try: signal.pidfd_send_signal(fd,signal.SIGKILL)
                            except ProcessLookupError: pass
                        else:
                            proc.kill()
                    release_rc=proc.wait(timeout=5)
                    direct_wait=proc.returncode is not None
                    if fd is not None:
                        set_phase("release-pidfd")
                        q=select.poll()
                        q.register(fd,select.POLLIN)
                        pidfd_ready=bool(q.poll(0))
            except Exception as cleanup_error:
                cleanup_failure=diagnostic(cleanup_error)
                # A completed owned wait stays known even if a later PIDFD
                # observation fails; acceptance still requires both and clean cleanup.
            finally:
                if fd is not None:
                    try:
                        set_phase("release-close")
                        os.close(fd)
                    except Exception as close_error:
                        if cleanup_failure is None: cleanup_failure=diagnostic(close_error)
            if not succeeded or not (direct_wait and pidfd_ready) or cleanup_failure is not None:
                hold={"stage":label,"status":"HOLD","selectedStartAttempted":True,
                      "parentReceivedPopen":proc is not None,"directOwnedWaitKnown":direct_wait,
                      "pidfdReadyObserved":pidfd_ready,"releaseRC":release_rc,"noRetry":True,
                      "allowedCPUIds":allowed,"allowedCPUCount":len(allowed),
                      "monitorCPU":monitorcpu,"childCPU":childcpu,
                      "originalFailure":ORIGINAL_FAILURE,"secondaryFailure":SECONDARY_FAILURE,
                      "cleanupFailure":cleanup_failure,
                      "validSamples":samples,"sampleAttempts":sample_attempts,
                      "waitObservations":wait_observations,"exitTransition":exit_transition,
                      "exitSettlementObservation":EXIT_SETTLEMENT_OBSERVATION,
                      "initialAvailable":available,
                      "peakRSS":peakrss if samples else None,"peakVSZ":peakvs if samples else None,
                      "minObservedAvailableIncludingInitial":minglobal,"postAvailable":post,
                      "firstDirectWaitRC":observed_wait_rc,
                      "maxGapNs":maxgap if maxgap else None,
                      "maxAcquisitionNs":maxacq if samples else None,
                      "maxPollWaitNs":maxpoll if wait_observations else None,
                      "maxWakeLatenessNs":maxwake if wait_observations else None,
                      "childObservedWallNs":stop-begin if stop is not None else None}
                if PAUSE_STATS["enabled"]:hold["pauseSnapshot"]=dict(PAUSE_STATS)
                # No guard, cleanup or save error may erase the original class/phase.
                try:
                    set_phase("release-control-save")
                    save_output(root,label+"-H.json",hold)
                except Exception as save_error:
                    hold["localReleaseControlSaved"]=False
                    hold["releaseControlFailure"]=diagnostic(save_error)
                else:
                    hold["localReleaseControlSaved"]=True
                print(json.dumps(hold,sort_keys=True))
                if succeeded:
                    set_phase("release-verify")
                    raise Hold("child-release-unknown")
            else:
                LAST_CHILD_SUMMARY={"stage":label,"telemetry":result}

def unique_option(a, name, value):
    need(a.count(name)==1 and a.index(name)+1<len(a) and a[a.index(name)+1]==str(value),
         "cc1-operand")

def validate_cc1(root,a):
    src,sdk,compiler=paths(root)
    obj=root/"out"/"float16.o"; dep=root/"out"/"float16.d"
    need(isinstance(a,list) and 10<len(a)<=256 and all(isinstance(x,str) and "\x00" not in x for x in a)
         and a[0]==str(compiler) and a[1]=="-cc1" and a.count("-cc1")==1 and
         a.count("-emit-obj")==1 and a[-1]==str(src),"one-cc1-object")
    unique_option(a,"-triple","wasm32-unknown-wasip1")
    unique_option(a,"-o",obj)
    unique_option(a,"-dependency-file",dep)
    unique_option(a,"-MT",obj)
    need(not any(x.startswith("@") or x in ("-load","-plugin","-add-plugin",
             "-fplugin","-fpass-plugin","-emit-llvm","-emit-llvm-bc","-S",
             "-E","-fsyntax-only","-fdriver-only") for x in a),"cc1-no-plugin")
    # Driver itself is pinned stock, with only public recipe options.
    # Exact same emitted array is the only native command.
    return a

def expansion(root, raw):
    need(len(raw)<=MAX_METADATA,"expansion-size")
    rows=[]
    for line in raw.decode("utf8").splitlines():
        if not line.lstrip().startswith('"'): continue
        try: a=shlex.split(line,posix=True)
        except ValueError: raise Hold("expansion-quote")
        if a: rows.append(a)
    need(len(rows)==1,"one-expansion")
    return validate_cc1(root,rows[0])

def probe(root):
    set_phase("probe-preflight")
    install_policy(False)
    guard(root,True)
    need(not (root/"out"/"float16.o").exists() and not (root/"out"/"float16.d").exists(),
         "metadata-fresh")
    src,sdk,compiler=paths(root)
    _,p=public_inputs()
    anchor=pinned_compiler_anchor(root,p.SDK_COMPILER)
    telemetry=run_once(root,command(root)+["-###"],"metadata",anchor)
    set_phase("metadata-expansion")
    a=expansion(root,read_small(root/"out"/"metadata.stderr",MAX_METADATA))
    need(not (root/"out"/"float16.o").exists() and not (root/"out"/"float16.d").exists(),
         "metadata-produced-native")
    set_phase("metadata-control-save")
    save_output(root,"argv.json",a)
    save_output(root,"metadata.json",telemetry)
    print(json.dumps({"stage":"stock-metadata","nativeStarts":0,"unexecutedCC1":1,
                      "argc":len(a),"telemetry":telemetry},sort_keys=True))

def compile_one(root):
    set_phase("native-preflight")
    install_policy(False)
    guard(root,True)
    need(not (root/"out"/"float16.o").exists() and not (root/"out"/"float16.d").exists(),
         "native-fresh")
    src,sdk,compiler=paths(root)
    _,p=public_inputs()
    anchor=pinned_compiler_anchor(root,p.SDK_COMPILER)
    # Rejoin emitted metadata bytes, not an independently guessed cc1 command.
    a=validate_cc1(root,load(root/"argv.json"))
    need(a==expansion(root,read_small(root/"out"/"metadata.stderr",MAX_METADATA)),
         "metadata-rejoin")
    need(load(root/"metadata.json")["starts"]==1,"metadata-start-count")
    telemetry=run_once(root,a,"native",anchor)
    set_phase("native-output-check")
    need((root/"out"/"float16.o").is_file() and (root/"out"/"float16.d").is_file(),
         "missing-output")
    set_phase("native-control-save")
    save_output(root,"native.json",telemetry)
    print(json.dumps({"stage":"native-production","nativeStarts":1,
                      "telemetry":telemetry},sort_keys=True))


def dependencies(root,dep):
    text=dep.decode("utf8").replace("\\\n"," ")
    need("\r" not in text and "\x00" not in text and text.count(":")==1,
         "dependency-syntax")
    lhs,rhs=text.split(":",1)
    target=root/"out"/"float16.o"
    need(shlex.split(lhs)==[str(target)],"dependency-target")
    names=shlex.split(rhs)
    need(0<len(names)<=8192 and len(set(names))==len(names),"dependency-count")
    src,sdk,compiler=paths(root)
    bases=(root/"src"/ROOTS[0],sdk)
    manifests=load(root/"manifest.json",32*MIB)
    need(isinstance(manifests,list) and len(manifests)==2,"manifest-shape")
    counts=[0,0]; source_present=False
    for name in names:
        p=Path(name)
        need(p.is_absolute() and p==Path(os.path.normpath(name)),"dependency-path")
        actual=p.resolve(strict=True)
        matches=[i for i,b in enumerate(bases) if p.is_relative_to(b) and actual.is_relative_to(b)]
        need(len(matches)==1,"dependency-outside-public-archives")
        i=matches[0]
        k=str(actual.relative_to(bases[i]))
        need(k in manifests[i] and file_pin(actual)==manifests[i][k],"dependency-pin")
        counts[i]+=1
        if p==src: source_present=True
    need(source_present,"dependency-source")
    return {"total":len(names),"arrow":counts[0],"sdk":counts[1],
            "allEmittedDependenciesMatchPublicArchive":True}

def geometry(b,v,fn,name):
    Reader=v.Reader
    q=Reader(b,8); sections={}; symbounds=None
    while q.p<q.e:
        k,n=q.byte(),q.u()
        lo,hi=q.p,q.p+n
        z=Reader(b,lo,hi)
        if k==0:
            if z.name()=="linking":
                need(z.u()==2,"linking-version")
                while z.p<z.e:
                    typ,num=z.byte(),z.u()
                    need(z.p+num<=z.e,"linking-bounds")
                    if typ==8: symbounds=(z.p,z.p+num)
                    z.p+=num
        else:
            sections[k]=(lo,hi)
        q.p=hi
    imports=0
    if 2 in sections:
        q=Reader(b,*sections[2])
        for _ in range(q.u()):
            q.name();q.name();k=q.byte()
            if k==0: q.u();imports+=1
            elif k==1: q.byte();v.limits(q)
            elif k==2: v.limits(q)
            elif k==3: q.byte();q.byte()
            elif k==4: q.byte();q.u()
            else: raise Hold("import-kind")
        q.end()
    q=Reader(b,*sections[10]); frames=q.u(); extent=None
    for i in range(frames):
        n=q.u();lo=q.p;hi=lo+n
        need(lo<hi<=q.e and b[hi-1]==11,"actual-code-extent")
        if imports+i==fn: extent=[lo,hi]
        q.p=hi
    q.end()
    need(extent is not None and extent[1]-extent[0]>0 and symbounds is not None,
         "actual-code-body")
    q=Reader(b,*symbounds); selected=[]
    for i in range(q.u()):
        k,flags=q.byte(),q.u()
        if k in (0,2,4,5):
            ix=q.u()
            nm=q.name() if not(flags&16) or flags&64 else None
            if k==0 and nm==name and not(flags&16) and not(flags&2):
                selected.append((i,ix,flags))
        elif k==1:
            q.name()
            if not flags&16: q.u();q.u();q.u()
        elif k==3: q.u()
        else: raise Hold("symbol-kind")
    q.end()
    need(len(selected)==1 and selected[0][1]==fn and not(selected[0][2]&1),
         "unique-strong-before-filter")
    return {"symbolIndex":selected[0][0],"functionIndex":fn,
            "flags":selected[0][2],"bodyFileExtent":extent,
            "bodyBytes":extent[1]-extent[0],"sameNameDefinedNonlocalCandidates":1}

def typed(b,v):
    d=v.decode_wasm(b)
    need(SYMBOL in d["defined"],"defined-code")
    wire,fn,flags=d["defined"][SYMBOL]
    need(not flags&19 and wire==WIRE,"strong-code-wire")
    g=geometry(b,v,fn,SYMBOL)
    need(g["flags"]==flags,"symbol-flags-rejoin")
    return {"symbol":SYMBOL,"symbolKind":0,"wire":wire,**g}

def prove(root):
    start=time.monotonic_ns()
    signal.signal(signal.SIGTERM,kill_signal)
    cpu,_,allowed=fresh_cpu()
    os.sched_setaffinity(0,{cpu})
    need(os.sched_getaffinity(0)=={cpu},"typed-affinity")
    resource.setrlimit(resource.RLIMIT_AS,(PARENT,PARENT))
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    resource.setrlimit(resource.RLIMIT_FSIZE,(MAX_FILE,MAX_FILE))
    install_policy(True)
    initial=guard(root,True,True)
    need(load(root/"native.json")["starts"]==1,"native-start-count")
    dep=read_small(root/"out"/"float16.d",MAX_METADATA)
    deps=dependencies(root,dep)
    v=public_module(PARSER)
    internal=guard(root,True,True,external=False)
    need(initial-min(initial,internal)<=TYPED_ENVELOPE,"typed-decline")
    # The public object is read once, only after the proof-stage final admission.
    # Sticky marker is a bounded generated control, not the object itself.
    mark=root/"out"/"typed-read.started"
    marker=b"one public object read\n"
    output_precharge(output_cap(root),len(marker))
    with mark.open("xb") as f: f.write(marker)
    output_cap(root)
    b=read_small(root/"out"/"float16.o",MAX_OBJECT)
    evidence=typed(b,v)
    post=guard(root,False,True); output_cap(root)
    hwm=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024
    wall=time.monotonic_ns()-start
    need(initial-min(initial,internal,post)<=TYPED_ENVELOPE and hwm<=PARENT and
         wall<=30*10**9,"typed-resource")
    # Newly generated public-only digest, never a privately supplied expected
    # hash, artifact or pre-existing object. Distinct from formal/linked GO.
    result={"stage":"public-physical-code","object":pin(b),
            "dependencies":deps,"typed":evidence,"nativeStarts":1,
            "typedResource":{"wallNs":wall,"peakRSS":hwm,"assignedCPU":cpu,
                             "allowedCPUIds":allowed,"allowedCPUCount":len(allowed),
                             "assignedCPUCount":1,"hardAS":PARENT,"initialAvailable":initial,
                             "internalAvailable":internal,"postAvailable":post},
            "linkStarts":0,"guestStarts":0}
    save_output(root,"typed.json",result)
    # Post-save wall, HWM, output and resources must still qualify.
    final=guard(root,False,True)
    total=output_cap(root)
    finalwall=time.monotonic_ns()-start
    finalhwm=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024
    need(finalwall<=30*10**9 and finalhwm<=PARENT,"typed-resource-final")
    need(initial-min(initial,internal,post,final)<=TYPED_ENVELOPE,"typed-decline-final")
    result["typedFinalGuard"]={"wallNs":finalwall,"peakRSS":finalhwm,
                               "available":final,"ownedOutputBytes":total}
    print(json.dumps(result,sort_keys=True))

def u(n):
    r=bytearray()
    while n>=128:
        r.append((n&127)|128);n>>=7
    r.append(n);return bytes(r)

def nm(s):
    b=s.encode();return u(len(b))+b

def section(k,b):
    return bytes([k])+u(len(b))+b

def fixture(flags=4, duplicate=None, wire=0x7d, body=b"\x00\x43\x00\x00\x00\x00\x0b"):
    s=b"\x00"+u(flags)+u(0)+nm(SYMBOL)
    if duplicate is not None: s+=b"\x00"+u(duplicate)+u(0)+nm(SYMBOL)
    sym=u(1 if duplicate is None else 2)+s
    return (b"\0asm\1\0\0\0"+section(1,b"\x01\x60\x01\x7f\x01"+bytes([wire]))+
            section(3,b"\x01\x00")+section(10,b"\x01"+u(len(body))+body)+
            section(0,nm("linking")+b"\x02\x08"+u(len(sym))+sym))

def test_exit_transition():
    global compiler_anchor,prepare_pidfd_ppoll
    old_anchor=compiler_anchor;old_prepare=prepare_pidfd_ppoll
    old_clock=time.monotonic_ns
    root=Path("/public-fixture/lx-arrow-float16-public-repro-v6")
    anchor=(Path("/public-fixture/clang-23"),(1,2,3,4,5,6,7,8,9))
    fd=11
    origin="sample-process-executable"
    err=FileNotFoundError(2,"synthetic-not-publishable")
    begin=0;last=400000000;completed=400500000
    due=next_tick(begin,completed);interval=FAST;attempt=due+100000
    positive=negative=0
    class FakePoll:
        def __init__(self,events):
            self.events=events;self.calls=[]
        def poll(self,n):
            self.calls.append(n)
            return self.events
    def check(ok, *, times=None, events=None, expected=None, phase=origin, error=err,
              valid=184, attempts=185, b=begin, l=last, c=completed,
              a=attempt, d=due, i=interval, use_fd=fd, unavailable=False, calls=None):
        nonlocal positive,negative
        global compiler_anchor,prepare_pidfd_ppoll
        p=FakePoll([(fd,select.POLLIN)] if events is None else events)
        clock=iter((a+100000,a+200000) if times is None else times)
        time.monotonic_ns=lambda:next(clock)
        def fake_anchor(unused):
            if unavailable: raise FileNotFoundError(2,"synthetic-not-publishable")
            return anchor if expected is None else expected
        compiler_anchor=fake_anchor
        def fake_prepare(selected):
            need(selected==use_fd,"test-exit-transition")
            def invoke(ns):
                events=p.poll(ns);return len(events),events,None
            return invoke
        prepare_pidfd_ppoll=fake_prepare
        try:
            result=settle_exit_transition(root,p,use_fd,anchor,phase,error,valid,attempts,b,l,c,a,d,i)
        except (Hold,FileNotFoundError):
            need(not ok,"test-exit-transition-negative")
            negative+=1
        else:
            need(ok and result["priorValidSamples"]==valid and
                 result["incompleteAttemptIndex"]==attempts and result["incompleteAttemptNotCounted"] and
                 result["eventMask"]==select.POLLIN and result["sameSelectedPidfd"] and result["compilerAnchorRejoined"],
                 "test-exit-transition")
            positive+=1
        if calls is not None: need(len(p.calls)==calls,"test-exit-transition")
        return p
    try:
        # Actual V4 count shape 184/185, synthetic clocks only.
        check(True,calls=1)
        deadline=exit_transition_deadline(begin,last,completed,attempt,due,interval,184,185)
        check(True,times=(attempt,deadline),calls=1)
        check(False,times=(attempt,deadline+1),calls=1)
        check(False,times=(deadline+1,),calls=0)
        check(False,events=[],calls=1)
        check(False,events=[(fd+1,select.POLLIN)],calls=1)
        check(False,events=[(fd,select.POLLIN|select.POLLHUP)],calls=1)
        check(False,events=[(fd,select.POLLIN|select.POLLERR)],calls=1)
        check(False,events=[(fd,select.POLLNVAL)],calls=1)
        check(False,events=[(fd,select.POLLIN),(fd+1,select.POLLIN)],calls=1)
        check(False,expected=(anchor[0],(9,)*9),calls=0)
        check(False,unavailable=True,calls=0)
        check(False,phase="sample-compiler-executable",calls=0)
        check(False,phase="sample-statm",calls=0)
        check(False,error=PermissionError(13,"synthetic-not-publishable"),calls=0)
        check(False,error=FileNotFoundError(5,"synthetic-not-publishable"),calls=0)
        check(False,error=ProcessLookupError(3,"synthetic-not-publishable"),calls=0)
        check(False,valid=0,attempts=1,calls=0)
        check(False,attempts=186,calls=0)
        check(False,d=due+1,calls=0)
        check(False,i=SLOW,calls=0)
        check(False,a=due-1,calls=0)
        check(False,use_fd=-1,calls=0)
        # Keep the prior completion's FAST interval across the first second.
        c=FIRST-1000;l=c-100000;d=next_tick(0,c);a=d+1000
        check(True,l=l,c=c,d=d,a=a,i=FAST,calls=1)
        check(False,l=l,c=c,d=d,a=a,i=SLOW,calls=0)
        c=FIRST+1000;l=c-100000;d=next_tick(0,c);a=d+1000
        check(True,l=l,c=c,d=d,a=a,i=SLOW,calls=1)
        need(positive==4 and negative==22,"test-exit-transition")
        # Pure synthetic final-stop boundary with explicit pre-reap order:
        # neither a cleanup-ready event nor an over-deadline stop can pass.
        transition={"readyObservedOffsetNs":462000000,"deadlineOffsetNs":462000000}
        need(exit_transition_stop_ok(0,462000000,transition) and
             not exit_transition_stop_ok(0,462000001,transition) and
             not exit_transition_stop_ok(0,461999999,transition),"test-exit-transition-final-order")
        before={"readyObservedOffsetNs":461000000,"deadlineOffsetNs":462000000}
        need(exit_transition_owned_wait_ok(0,461000000,462000000,before) and
             not exit_transition_owned_wait_ok(0,461000000,462000001,before) and
             not exit_transition_owned_wait_ok(0,461000000,460999999,before),
             "test-exit-transition-final-order")
        order=[]
        def synthetic_owned_wait():
            order.append("owned-wait")
        ready=FakePoll([(fd,select.POLLIN)])
        event=ready.poll(0)
        order.append("pidfd-observed")
        need(event==[(fd,select.POLLIN)] and exit_transition_stop_ok(0,462000000,transition),
             "test-exit-transition-final-order")
        order.append("final-stop")
        synthetic_owned_wait()
        need(exit_transition_owned_wait_ok(0,462000000,462000000,transition),
             "test-exit-transition-final-order")
        need(order==["pidfd-observed","final-stop","owned-wait"] and ready.calls==[0],
             "test-exit-transition-final-order")
        blocked=[]
        event=FakePoll([(fd,select.POLLIN|select.POLLHUP)]).poll(0)
        if event==[(fd,select.POLLIN)] and exit_transition_stop_ok(0,462000000,transition):
            blocked.append("owned-wait")
        event=FakePoll([(fd,select.POLLIN)]).poll(0)
        if event==[(fd,select.POLLIN)] and exit_transition_stop_ok(0,462000001,transition):
            blocked.append("owned-wait")
        need(not blocked,"test-exit-transition-final-order")
    finally:
        compiler_anchor=old_anchor;prepare_pidfd_ppoll=old_prepare
        time.monotonic_ns=old_clock
    return positive,negative

def test_initial_zombie_transition():
    # Actual monitor functions with synthetic process/PIDFD/stat inputs only.
    # V3's literal subpredicate remains unobserved; this is a distinct method.
    global proc_identity,compiler_anchor,prepare_pidfd_ppoll
    old_identity=proc_identity;old_anchor=compiler_anchor;old_prepare=prepare_pidfd_ppoll
    old_clock=time.monotonic_ns;old_affinity=os.sched_getaffinity
    old_read=Path.read_text;old_resolve=Path.resolve
    pid=123;fd=11;cpu=2;identity=(987654,100,pid,pid)
    root=Path("/public-fixture/lx-duckdb130-whole-public-archive-v4")
    anchor=(Path("/public-fixture/clang-23"),(1,2,3,4,5,6,7,8,9))
    positive=negative=0
    trace=[]
    def sample(expect,*,before=identity,state="Z",fdtext="Pid:\t123\n",aff={cpu},
               identity_error=None,affinity_error=None,read_error=None):
        nonlocal positive,negative
        global proc_identity
        trace.clear()
        def pi(n):
            trace.append("identity")
            need(n==pid,"test-zombie-transition")
            if identity_error is not None:raise identity_error
            return before,state
        def read(p,*args,**kwargs):
            trace.append("fdinfo")
            need(p==Path("/proc/self/fdinfo")/str(fd),"test-zombie-transition")
            if read_error is not None:raise read_error
            return fdtext
        def affinity(n):
            trace.append("affinity")
            need(n==pid,"test-zombie-transition")
            if affinity_error is not None:raise affinity_error
            return aff
        def resolve(p,*args,**kwargs):
            trace.append("ordinary-exe")
            raise FileNotFoundError(2,"synthetic")
        proc_identity=pi;Path.read_text=read;os.sched_getaffinity=affinity
        Path.resolve=resolve;time.monotonic_ns=lambda:0
        try:actor_sample(pid,identity,fd,cpu,root)
        except Exception as e:
            if expect=="zombie":
                need(type(e) is InitialZombie and exit_transition_eligible(CURRENT_PHASE,e) and
                     diagnostic(e,CURRENT_PHASE)["holdCode"]=="process-identity-zombie" and
                     trace==["identity","fdinfo","affinity"],"test-zombie-transition")
                positive+=1
                return e
            if expect=="old-exe":
                need(type(e) is FileNotFoundError and CURRENT_PHASE=="sample-process-executable" and
                     exit_transition_eligible(CURRENT_PHASE,e) and trace==["identity","fdinfo","affinity","ordinary-exe"],
                     "test-zombie-transition")
                positive+=1
            else:
                need(not exit_transition_eligible(CURRENT_PHASE,e),"test-zombie-transition")
                if expect=="mismatch":
                    need(diagnostic(e,CURRENT_PHASE)["holdCode"]=="process-identity-mismatch" and
                         trace==["identity"],"test-zombie-transition")
                negative+=1
        else:raise Hold("test-zombie-transition")
        return None
    class FakePoll:
        def __init__(self,events):self.events=events;self.calls=[]
        def poll(self,n):self.calls.append(n);return self.events
    begin=0;last=4000000000;completed=4002000000
    due=next_tick(begin,completed);attempt=due+100000;interval=SLOW
    def settle(expect,error,*,phase="sample-initial-identity",valid=373,attempts=374,
               events=None,times=None,expected_anchor=anchor,d=due,i=interval,actual_fd=fd):
        nonlocal positive,negative
        global compiler_anchor,prepare_pidfd_ppoll
        poll=FakePoll([(fd,select.POLLIN)] if events is None else events)
        deadline=min(d+i,last+MAX_GAP,attempt+MAX_GAP,begin+120*10**9)
        clock=iter((attempt,deadline) if times is None else times)
        time.monotonic_ns=lambda:next(clock)
        compiler_anchor=lambda rp:expected_anchor
        def fake_prepare(selected):
            need(selected==actual_fd,"test-zombie-transition")
            def invoke(ns):
                events=poll.poll(ns);return len(events),events,None
            return invoke
        prepare_pidfd_ppoll=fake_prepare
        try:r=settle_exit_transition(root,poll,actual_fd,anchor,phase,error,valid,attempts,
                                    begin,last,completed,attempt,d,i)
        except (Hold,FileNotFoundError):
            need(not expect,"test-zombie-transition");negative+=1;return
        need(expect and poll.calls==[deadline-attempt] and
             r["terminalIdentityObservation"]=={"state":"Z","exactFullIdentityRejoined":True,
                  "samePidfdPidRejoined":True,"sameChildAffinityRejoined":True} and
             r["priorValidSamples"]==373 and r["incompleteAttemptIndex"]==374 and
             r["incompleteAttemptNotCounted"] and r["sameSelectedPidfd"] and
             r["eventMask"]==select.POLLIN and r["compilerAnchorRejoined"] and
             exit_transition_stop_ok(begin,deadline,r) and
             exit_transition_owned_wait_ok(begin,deadline,deadline,r) and
             not exit_transition_stop_ok(begin,deadline+1,r) and
             not exit_transition_owned_wait_ok(begin,deadline,deadline+1,r),
             "test-zombie-transition")
        positive+=1
    try:
        z=sample("zombie")
        for j in range(4):
            b=list(identity);b[j]+=1
            sample("mismatch",before=tuple(b))
        sample("mismatch",before=(identity[0]+1,*identity[1:]),state="S")
        sample("hold",fdtext="Pid:\t124\n")
        sample("hold",fdtext="Pid:\t123\nPid:\t123\n")
        sample("hold",fdtext="Other:\t123\n")
        sample("hold",aff={cpu+1})
        sample("hold",affinity_error=ProcessLookupError(3,"synthetic"))
        sample("hold",read_error=FileNotFoundError(2,"synthetic"))
        sample("hold",identity_error=FileNotFoundError(2,"synthetic"))
        sample("hold",identity_error=ValueError("synthetic"))
        sample("old-exe",state="S")
        settle(True,z)
        deadline=exit_transition_deadline(begin,last,completed,attempt,due,interval,373,374)
        settle(False,z,times=(attempt,deadline+1))
        settle(False,z,times=(deadline+1,))
        settle(False,z,events=[])
        settle(False,z,events=[(fd+1,select.POLLIN)])
        settle(False,z,events=[(fd,select.POLLIN|select.POLLHUP)])
        settle(False,z,events=[(fd,select.POLLIN|select.POLLERR)])
        settle(False,z,events=[(fd,select.POLLNVAL)])
        settle(False,z,events=[(fd,select.POLLIN),(fd+1,select.POLLIN)])
        settle(False,z,valid=0,attempts=1)
        settle(False,z,attempts=375)
        settle(False,z,d=due+1)
        settle(False,z,i=FAST)
        settle(False,z,phase="sample-second-identity")
        settle(False,z,phase="sample-zombie-fdinfo-affinity")
        settle(False,Hold("process-identity-zombie"))
        settle(False,InitialZombie("process-identity-mismatch"))
        settle(False,FileNotFoundError(2,"synthetic"))
        settle(False,z,expected_anchor=(anchor[0],(9,)*9))
        settle(False,z,actual_fd=-1)
        need(positive==3 and negative==32,"test-zombie-transition")
    finally:
        proc_identity=old_identity;compiler_anchor=old_anchor;prepare_pidfd_ppoll=old_prepare
        time.monotonic_ns=old_clock;os.sched_getaffinity=old_affinity
        Path.read_text=old_read;Path.resolve=old_resolve
    return positive,negative

def test_precise_pidfd_poll():
    # Exact ABI call with a fabricated libc function, never real pidfd/process.
    global compiler_anchor,prepare_pidfd_ppoll
    from unittest.mock import patch
    from types import SimpleNamespace
    positives=negative=0
    def ok(test):
        nonlocal positives
        need(test,"test-precise-pidfd-poll");positives+=1
    def bad(fn,code):
        nonlocal negative
        try:fn()
        except Hold as e:need(e.args==(code,),"test-precise-pidfd-poll");negative+=1
        else:raise Hold("test-precise-pidfd-poll")
    fd=11;calls=[]
    class FakeLibcPPoll:
        def __init__(self,mode="threshold"):self.mode=mode
        def __call__(self,watched,count,timespec,mask):
            p=watched._obj;t=timespec._obj
            ns=int(t.tv_sec)*1000000000+int(t.tv_nsec)
            calls.append((int(p.fd),int(p.events),count,ns,mask is None))
            if self.mode=="error":ctypes.set_errno(4);return -1
            if self.mode=="empty" or ns<500000:return 0
            p.revents=select.POLLIN if self.mode=="threshold" else select.POLLIN|select.POLLHUP
            return 1
    with patch("ctypes.CDLL",return_value=SimpleNamespace(ppoll=FakeLibcPPoll())):
        invoke=prepare_pidfd_ppoll(fd)
        rc,ev,err=invoke(750000)
        # Old floor to 0ms cannot observe a synthetic event at +500us.
        ok(750000//1000000==0 and 0<500000<=750000 and rc==1 and ev==[(fd,select.POLLIN)] and err is None)
        ok(calls==[(fd,select.POLLIN,1,750000,True)])
        bad(lambda:invoke(750000),"exit-transition-deadline")
        ok(len(calls)==1)
    for mode,shape in (("empty","empty"),("other","other-mask"),("error","syscall-error")):
        with patch("ctypes.CDLL",return_value=SimpleNamespace(ppoll=FakeLibcPPoll(mode))):
            rc,ev,err=prepare_pidfd_ppoll(fd)(750000)
        rr=settlement_event_record(fd,rc,ev,err)
        ok(rr["eventShape"]==shape and rr["errnoCode"]==(4 if mode=="error" else None))
    ok(settlement_event_record(fd,1,[(fd+1,select.POLLIN)],None)["eventShape"]=="wrong-fd")
    ok(settlement_event_record(fd,2,[(fd,select.POLLIN),(fd+1,select.POLLIN)],None)["eventShape"]=="invalid-shape")
    bad(lambda:prepare_pidfd_ppoll(-1),"exit-ppoll-abi")
    with patch("ctypes.CDLL",return_value=SimpleNamespace()):
        bad(lambda:prepare_pidfd_ppoll(fd),"exit-ppoll-abi")
    # Exact V8 95/96 count shape with synthetic clocks, same original D.
    old_anchor=compiler_anchor;old_prepare=prepare_pidfd_ppoll;old_clock=time.monotonic_ns
    begin=0;last=100000000;completed=100500000;due=next_tick(begin,completed);attempt=due+100000
    deadline=exit_transition_deadline(begin,last,completed,attempt,due,FAST,95,96)
    start=deadline-750000;root=Path("/public-fixture");anchor=(root/"clang",(1,2,3,4,5,6,7,8,9))
    error=FileNotFoundError(2,"synthetic-not-publishable")
    selected=[]
    def test_settle(result,end):
        nonlocal selected
        global compiler_anchor,prepare_pidfd_ppoll
        selected=[];clock=iter((start,end));time.monotonic_ns=lambda:next(clock)
        compiler_anchor=lambda r:anchor
        def fake_prepare(selected_fd):
            need(selected_fd==fd,"test-precise-pidfd-poll")
            def call(ns):selected.append(ns);return result
            return call
        prepare_pidfd_ppoll=fake_prepare
        return settle_exit_transition(root,None,fd,anchor,"sample-process-executable",error,95,96,
                           begin,last,completed,attempt,due,FAST)
    try:
        rr=test_settle((1,[(fd,select.POLLIN)],None),start+500000)
        ok(selected==[750000] and rr["pollTimeoutNs"]==750000 and rr["deadlineOffsetNs"]==deadline and rr["incompleteAttemptNotCounted"])
        ok(EXIT_SETTLEMENT_OBSERVATION["eventShape"]=="exact-pollin" and EXIT_SETTLEMENT_OBSERVATION["returnedWithinDeadline"])
        bad(lambda:test_settle((0,[],None),deadline),"exit-transition-not-ready")
        ok(selected==[750000] and EXIT_SETTLEMENT_OBSERVATION["eventShape"]=="empty" and EXIT_SETTLEMENT_OBSERVATION["pollTimeoutNs"]==750000)
        bad(lambda:test_settle((-1,[],4),start+250000),"exit-ppoll-syscall")
        ok(selected==[750000] and EXIT_SETTLEMENT_OBSERVATION["eventShape"]=="syscall-error" and EXIT_SETTLEMENT_OBSERVATION["errnoCode"]==4)
        bad(lambda:test_settle((1,[(fd,select.POLLIN)],None),deadline+1),"exit-transition-deadline")
        ok(selected==[750000] and EXIT_SETTLEMENT_OBSERVATION["returnedWithinDeadline"] is False)
        bad(lambda:test_settle((1,[(fd,select.POLLIN|select.POLLHUP)],None),start+500000),"exit-transition-not-ready")
        bad(lambda:test_settle((1,[(fd,select.POLLIN)],4),start+500000),"exit-transition-not-ready")
    finally:
        compiler_anchor=old_anchor;prepare_pidfd_ppoll=old_prepare;time.monotonic_ns=old_clock
    return positives,negative

def test_paused_snapshot():
    global proc_identity,pause_policy,output_cap
    old_identity,old_policy,old_cap=proc_identity,pause_policy,output_cap
    old_clock,old_sleep=time.monotonic_ns,time.sleep
    old_poll,old_signal=select.poll,signal.pidfd_send_signal
    pid,fd,cpu=187,19,3
    identity=(1001,100,pid,pid);anchor=(Path("/public-fixture/clang"),tuple(range(9)))
    root=Path("/public-fixture/duckdb")
    positive=negative=0
    def case(fault=None,expected=None):
        nonlocal positive,negative
        global proc_identity,pause_policy,output_cap
        now=[0];state=["R"];trace=[];policy_n=[0];deadline=5_000_000
        # Each mock syscall only records synthetic IDs and exact effective budget.
        class Q:
            def register(self,n,mask):
                need((n,mask)==(fd,select.POLLIN),"test-paused-snapshot")
            def poll(self,n):
                need(n==0,"test-paused-snapshot")
                if fault=="ready":return [(fd,select.POLLIN)]
                if fault=="wrong-fd":return [(fd+1,select.POLLIN)]
                if fault=="hup":return [(fd,select.POLLHUP)]
                if fault=="stop-exit" and "stop" in trace:return [(fd,select.POLLIN)]
                if fault=="resume-exit" and "resume" in trace:return [(fd,select.POLLIN)]
                return []
        def fake_identity(n):
            need(n==pid,"test-paused-snapshot")
            i=identity if fault not in ("identity","stopped-identity") or (fault=="stopped-identity" and state[0]!="T") else (123,100,pid,pid)
            z=("T" if fault=="initial-stopped" else "t" if fault=="traced" else "Z" if fault=="zombie" else "?" if fault=="unknown-state" else state[0])
            return i,z
        def fake_policy(n,f,c,r,an,d):
            need((n,f,c,r,an,d)==(pid,fd,cpu,root,anchor,deadline),"test-paused-snapshot")
            policy_n[0]+=1;trace.append("policy-"+state[0])
            if fault=="affinity":raise Hold("pidfd-affinity")
            if fault=="changed-anchor":raise Hold("pause-compiler")
            if fault=="threads":raise Hold("pause-policy")
            if fault=="file-cap":raise Hold("process-file-cap")
            if fault=="memory-cap":raise Hold("process-memory")
            if fault=="reserve":raise Hold("memory-floor")
            if fault=="stopped-reserve" and state[0]=="T":raise Hold("memory-floor")
            if fault=="resume-reserve" and "resume" in trace:raise Hold("memory-floor")
            if fault=="final-deadline" and "resume" in trace:now[0]=deadline+1
            return 1000-policy_n[0],10+policy_n[0],100+policy_n[0]
        def fake_signal(n,s):
            need(n==fd and s in (signal.SIGSTOP,signal.SIGCONT),"test-paused-snapshot")
            if s==signal.SIGSTOP:
                trace.append("stop")
                if fault=="stop-error":raise ProcessLookupError(3,"synthetic")
                if fault=="late-stop":now[0]=deadline+1
                if fault!="no-stop":state[0]="T"
            else:
                trace.append("resume")
                need(state[0]=="T","test-paused-snapshot")
                if fault=="resume-error":raise ProcessLookupError(3,"synthetic")
                if fault=="late-resume":now[0]=deadline+1
                if fault!="no-resume":state[0]="R"
        def fake_cap(r,deadline_ns):
            need(r==root and deadline_ns==deadline and state[0]=="T","test-paused-snapshot")
            trace.append("snapshot")
            if fault=="snapshot-h":raise Hold("inventory-unstable")
            if fault=="overcap":raise Hold("inventory-cap")
            if fault=="external-resume":state[0]="R"
            if fault=="late-snapshot":now[0]=deadline+1
            if fault=="exact-boundary":now[0]=deadline
        proc_identity=fake_identity;pause_policy=fake_policy;output_cap=fake_cap
        time.monotonic_ns=lambda:now[0]
        time.sleep=lambda seconds:now.__setitem__(0,now[0]+max(1,int(round(seconds*1e9))))
        select.poll=Q;signal.pidfd_send_signal=fake_signal
        pause_reset(True)
        try:r=paused_output_cap(pid,identity,fd,cpu,root,anchor,deadline)
        except Exception as e:
            need(expected is not None and (safe_hold_code(e)==expected or
                 (expected=="process-lookup" and type(e) is ProcessLookupError)) and
                 PAUSE_STATS["completed"]==0,"test-paused-snapshot")
            if fault in ("snapshot-h","overcap","external-resume","late-snapshot","stopped-reserve",
                         "stopped-identity","late-stop","no-stop","stop-error","stop-exit"):
                need("resume" not in trace,"test-paused-snapshot")
            need(not exit_transition_eligible(CURRENT_PHASE,e),"test-paused-snapshot")
            negative+=1
        else:
            need(expected is None and r==(996,14,104) and PAUSE_STATS["completed"]==1 and
                 PAUSE_STATS["stopRequests"]==PAUSE_STATS["stoppedVerified"]==
                 PAUSE_STATS["snapshotsCompleted"]==PAUSE_STATS["resumeRequests"]==
                 PAUSE_STATS["resumedVerified"]==1 and
                 trace==["policy-R","stop","policy-T","snapshot","policy-T","resume","policy-R"],
                 "test-paused-snapshot")
            positive+=1
    try:
        case();case("exact-boundary")
        for fault,expected in (
            ("ready","pause-pidfd"),("wrong-fd","pause-pidfd"),("hup","pause-pidfd"),
            ("identity","pause-identity"),("initial-stopped","pause-state"),("traced","pause-state"),
            ("zombie","pause-state"),("unknown-state","pause-state"),("affinity","pidfd-affinity"),
            ("changed-anchor","pause-compiler"),("threads","pause-policy"),("file-cap","process-file-cap"),
            ("memory-cap","process-memory"),("reserve","memory-floor"),("stop-error","process-lookup"),
            ("late-stop","pause-deadline"),("no-stop","pause-deadline"),("stop-exit","pause-pidfd"),
            ("stopped-identity","pause-identity"),("stopped-reserve","memory-floor"),
            ("snapshot-h","inventory-unstable"),("overcap","inventory-cap"),
            ("external-resume","pause-state"),("late-snapshot","pause-deadline"),
            ("resume-error","process-lookup"),("late-resume","pause-deadline"),
            ("no-resume","pause-deadline"),("resume-exit","pause-pidfd"),
            ("resume-reserve","memory-floor"),("final-deadline","pause-deadline")):
            case(fault,expected)
    finally:
        proc_identity=old_identity;pause_policy=old_policy;output_cap=old_cap
        time.monotonic_ns=old_clock;time.sleep=old_sleep
        select.poll=old_poll;signal.pidfd_send_signal=old_signal
        pause_reset(False);reset_child_diagnostics()
    need(positive==2 and negative==30,"test-paused-snapshot")
    return positive,negative

def selftest():
    public_inputs()
    v=public_module(PARSER)
    good=typed(fixture(),v)
    need(good["wire"]==WIRE and good["flags"]==4 and good["bodyBytes"]==8-1 and
         good["symbolIndex"]==0 and good["sameNameDefinedNonlocalCandidates"]==1,"test-typed")
    good2=typed(fixture(flags=0),v)
    need(good2["flags"]==0,"test-strong")
    negatives=0
    def negative(f):
        nonlocal negatives
        try: f()
        except (Hold,v.Hold,ValueError,UnicodeError,KeyError): negatives+=1
        else: raise Hold("negative-test-accepted")
    for x in (fixture(flags=1),fixture(flags=2),fixture(duplicate=4),
              fixture(duplicate=1),fixture(flags=1,duplicate=4),fixture(wire=0x7f),
              fixture(body=b""),fixture()[:-1],fixture(body=b"\x00\x00")):
        negative(lambda x=x:typed(x,v))
    memory_ok((FRESH+MIB,FRESH,None,None),True)
    negative(lambda:memory_ok((FRESH+MIB,FRESH-1,None,None),True))
    negative(lambda:memory_ok((FRESH+PROTECTED,FRESH,None,None),True))
    negative(lambda:memory_ok((FRESH+MIB,FRESH,FRESH,FRESH-1),True))
    need(disk_ok((1,1569*MIB),(1,1569*MIB),True) and
         not disk_ok((1,1569*MIB-1),(1,1569*MIB-1),True) and
         disk_ok((1,1025*MIB),(2,544*MIB),True),"test-disk")
    need(next_tick(0,0)==FAST and next_tick(0,FIRST-1)==FIRST-1+FAST and
         next_tick(0,FIRST)==FIRST+SLOW,"test-schedule")
    memory_ok((TYPED_FRESH+MIB,TYPED_FRESH,None,None),True,True)
    memory_ok((TYPED_INTERNAL+MIB,TYPED_INTERNAL,None,None),True,True,False)
    memory_ok((TYPED_PROTECTED+MIB,TYPED_PROTECTED,None,None),False,True)
    negative(lambda:memory_ok((TYPED_FRESH+MIB,TYPED_FRESH-1,None,None),True,True))
    negative(lambda:memory_ok((TYPED_INTERNAL+MIB,TYPED_INTERNAL-1,None,None),True,True,False))
    negative(lambda:memory_ok((TYPED_PROTECTED+MIB,TYPED_PROTECTED-1,None,None),False,True))
    negative(lambda:memory_ok((TYPED_PROTECTED*2,TYPED_PROTECTED,None,None),False,True))
    need(disk_ok((1,1553*MIB),(1,1553*MIB),True,True) and
         not disk_ok((1,1553*MIB-1),(1,1553*MIB-1),True,True),"test-typed-disk")
    for n in ("wrong/a","../apache-arrow-20.0.0/a","apache-arrow-20.0.0/../bad",
              "/apache-arrow-20.0.0/a","apache-arrow-20.0.0//a"):
        negative(lambda n=n:relative_member(n,ROOTS[0]))
    negative(lambda:public_url("https://example.invalid/a"))
    negative(lambda:public_url("http://github.com/a"))
    synthetic=Path("/public-fixture/lx-arrow-float16-public-repro-v6")
    src,sdk,compiler=paths(synthetic)
    obj=synthetic/"out"/"float16.o";dep=synthetic/"out"/"float16.d"
    cc=[str(compiler),"-cc1","-triple","wasm32-unknown-wasip1","-emit-obj",
        "-o",str(obj),"-dependency-file",str(dep),"-MT",str(obj),str(src)]
    raw=(" ".join('"'+x+'"' for x in cc)+"\n").encode()
    need(expansion(synthetic,raw)==cc,"test-one-expansion")
    negative(lambda:expansion(synthetic,raw+raw))
    negative(lambda:validate_cc1(synthetic,cc[:-1]+["/wrong.cpp"]))
    negative(lambda:validate_cc1(synthetic,cc[:-1]+["@response",str(src)]))
    negative(lambda:validate_cc1(synthetic,cc[:-1]+["-load",str(src)]))
    need(child_wall_ok(42,42+120*10**9) and
         not child_wall_ok(42,42+120*10**9+1) and not child_wall_ok(42,41),
         "test-child-wall")
    need(output_precharge(MAX_OUTPUT-1,1)==MAX_OUTPUT,"test-output-cap")
    negative(lambda:output_precharge(MAX_OUTPUT,1))
    negative(lambda:output_precharge(0,MAX_FILE+1))
    need(negatives==29,"test-count")
    # Three source-level counterexamples had identical V3 public H rows.
    # V4 classifies them by exact fixed phase/class/errno, never their messages.
    mock_private="synthetic-not-publishable-diagnostic-text"
    observed=[
        diagnostic(FileNotFoundError(2,mock_private),"sample-executable"),
        diagnostic(PermissionError(1,mock_private),"sample-prlimit"),
        diagnostic(OSError(5,mock_private),"post-guard")]
    need(observed==[
        {"phase":"sample-executable","classCode":"file-not-found","errnoCode":2,"holdCode":None},
        {"phase":"sample-prlimit","classCode":"permission","errnoCode":1,"holdCode":None},
        {"phase":"post-guard","classCode":"os","errnoCode":5,"holdCode":None}],"test-diagnostic-classes")
    reset_child_diagnostics()
    set_phase("sample-executable")
    first=remember_failure(FileNotFoundError(2,mock_private))
    set_phase("release-close")
    cleanup=diagnostic(OSError(9,mock_private))
    need(remember_failure(OSError(9,mock_private))==first and
         cleanup["phase"]=="release-close" and mock_private not in enc([first,cleanup]).decode(),
         "test-original-sticky")
    need(diagnostic(OSError(999,mock_private),"not-a-phase")=={
         "phase":"unknown","classCode":"os","errnoCode":None,"holdCode":None},"test-diagnostic-bound")
    need(safe_hold_code(Hold(mock_private))=="hold-unclassified" and
         safe_hold_code(Hold("child-wall"))=="child-wall","test-safe-hold")
    reset_child_diagnostics()
    exit_positive,exit_negative=test_exit_transition()
    precise_positive,precise_negative=test_precise_pidfd_poll()
    zombie_positive,zombie_negative=test_initial_zombie_transition()
    pause_positive,pause_negative=test_paused_snapshot()
    reset_child_diagnostics()
    print(json.dumps({"stage":"source-only-selftest","syntheticNegative":negatives,
                      "syntheticDistinctFailureLabels":3,
                      "syntheticExitTransitionPositive":exit_positive,
                      "syntheticPrecisePidfdPollPositive":precise_positive,"syntheticPrecisePidfdPollNegative":precise_negative,
                      "syntheticExitTransitionNegative":exit_negative,
                      "syntheticInitialZombiePositive":zombie_positive,
                      "syntheticInitialZombieNegative":zombie_negative,
                      "syntheticPausedSnapshotPositive":pause_positive,
                      "syntheticPausedSnapshotNegative":pause_negative,
                      "actualPauseSignals":0,
                      "syntheticFinalStopAndOwnedWaitBoundariesAndPreReapOrder":True,
                      "publicRecipeBlobsVerified":3,"actualCompilerStarts":0,
                      "actualNetworkRequests":0,"actualGuestStarts":0},sort_keys=True))

def main():
    need(len(sys.argv) in (2,3),"cli")
    stage=sys.argv[1]
    if stage=="selftest" and len(sys.argv)==2:
        selftest();return
    need(len(sys.argv)==3 and stage in ("prepare","probe","compile","prove"),"cli-stage")
    root=Path(sys.argv[2])
    need(root.is_absolute() and root==Path(os.path.normpath(str(root))) and
         root.name=="lx-arrow-float16-public-repro-v6" and not root.is_symlink(),"controlled-root")
    if stage!="prepare":
        need(root==root.resolve(strict=True) and root.is_dir(),"controlled-root")
    set_phase(stage+"-entry")
    {"prepare":prepare,"probe":probe,"compile":compile_one,"prove":prove}[stage](root)

def failure_notice(code,e=None):
    # Stable bounded scope, including an explicit no-start/read marker state.
    # Marker presence is not proof of child acquisition or release.
    record={"status":"HOLD","code":code,
            "originalFailure":remember_failure(e) if e is not None else ORIGINAL_FAILURE,
            "secondaryFailure":SECONDARY_FAILURE,
            "lastAcceptedChild":LAST_CHILD_SUMMARY}
    if len(sys.argv)>=2 and sys.argv[1] in ("selftest","prepare","probe","compile","prove"):
        record["stage"]=sys.argv[1]
    if len(sys.argv)==3 and sys.argv[1] in ("probe","compile","prove"):
        stage=sys.argv[1]; root=Path(sys.argv[2])
        if root.is_absolute() and root.name=="lx-arrow-float16-public-repro-v6":
            label={"probe":"metadata","compile":"native","prove":"typed-read"}[stage]
            record["stage"]=stage
            record["selectedStageMarkerPresent"]=os.path.lexists(root/"out"/(label+".started"))
            if stage=="prove": record["typedChildStarts"]=0
    print(json.dumps(record,sort_keys=True))

if __name__=="__main__":
    try:
        main()
    except Hold as e:
        # Stable internal messages; do not print raw paths, argv or compiler logs.
        failure_notice(safe_hold_code(e),e)
        sys.exit(2)
    except Exception as e:
        # Imported parser or OS error messages can carry native data/paths.
        failure_notice("unexpected-bounded-stage-failure",e)
        sys.exit(2)
