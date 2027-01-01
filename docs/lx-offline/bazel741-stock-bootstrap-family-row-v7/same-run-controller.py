#!/usr/bin/env python3
"""Source-only same-job public Bazel bootstrap → host metadata/query chain.

The independently selected public runner workflow must pin this file and the
exact helper module bytes, and choose a complete authorized role contract.
No actual launch occurs on import. No private input or service/account sharing.
Separate serial Python stage controllers are necessary: each family guard
irreversibly drops its own parent hard address space to 128 MiB after launch.
"""
import ctypes,errno,hashlib,importlib.util,json,os,pwd,re,resource,select,signal,stat,subprocess,sys,time,types
from pathlib import Path
M=1024*1024;G=1024*M
CG=Path("/sys/fs/cgroup")
HOST_FLOOR=8069840896
# Filled from the exact independently reviewed public helper source set
# before freezing the prospective controller/wrapper. No runtime provider swap.
SOURCE_PINS={"inspect_official_bazel_install_zip":["inspect-official-bazel-install-zip.py",[11388,"1a27291adc9c3c5cd781259cdbe74a71c89d8e0c64b438a4592057ffb716d524"]],"stock_bootstrap_boundaries":["stock_bootstrap_boundaries.py",[37656,"ed9870a59b9bcf4d141d8e91845d21afcdce0555b687bf131fdc87aeafae6d90"]],"host_thread_baseline":["host_thread_baseline.py",[4602,"f19223d21026c8d77a1518376410483882ac70587b54611dd665e836728bd9e9"]],"bootstrap_forest":["bootstrap_forest.py",[25861,"ad08ace3aec8640f9031bab13d861f9eae701bf02361845e85d622b82c50b9f7"]],"bootstrap_family_guard":["bootstrap-family-guard.py",[30280,"faec660efff693fe776a9b1a97d6ddfa03186167e61d82ace5b250840a83b302"]],"preowned_install_handoff":["preowned_install_handoff.py",[9548,"f22dd4dfd202d81607c78cb7a691d504c747a533bf99c4db9d264a86e9e6320a"]],"prepare_stock_host_configure_preowned":["prepare-stock-host-configure-preowned.py",[11281,"93710a304aea81973470918a85dfb504a389e278045489c603ec49dc2ccd2db9"]],"host_workspace_log":["host_workspace_log.py",[14911,"b59f3b5b7d5e25114556cc9b9f308ff4a352fcb0593b0c8bab7ac3d04306ffbc"]],"stock_local_log":["stock_local_log.py",[4188,"2986582e7072bb7da50df0747521a668f1e831438b51e074891018b125f67f2b"]],"verify_generated_host_repos":["verify_generated_host_repos.py",[8692,"300eb7c86fbdbbdbfed137eff7ed0b9059ede3f1a3fa0694ba87fcd132cbb1c0"]],"stock_host_inventory":["stock_host_inventory.py",[31034,"9ccc588c5c421c740a2f58f946fb7dd07173f654aff6dfdedc67be4000f2cc12"]],"host_forest":["host_forest.py",[23213,"6e95bb039699d03b6a29095f4d7e320809ec8277d13f3a750d234b5ecbfc3733"]],"host_family_preowned_guard":["host-family-preowned-guard.py",[29751,"5907fcc78154f113be0932c37805858a8f41762d977c57d2bd2f6909420c3188"]],"same_run_material_acquisition":["same-run-material-acquisition.py",[27013,"4142b57772d199491d873ddcde5238f919470823d1015ea7f721b3037f152dc1"]]}
PREEXEC_LOADER="import hashlib,os,re,stat,sys\nfrom pathlib import Path\ndef ident(s):\n    return (s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns)\ntry:\n    p=Path(sys.argv[1]);n=int(sys.argv[2]);sha=sys.argv[3]\n    if not (p.is_absolute() and p.resolve(strict=True)==p and 0<n<=262144 and re.fullmatch(r\"[0-9a-f]{64}\",sha)):\n        raise ValueError()\n    a=p.lstat()\n    if not (stat.S_ISREG(a.st_mode) and a.st_nlink==1 and a.st_size==n):\n        raise ValueError()\n    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)\n    with os.fdopen(fd,\"rb\") as f:\n        if ident(os.fstat(f.fileno()))!=ident(a):\n            raise ValueError()\n        b=f.read(n+1)\n        if not (len(b)==n and hashlib.sha256(b).hexdigest()==sha and ident(os.fstat(f.fileno()))==ident(p.lstat())==ident(a) and p.resolve(strict=True)==p):\n            raise ValueError()\n    code=compile(b,str(p),\"exec\")\nexcept Exception:\n    print('{\"stage\":\"same-run-terminal\",\"status\":\"H\",\"code\":\"controller-preexec-source-pin\",\"noRetry\":true}',flush=True)\n    raise SystemExit(2)\nsys.argv=[str(p)]+sys.argv[4:]\ng={\"__name__\":\"__main__\",\"__file__\":str(p),\"__package__\":None,\"__cached__\":None}\nexec(code,g)"
class Hold(Exception):pass
def need(c,code):
    if not c:raise Hold(code)
def st9(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def pin_bytes(b):return [len(b),hashlib.sha256(b).hexdigest()]
def encoded(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def tick(d):need(type(d) is int and time.monotonic_ns()<=d,"controller-deadline")
def emit(stage,**safe):
    print(json.dumps({"stage":stage,**safe},sort_keys=True,separators=(",",":")),flush=True)
def small(path,cap=65536):
    with open(path,"rb") as f:b=f.read(cap+1)
    need(len(b)<=cap,"controller-read-cap");return b.decode("ascii","strict")
def uint(x):need(re.fullmatch(r"0|[1-9][0-9]{0,19}",x) is not None,"controller-numeric");return int(x)
def fields(path):
    out={}
    for l in small(path).splitlines():
        a=l.split();need(len(a)==2 and a[0] not in out,"controller-resource-shape");out[a[0]]=uint(a[1])
    return out
def root_path(s):
    need(type(s) is str and s.startswith("/") and all(c not in ("",".","..") for c in s[1:].split("/")) and
         not any(c in s for c in ("\0","\r","\n",":")),"controller-path")
    p=Path(s)
    need(p.resolve(strict=True)==p,"controller-path")
    return p
def read_pin(path,cap,expected=None,allow_empty=False):
    need(path.resolve(strict=True)==path,"controller-path")
    a=path.lstat();need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and int(not allow_empty)<=a.st_size<=cap,"controller-file-cap")
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    with os.fdopen(fd,"rb") as f:
        need(st9(a)==st9(os.fstat(f.fileno())),"controller-file-rejoin")
        b=f.read(cap+1);p=pin_bytes(b)
        need(len(b)==a.st_size<=cap and st9(a)==st9(os.fstat(f.fileno()))==st9(path.lstat()),"controller-file-rejoin")
    if expected is not None:need(p==expected,"controller-file-pin")
    return b,p
def read_json(path,cap,expected=None):
    raw,p=read_pin(path,cap,expected)
    def unique(rows):
        d={}
        for k,v in rows:need(k not in d,"controller-json-duplicate");d[k]=v
        return d
    x=json.loads(raw.decode("ascii"),object_pairs_hook=unique)
    need(encoded(x)==raw,"controller-json-canonical")
    return x,p
def save_json(path,x,cap):
    b=encoded(x);need(0<len(b)<=cap and not os.path.lexists(path),"controller-output-cap")
    parent=path.parent;need(parent.resolve(strict=True)==parent and parent.is_dir(),"controller-output-root")
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
    with os.fdopen(fd,"wb") as f:need(f.write(b)==len(b),"controller-output")
    _,p=read_pin(path,cap,pin_bytes(b));return p
def source_modules(root):
    need(type(SOURCE_PINS) is dict and SOURCE_PINS,"controller-source-roster")
    mods={}
    for name,(filename,pin) in SOURCE_PINS.items():
        need(re.fullmatch(r"[A-Za-z0-9_.-]+",filename) and "/" not in filename,"controller-source-path")
        raw,_=read_pin(root/filename,256*1024,pin)
        m=types.ModuleType(name);sys.modules[name]=m
        exec(compile(raw.decode("utf-8","strict"),"<pinned-public:"+filename+">","exec"),m.__dict__)
        mods[name]=m
    return mods
def meminfo():
    d={}
    for l in small("/proc/meminfo").splitlines():
        if l.startswith(("MemTotal:","MemAvailable:")):
            a=l.split();need(len(a)==3 and a[2]=="kB" and a[0] not in d,"controller-host-memory")
            d[a[0]]=uint(a[1])*1024
    need(set(d)=={"MemTotal:","MemAvailable:"} and 0<d["MemAvailable:"]<=d["MemTotal:"],"controller-host-memory")
    return d["MemTotal:"],d["MemAvailable:"]
def guard(root,show=False):
    total,available=meminfo()
    mem=uint(small(CG/"memory.max",64).strip());swap=uint(small(CG/"memory.swap.max",64).strip())
    pids=uint(small(CG/"pids.max",64).strip());a=small(CG/"cpu.max",64).split()
    need(len(a)==2,"controller-cpu-profile");quota,period=map(uint,a)
    current=uint(small(CG/"memory.current",64).strip());pc=uint(small(CG/"pids.current",64).strip())
    ev=fields(CG/"memory.events");pe=fields(CG/"pids.events")
    need({"max","oom","oom_kill"}<=ev.keys() and "max" in pe,"controller-resource-shape")
    v=os.statvfs(root);free=v.f_bavail*v.f_frsize
    need(mem==2*G and swap==0 and pids==64 and quota==period==100000 and
         0<current<=mem and 1<=pc<=pids and all(ev[k]==0 for k in ("max","oom","oom_kill")) and pe["max"]==0 and
         available>=HOST_FLOOR and total>=HOST_FLOOR and free>=1536*M,"controller-resource-hold")
    q={"hostMemTotal":total,"hostMemAvailable":available,"memoryMax":mem,"memorySwapMax":swap,
       "pidsMax":pids,"cpuQuota":quota,"cpuPeriod":period,"memoryCurrent":current,"pidsCurrent":pc,
       "memoryEvents":{k:ev[k] for k in ("max","oom","oom_kill")},"pidsEventsMax":pe["max"],"diskFree":free}
    if show:emit("same-run-resource",**q)
    return q
def privileges():
    need(os.getuid()==os.geteuid()==1001 and os.getgid()==os.getegid()==1001 and set(os.getgroups())<={1001},"controller-nonroot")
    status=dict(l.split(":",1) for l in small("/proc/self/status").splitlines() if ":" in l)
    need(status.get("CapEff","").strip()==status.get("CapPrm","").strip()=="0000000000000000" and
         status.get("NoNewPrivs","").strip()=="1" and status.get("Seccomp","").strip()=="2" and
         small("/proc/self/cgroup",4096)=="0::/\n","controller-privilege")
    matches=[];proc=[];bad=False
    for l in small("/proc/self/mountinfo",262144).splitlines():
        a=l.split();i=a.index("-")
        if a[i+1]=="cgroup2":matches.append(a)
        if a[4]=="/proc" and a[i+1]=="proc":proc.append(a)
        if a[4]=="/proc/meminfo":bad=True
    need(len(proc)==1 and proc[0][3]=="/" and not bad and len(matches)==1 and
         matches[0][3:5]==["/","/sys/fs/cgroup"] and "ro" in matches[0][5].split(","),"controller-cgroup-root")
    for n in ("cgroup.procs","cgroup.subtree_control","memory.max","memory.swap.max","pids.max","cpu.max"):
        need(not os.access(CG/n,os.W_OK),"controller-cgroup-control")
    for n in ("/var/run/docker.sock","/run/docker.sock"):
        try:s=os.stat(n)
        except FileNotFoundError:continue
        need(stat.S_ISSOCK(s.st_mode) and not os.access(n,os.W_OK,effective_ids=True),"controller-docker-socket")
def no_socket_fds():
    n=0
    with os.scandir("/proc/self/fd") as rows:
        for e in rows:
            n+=1;need(n<=32 and e.name.isascii() and e.name.isdigit(),"controller-fd")
            need(not os.readlink(e.path).startswith("socket:["),"controller-socket-fd")
    return n
def policy(deny_process=False):
    need(os.uname().machine=="x86_64","controller-architecture")
    class Filter(ctypes.Structure):
        _fields_=[("code",ctypes.c_ushort),("jt",ctypes.c_ubyte),("jf",ctypes.c_ubyte),("k",ctypes.c_uint32)]
    class Program(ctypes.Structure):
        _fields_=[("len",ctypes.c_ushort),("filter",ctypes.POINTER(Filter))]
    denied=(41,42,43,44,45,46,47,48,49,50,51,52,53,54,55,288,299,307,425,426,427)
    if deny_process:denied+=(56,57,58,435,109,112,203,272,308)
    rows=[(0x20,0,0,4),(0x15,1,0,0xc000003e),(0x06,0,0,0x80000000),
          (0x20,0,0,0),(0x35,0,1,0x40000000),(0x06,0,0,0x80000000)]
    for n in denied:rows.extend([(0x15,0,1,n),(0x06,0,0,0x00050001)])
    rows.append((0x06,0,0,0x7fff0000))
    f=(Filter*len(rows))(*(Filter(*x) for x in rows));p=Program(len(rows),f)
    libc=ctypes.CDLL(None,use_errno=True)
    need(libc.prctl(38,1,0,0,0)==0 and libc.prctl(22,2,ctypes.byref(p),0,0)==0,"controller-seccomp")
    s=dict(l.split(":",1) for l in small("/proc/self/status").splitlines() if ":" in l)
    need(s.get("Seccomp","").strip()=="2" and s.get("NoNewPrivs","").strip()=="1","controller-seccomp")
def clean_user():
    try:
        n=pwd.getpwuid(os.getuid()).pw_name
        need(re.fullmatch(r"[A-Za-z0-9_.-]{1,64}",n) is not None,"controller-user-label")
        return n,{"actualObservedPwdName":n,"actualBazelUserLabel":n,"actualBazelUserLabelKind":"observed-pwd-name"}
    except KeyError:
        n=str(os.getuid())
        return n,{"actualObservedPwdName":None,"actualBazelUserLabel":n,"actualBazelUserLabelKind":"numeric-uid-label-not-authenticated-username"}
def pidfd_id(fd,pid):
    l=[x.split() for x in small("/proc/self/fdinfo/%d"%fd,4096).splitlines() if x.startswith("Pid:")]
    need(l==[["Pid:",str(pid)]],"controller-pidfd")
def start_tick(pid):
    raw=small("/proc/%d/stat"%pid,4096);i=raw.rfind(")")
    need(i>0 and raw.startswith(str(pid)+" ("),"controller-proc")
    row=raw[i+2:].split();need(len(row)>=22,"controller-proc")
    return uint(row[19]),uint(row[1]),row[0]
def baseline():
    ids=[uint(v) for v in small(CG/"cgroup.procs",4096).splitlines()]
    need(1<=len(ids)<=64 and len(ids)==len(set(ids)) and os.getpid() in ids,"controller-cgroup-roster")
    out={p:start_tick(p)[0] for p in ids}
    need(set(uint(v) for v in small(CG/"cgroup.procs",4096).splitlines())==set(ids),"controller-cgroup-roster")
    return out
def check_stage_log(path,fd):
    a=os.fstat(fd);b=path.lstat()
    need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and 0<=a.st_size<=16*M and
         st9(a)==st9(b) and stat.S_ISREG(b.st_mode),"controller-stage-log-cap")
def wait_direct(p,fd,anchor,d,root,logs=()):
    po=select.poll();po.register(fd,select.POLLIN)
    while True:
        tick(d);guard(root)
        for path,logfd in logs:check_stage_log(path,logfd)
        q=po.poll(min(25,max(0,(d-time.monotonic_ns()+999999)//1000000)))
        if q:
            need(q==[(fd,select.POLLIN)],"controller-pidfd-event");break
    tick(d);pidfd_id(fd,p.pid);st,pp,state=start_tick(p.pid)
    need((st,pp)==anchor and state=="Z","controller-owned-z")
    rc=p.wait(timeout=max(0,(d-time.monotonic_ns())/1e9));tick(d)
    for path,logfd in logs:check_stage_log(path,logfd)
    tick(d);return rc
def only_no_children():
    try:r=os.waitid(os.P_ALL,0,os.WEXITED|os.WNOHANG|os.WNOWAIT)
    except ChildProcessError:return True
    return False if r is not None else False
def run_meta_command(argv,env,root,family_cpu,index):
    # Selected fixed host GCC --version/-dumpmachine/-print-prog-name only.
    # No process creation in child after preexec ack. Fast RC0 may finish
    # before live sampling; exact direct PIDFD/owned wait, hard limits, ack
    # and baseline rejoin instead of invented live sample.
    allowed=("cc1","cc1plus","as","collect2","ld","ar","nm","objdump","strip","cpp","gcov","c++filt")
    need(len(argv)==2 and (argv[1] in ("--version","-dumpmachine") or
         argv[1] in {"-print-prog-name="+n for n in allowed}),"metadata-argv")
    need(only_no_children(),"metadata-baseline");b=baseline();guard(root)
    out=root/("meta-%02d.stdout"%index);err=root/("meta-%02d.stderr"%index)
    readfd,writefd=os.pipe2(os.O_CLOEXEC);p=None;pf=None;known=False;deadline=time.monotonic_ns()+10*10**9
    def child():
        resource.setrlimit(resource.RLIMIT_AS,(384*M,384*M))
        resource.setrlimit(resource.RLIMIT_CPU,(5,5));resource.setrlimit(resource.RLIMIT_FSIZE,(M,M))
        resource.setrlimit(resource.RLIMIT_CORE,(0,0));os.sched_setaffinity(0,{family_cpu})
        policy(True);need(os.sched_getaffinity(0)=={family_cpu},"metadata-affinity")
        os.write(writefd,b"OK\n");os.close(writefd)
    try:
        with out.open("xb") as o,err.open("xb") as e:
            p=subprocess.Popen(argv,cwd=root,env=env,stdin=subprocess.DEVNULL,stdout=o,stderr=e,
                 pass_fds=(writefd,),close_fds=True,start_new_session=True,preexec_fn=child)
            os.close(writefd);writefd=-1
            poll=select.poll();poll.register(readfd,select.POLLIN)
            tick(deadline);events=poll.poll(max(0,(deadline-time.monotonic_ns())//1000000))
            need(bool(events) and os.read(readfd,4)==b"OK\n","metadata-policy-ack");tick(deadline)
            pf=os.pidfd_open(p.pid,0);pidfd_id(pf,p.pid);a=start_tick(p.pid)
            need(a[1]==os.getpid(),"metadata-direct-owner")
            rc=wait_direct(p,pf,a[:2],deadline,root);known=True
        need(rc==0 and baseline()==b and only_no_children(),"metadata-release")
        raw,op=read_pin(out,M);error,ep=read_pin(err,M,allow_empty=True)
        need(not error,"metadata-stderr")
        return raw.decode("utf-8","strict"),{"actualKnownDirectRelease":True,"actualRC":rc,"stdoutPin":op,"stderrPin":ep}
    finally:
        if p is not None and not known and pf is not None:
            # Only exact directly owned PIDFD, no group/cgroup signal. Any
            # failure leaves stage H, supervisor will not launch next role.
            try:
                pidfd_id(pf,p.pid);signal.pidfd_send_signal(pf,signal.SIGKILL)
                p.wait(timeout=3)
            except BaseException:pass
        if pf is not None:os.close(pf)
        os.close(readfd)
        if writefd>=0:os.close(writefd)
def file_identity_pin(path,cap=256*M,allow_empty=False,d=None):
    if d is None:d=time.monotonic_ns()+30*10**9
    tick(d)
    need(path.is_absolute() and path.resolve(strict=True)==path,"tool-canonical")
    a=path.lstat();need(stat.S_ISREG(a.st_mode) and a.st_nlink>=1 and int(not allow_empty)<=a.st_size<=cap,"tool-file")
    h=hashlib.sha256();n=0
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    with os.fdopen(fd,"rb") as f:
        need(st9(a)==st9(os.fstat(f.fileno())),"tool-rejoin")
        while True:
            tick(d);b=f.read(M)
            if not b:break
            n+=len(b);need(n<=cap,"tool-file");h.update(b)
        need(n==a.st_size and st9(a)==st9(os.fstat(f.fileno()))==st9(path.lstat()),"tool-rejoin")
    tick(d);return {"pin":[n,h.hexdigest()],"stat9":st9(a)}
def host_bins():
    bins=[]
    for p in (Path("/usr/bin"),Path("/usr/local/bin")):
        if p.is_dir() and p.resolve(strict=True)==p:bins.append(p)
    need(Path("/usr/bin") in bins,"metadata-path")
    return bins
def require_stock_host_tool(alias,real):
    roots=(Path("/usr/bin"),Path("/usr/local/bin"),Path("/usr/lib/gcc"))
    need(any(alias.is_relative_to(p) for p in roots) and any(real.is_relative_to(p) for p in roots) and
         alias.resolve(strict=True)==real and real.resolve(strict=True)==real,"tool-stock-root")
    for leaf in (alias,real):
        for q in [leaf.parent,*leaf.parent.parents]:
            st=q.lstat()
            need(stat.S_ISDIR(st.st_mode) and q.resolve(strict=True)==q and st.st_uid==0 and
                 not st.st_mode&0o022 and not os.access(q,os.W_OK),"tool-stock-root")
    q=real.lstat()
    need(stat.S_ISREG(q.st_mode) and q.st_uid==0 and q.st_mode&0o111 and not q.st_mode&0o022 and
         not os.access(real,os.W_OK),"tool-stock-root")
def resolve_tool(name,bins):
    need(type(name) is str and name and "\n" not in name and "\r" not in name and "\0" not in name,"tool-name")
    if name.startswith("/"):
        alias=Path(name)
    else:
        need(re.fullmatch(r"[A-Za-z0-9_+.-]+",name),"tool-name")
        xs=[b/name for b in bins if os.access(b/name,os.X_OK)]
        need(xs,"tool-name");alias=xs[0]
    need(alias.is_absolute() and all(c not in ("",".","..") for c in alias.parts[1:]),"tool-name")
    real=alias.resolve(strict=True);need(os.access(real,os.X_OK),"tool-name")
    require_stock_host_tool(alias,real);p=file_identity_pin(real)
    require_stock_host_tool(alias,real);need(st9(real.lstat())==p["stat9"],"tool-rejoin")
    return str(alias),str(real),p
def metadata_stage(root,family_cpu):
    root.mkdir(mode=0o700);bins=host_bins();user,u=clean_user()
    env={"PATH":":".join(map(str,bins)),"HOME":str(root),"TMPDIR":str(root),"LANG":"C","LC_ALL":"C","USER":user,"LOGNAME":user}
    gcc,real,gccproof=resolve_tool("/usr/bin/gcc",bins)
    out,rows={},[]
    roles=("--version","-dumpmachine")+tuple("-print-prog-name="+x for x in
        ("cc1","cc1plus","as","collect2","ld","ar","nm","objdump","strip","cpp","gcov","c++filt"))
    for i,role in enumerate(roles):
        v,r=run_meta_command([gcc,role],env,root,family_cpu,i)
        out[role]=v;rows.append(r)
    need(out["-dumpmachine"].strip() in ("x86_64-linux-gnu","x86_64-pc-linux-gnu") and
         out["--version"].startswith("gcc"),"metadata-native-gcc")
    tools={"gcc":{"alias":gcc,"canonical":real,**gccproof}}
    for n in ("cc1","cc1plus","as","collect2","ld","ar","nm","objdump","strip","cpp","gcov","c++filt"):
        v=out["-print-prog-name="+n];need(len(v.splitlines())==1,"metadata-tool-shape")
        alias,canonical,p=resolve_tool(v.strip(),bins);tools[n]={"alias":alias,"canonical":canonical,**p}
    # Path names used by stock ctx.which source are independently pinned.
    named={"gcc":gcc}
    for n in ("ar","ld","cpp","nm","objdump","strip","gcov","c++filt"):
        alias,canonical,p=resolve_tool(n,bins);named[n]=alias;tools["named-"+n]={"alias":alias,"canonical":canonical,**p}
    for n in ("ld.gold","ld.lld","ld.bfd"):
        if any(os.access(p/n,os.X_OK) for p in bins):
            alias,canonical,p=resolve_tool(n,bins);tools[n]={"alias":alias,"canonical":canonical,**p}
    return {"actualHostGccMetadataVerified":True,"actualHostCpuOS":["x86_64","linux"],
            "actualNativeGccTarget":out["-dumpmachine"].strip(),"actualNativeGccVersionPin":pin_bytes(out["--version"].encode()),
            "actualNativeGccDriverAlias":gcc,"actualNativeGccCanonicalExecutable":real,
            "actualNativeGccExecutablePin":gccproof["pin"],"actualNativeArDriverAlias":named["ar"],
            "actualNativeArCanonicalExecutable":tools["named-ar"]["canonical"],
            "actualNativeArExecutablePin":tools["named-ar"]["pin"],"actualVerifiedNativeHostBinDirectories":list(map(str,bins)),
            "actualVerifiedHostToolPaths":named,"actualHostToolRows":tools,"actualDirectMetadataRequests":len(rows),
            "actualDirectMetadataReleaseReceipts":rows,**u}

def make_role_root(root,workspace=True):
    need(not os.path.lexists(root),"controller-fresh-role");root.mkdir(mode=0o700)
    for n in ("out","tmp","control"): (root/n).mkdir(mode=0o700)
    for n in ("workspace","home"):(root/"out"/n).mkdir(mode=0o700)
def guard_cb(root):return lambda show=False:guard(root,show)
def post_cb(root):return lambda:{"actualGuardGO":True,**guard(root)}
def make_marker(root,info):
    return save_json(root/"control/bootstrap-plan.pin",info,4096)
def bootstrap_stage(job,mods,material,contract,monitor_cpu,family_cpu):
    B=mods["stock_bootstrap_boundaries"];Z=mods["inspect_official_bazel_install_zip"];G0=mods["bootstrap_family_guard"]
    phase("bootstrap-root");root=job/"bootstrap";make_role_root(root)
    phase("bootstrap-binary-rejoin")
    binary=job/"material/bazel.archive"
    proof=material["actualArchiveRoles"]["bazel"]
    need(proof["pin"]==B.BAZEL and proof["stat9"]==st9(binary.lstat()),"bootstrap-material")
    phase("bootstrap-inspect-boundary")
    def inspect(path):
        phase("bootstrap-zip-stream");r=Z.inspect_official_bazel(path)
        phase("bootstrap-manifest-join");return r
    q=B.inspect_owned_bazel_and_identity(binary,inspect,time.monotonic_ns()+120*10**9)
    z=q["actualExactStreamedInstallManifest"]
    phase("bootstrap-marker");label,user=clean_user()
    marker=make_marker(root,{"role":"stock-bootstrap-version","runIdentity":contract["runIdentity"],
                           "officialBinaryPin":B.BAZEL,"streamManifestPin":q["actualExactStreamedInstallManifestPin"]})
    p={**q,"actualFiniteWholeJobProfileAndNetworkClosedQualified":True,"actualOwnedFreshBootstrapRoot":True,
       "actualNoPrivateData":True,"actualOwnedBootstrapRootPath":str(root),"actualPublicMaterialRoot":str(job/"material"),
       "actualBazelExecutable":str(binary),"actualBootstrapPlanControlPin":marker,
       # Legacy formatter field is only a clean Bazel environment label;
       # actual pwd-name versus numeric uid-label distinction is preserved.
       "actualObservedHostUserName":label,"actualVerifiedNativeHostBinDirectories":list(map(str,host_bins()))}
    phase("bootstrap-plan");plan=B.prepare_bootstrap(p,z,time.monotonic_ns()+30*10**9)
    planpin=save_json(job/"control/bootstrap-plan.json",plan,M)
    phase("bootstrap-family-preflight");resource.setrlimit(resource.RLIMIT_AS,(128*M,4*G));guard(job)
    policy0={"actualExactSelectedStockBazelInventoryQualified":True,"actualExactSelectedStockBazelBootstrapOnly":True,
             "actualExactBootstrapPlan":plan,"actualExactStreamedInstallManifest":z}
    phase("bootstrap-family-actor");term=G0.run_bootstrap(plan["argv"],plan["cwd"],plan["exactCleanEnvironment"],root,B.BootstrapInventory,
         guard_cb(job),monitor_cpu,family_cpu,{str(binary):q["actualOfficialBinaryStat9"]},"0::/\n",
         plan["actualBootstrapInitialOwnedBytes"],policy0)
    phase("bootstrap-family-terminal");emit("stock-bootstrap-actor",status=term["status"],code=term["code"],rootStarts=term["rootStarts"],
         rootRC=term["rootRC"],validSamples=term["validSamples"],actualKnownRelease=not term["unknownRelease"] and term["rootDirectOwnedWait"],
         actualCreditedEmbeddedJavaValidSamples=term["actualCreditedEmbeddedJavaValidSamples"])
    save_json(job/"control/bootstrap-terminal.json",term,M)
    need(term["status"]=="GO","bootstrap-actor-H")
    phase("bootstrap-install-final");result=B.finalize_bootstrap(root,z,plan,term,post_cb(job),time.monotonic_ns()+120*10**9)
    raw=encoded(result);need(0<len(raw)<=16*M and term["maxAccountedGeneratedBytes"]+len(raw)+65536<=G,
                             "bootstrap-final-proof-precharge")
    rp=save_json(root/"control/actual-installed-tree.json",result,16*M)
    emit("stock-bootstrap-final",status="GO",actualInstallFiles=len(result["actualInstallMemberRows"]),
         actualLogicalBytes=result["actualLogicalFileBytes"],actualKnownOwnedRelease=True,
         publicManifestDigest=result["actualExactStreamedInstallManifestPin"][1])
    return {"status":"GO","role":"bootstrap","actualExactStockBootstrapPlanPin":planpin,
            "actualExactStockBootstrapInstallReceiptPin":rp,"actualKnownOwnedRelease":True,"actualUserLabelProof":user}
def host_stage(job,mods,material,contract,monitor_cpu,family_cpu,stagepins):
    F=mods["prepare_stock_host_configure_preowned"];I=mods["stock_host_inventory"];G0=mods["host_family_preowned_guard"]
    root=job/"host";make_role_root(root)
    meta,_=read_json(job/"control/metadata-result.json",M,stagepins["metadata"])
    prev,_=read_json(job/"control/bootstrap-result.json",M,stagepins["bootstrap"])
    need(meta["status"]==prev["status"]=="GO" and prev["actualKnownOwnedRelease"] is True,"host-dependency")
    bp,_=read_json(job/"control/bootstrap-plan.json",M,prev["actualExactStockBootstrapPlanPin"])
    receipt,_=read_json(job/"bootstrap/control/actual-installed-tree.json",16*M,prev["actualExactStockBootstrapInstallReceiptPin"])
    rows={}
    for name in ("rules_cc","platforms","bazel_skylib"):
        q=job/"material"/name
        r,_=mods["same_run_material_acquisition"].exact_material_tree(q,time.monotonic_ns()+30*10**9)
        need(r==material["actualArchiveRoles"][name]["actualSealedAcquiredHostMaterialTree"],"host-acquired-source-rejoin")
        rows[name]={**r,"actualOfficialAuthorityPin":material["actualArchiveRoles"][name]["pin"],
                    "actualRoot":str(q)}
    binary=job/"material/bazel.archive"
    actual_profile={"actualResource":guard(job),"actualNonrootUidGid":[os.getuid(),os.getgid()],"actualPrivilegeProfileVerified":True,
                    "actualProfileSourcePin":contract["actualProfileSourcePin"]}
    profile_pin=save_json(job/"control/host-finite-profile.json",actual_profile,M)
    process_plan={"role":"stock-host-configure-only","actualRootStat9":st9(root.lstat()),
                  "actualMetadataReceiptPin":stagepins["metadata"],"actualBootstrapPlanPin":prev["actualExactStockBootstrapPlanPin"],
                  "actualBootstrapReceiptPin":prev["actualExactStockBootstrapInstallReceiptPin"],
                  "actualHostMaterialTreePins":{k:v["actualMaterializedTreePin"] for k,v in rows.items()}}
    process_pin=save_json(job/"control/host-owned-process-material-plan.json",process_plan,M)
    p={**meta["actualMetadata"],"actualObservedHostUserName":meta["actualMetadata"]["actualBazelUserLabel"],
       "actualHostGccMetadataVerified":True,"actualSameRunnerFiniteHostProfileQualified":True,
       "actualFamilyNetworkDenialQualified":True,"actualNoPrivateData":True,
       "actualNativeHostToolMetadataReceiptPin":stagepins["metadata"],
       "actualPublicMaterialReceiptPin":contract["actualMaterialReceiptPin"],
       "actualFiniteHostProfileReceiptPin":profile_pin,
       "actualFamilyNetworkDenialReceiptPin":contract["actualNetworkClosedReceiptPin"],
       "actualExactOwnedOutputAndProcessPlanPin":process_pin,
       "actualPublicMaterialRoot":str(job/"material"),"actualPublicMaterialRootStat9":st9((job/"material").lstat()),
       "actualOwnedHostConfigureRoot":str(root),"actualOwnedHostConfigureRootStat9":st9(root.lstat()),
       "actualBazelExecutable":str(binary),"actualPreownedRepositories":rows,"actualSameRunnerStockBootstrapReceiptQualified":True,
       "actualPreownedStockBootstrapInstallPath":str(job/"bootstrap/out/install"),"actualOwnedStockBootstrapRoot":str(job/"bootstrap"),
       "actualExactStockBootstrapPlan":bp,"actualExactStockBootstrapInstallReceipt":receipt,
       "actualExactStockBootstrapInstallReceiptPin":prev["actualExactStockBootstrapInstallReceiptPin"],
       "actualPreownedStockBootstrapInstallStat9":receipt["actualInstallRootStat9"],
       "actualOwnedHostSubdirStat9":{n:st9((root/n).lstat()) for n in ("out","tmp","control","out/workspace","out/home")}}
    plan=F.format_plan(p,time.monotonic_ns()+60*10**9)
    w=root/"out/workspace/WORKSPACE";raw=plan["workspaceUTF8"].encode("utf-8")
    with w.open("xb") as f:need(f.write(raw)==len(raw),"host-workspace-write")
    planpin=save_json(job/"control/host-plan.json",plan,M)
    stock_tools={"actualNativeGccDriverAlias":p["actualNativeGccDriverAlias"],
                 "actualVerifiedHostToolPaths":p["actualVerifiedHostToolPaths"]}
    lp={"actualPinnedNativeGccDriverAlias":p["actualNativeGccDriverAlias"],
        "actualPinnedNativeGccDriverPin":p["actualNativeGccExecutablePin"],"actualPinnedNativeGccFamily":"gcc-linux-x86_64",
        "actualOwnedLocalConfigCcRoot":str(root/"out/base/external/local_config_cc"),
        "actualVerifiedHostBinDirectories":p["actualVerifiedNativeHostBinDirectories"],
        "actualCleanActorEnvironment":plan["exactCleanEnvironment"],
        "actualSourceAuthorityPin":contract["actualHostLogSourcePin"]}
    allowed={str(binary):st9(binary.lstat())}
    install=job/"bootstrap/out/install"
    for n in ("process-wrapper","embedded_tools/jdk/bin/java"):
        rr=[x for x in receipt["actualInstallMemberRows"] if x["path"]==n]
        need(len(rr)==1 and len(rr[0]["pin"])==2 and re.fullmatch(r"[0-9a-f]{64}",rr[0]["pin"][1]) and
             rr[0]["pin"][0]==rr[0]["stat9"][6] and rr[0]["pin"][0]>0 and st9((install/n).lstat())==rr[0]["stat9"],"host-installed-executable")
        allowed[str(install/n)]=rr[0]["stat9"]
    for n,v in p["actualHostToolRows"].items():
        q=Path(v["canonical"]);require_stock_host_tool(Path(v["alias"]),q)
        need(q.resolve(strict=True)==q and st9(q.lstat())==v["stat9"],"host-tool-rejoin")
        old=allowed.get(str(q),v["stat9"]);need(old==v["stat9"],"host-tool-alias")
        allowed[str(q)]=v["stat9"]
    policy0={"actualExactSelectedStockBazelInventoryQualified":True,"actualSelectedStockHostConfigureOnly":True,
             "actualExactSelectedHostPlan":plan,"actualExactStockBootstrapInstallReceipt":receipt}
    resource.setrlimit(resource.RLIMIT_AS,(128*M,4*G));guard(job)
    term=G0.run_family(plan["argv"],plan["cwd"],plan["exactCleanEnvironment"],root,I.StockHostInventory,guard_cb(job),
                        monitor_cpu,family_cpu,allowed,"0::/\n",len(raw),policy0)
    save_json(job/"control/host-terminal.json",term,M)
    emit("stock-host-actor",status=term["status"],code=term["code"],rootStarts=term["rootStarts"],rootRC=term["rootRC"],
         validSamples=term["validSamples"],actualKnownRelease=not term["unknownRelease"] and term["rootDirectOwnedWait"])
    need(term["status"]=="GO","host-actor-H")
    result=I.finalize_stock_host(root,plan,receipt,term,lp,stock_tools,post_cb(job),time.monotonic_ns()+120*10**9)
    # Public source roots remained exact during host query. No body reuse
    # from another run; compare same generated material identity before/after.
    for name,old in rows.items():
        current,_=mods["same_run_material_acquisition"].exact_material_tree(job/"material"/name,time.monotonic_ns()+30*10**9)
        need(current==material["actualArchiveRoles"][name]["actualSealedAcquiredHostMaterialTree"],"host-acquired-source-rejoin")
        need(current["actualMaterializedTreePin"]==old["actualMaterializedTreePin"] and
             current["actualRootStat9"]==old["actualRootStat9"],"host-source-input-rejoin")
    raw=encoded(result);need(0<len(raw)<=16*M and term["maxAccountedGeneratedBytes"]+len(raw)+65536<=G,"host-final-proof-precharge")
    rp=save_json(root/"control/actual-generated-host-tree.json",result,16*M)
    emit("stock-host-final",status="GO",actualCompleteGeneratedRepoCount=len(result["actualStockHostGeneratedRows"]),
         actualGeneratedLogicalBytes=result["actualGeneratedLogicalBytes"],actualKnownOwnedRelease=True,
         actualLoggedCompileRequests=result["actualStockHostLoggedDriverRequests"]["actualLoggedHostCompileRequests"],
         actualLoggedLinkRequests=result["actualStockHostLoggedDriverRequests"]["actualLoggedHostLinkRequests"],
         actualNoIndividualCompilerOSStartRCClaim=True)
    return {"status":"GO","role":"host","actualExactStockHostPlanPin":planpin,
            "actualExactStockHostGeneratedReceiptPin":rp,"actualKnownOwnedRelease":True}

STAGES=("bootstrap","metadata","host")
def selected_contract(x):
    need(type(x) is dict and set(x)=={"schema","runIdentity","route","actualControllerSourcePin",
         "actualProfileSourcePin","actualHostLogSourcePin","actualRootSelectedScope"} and
         x["schema"]=="lx-stock-same-run-source-v1" and
         type(x["runIdentity"]) is str and re.fullmatch(r"[0-9]{1,20}",x["runIdentity"]) and
         x["actualRootSelectedScope"] is True and x["route"] in ("stock-host-only","stock-bootstrap-only-diagnostic","selected-native-wire-analysis"),
         "controller-contract")
    # The current source implements the executable stock-host prefix. The
    # selected genuine target-config/overlay/action adapter is NOT yet bound;
    # never acquire large target material or falsely run an empty graph.
    # Root can independently select this measurable prefix only; full route
    # must use a later exact reviewed extension in the same run.
    need(x["route"] in ("stock-host-only","stock-bootstrap-only-diagnostic"),"controller-target-material-closure-H")
    for k in ("actualControllerSourcePin","actualProfileSourcePin","actualHostLogSourcePin"):
        p=x[k];need(type(p) is list and len(p)==2 and type(p[0]) is int and p[0]>0 and
                     type(p[1]) is str and re.fullmatch(r"[0-9a-f]{64}",p[1]),"controller-contract")
    return x
def stage_paths(job,role):
    need(role in STAGES,"controller-stage-role")
    return job/"control"/(role+"-result.json")
def exact_stage_contract(contract,job,role,script):
    base={"schema","runIdentity","route","actualControllerSourcePin","actualProfileSourcePin","actualHostLogSourcePin","actualRootSelectedScope"}
    extra={"actualMaterialReceiptPin","actualNetworkClosedReceiptPin","actualStagePins"}
    need(type(contract) is dict and set(contract)==base|extra and role in STAGES,"controller-stage-contract")
    selected_contract({k:contract[k] for k in base})
    need(job.name=="lx-bazel741-host-"+contract["runIdentity"] and script.parent.resolve(strict=True)==script.parent and
         read_pin(script,256*1024,contract["actualControllerSourcePin"])[1]==contract["actualControllerSourcePin"],"controller-stage-contract")
    if contract["route"]=="stock-bootstrap-only-diagnostic":need(role=="bootstrap","controller-stage-role")
    expected=set(STAGES[:STAGES.index(role)])
    need(type(contract["actualStagePins"]) is dict and set(contract["actualStagePins"])==expected,"controller-stage-prior-roster")
    def ispin(p):return type(p) is list and len(p)==2 and type(p[0]) is int and p[0]>0 and type(p[1]) is str and re.fullmatch(r"[0-9a-f]{64}",p[1])
    for p in [contract["actualMaterialReceiptPin"],contract["actualNetworkClosedReceiptPin"],*contract["actualStagePins"].values()]:
        need(ispin(p),"controller-stage-contract")
    for prior in expected:
        q,_=read_json(stage_paths(job,prior),M,contract["actualStagePins"][prior])
        need(q["status"]=="GO" and q["role"]==prior and q["actualKnownOwnedRelease"] is True,"controller-stage-dependency")
def exact_host_material(material,mod,job):
    roles=material.get("actualArchiveRoles")
    need(material.get("actualOneAcquisitionPerRole") is True and material.get("actualFullTargetOverlayAndGeneratedConfigSeparateH") is False and
         type(roles) is dict and set(roles)==set(mod.HOST_ROLES),"controller-material-roster")
    for role,v in roles.items():
        lock=next(x for x in mod.LOCKS if x["role"]==role)
        p=v["pin"];a=(job/"material"/(role+".archive")).lstat()
        need(v["role"]==role and p[1]==lock["sha"] and 0<p[0]<=lock["cap"] and (lock["exact"] is None or p[0]==lock["exact"]) and
             stat.S_ISREG(a.st_mode) and st9(a)==v["stat9"] and a.st_size==p[0],"controller-material-roster")
        if role!="bazel":need(v["actualSealedAcquiredHostMaterialTree"]["actualMaterializedPublicSourceVerified"] is True,"controller-material-roster")
def exact_bootstrap_material(material,mod,job):
    roles=material.get("actualArchiveRoles")
    need(material.get("actualOneAcquisitionPerRole") is True and material.get("actualBootstrapOnlyDiagnostic") is True and
         type(roles) is dict and set(roles)=={"bazel"} and material.get("actualExpandedFileBytes")==0 and
         material.get("actualFullTargetOverlayAndGeneratedConfigSeparateH") is False,"controller-material-roster")
    r=roles["bazel"];lock=next(x for x in mod.LOCKS if x["role"]=="bazel");p=job/"material/bazel.archive";a=p.lstat()
    need(r["role"]=="bazel" and r["pin"]==[lock["exact"],lock["sha"]] and material["actualWireBytes"]==lock["exact"] and
         p.resolve(strict=True)==p and stat.S_ISREG(a.st_mode) and st9(a)==r["stat9"] and a.st_size==lock["exact"],
         "controller-material-roster")
def acquire_bootstrap_material(mod,job,d):
    root=job/"material";need(not os.path.lexists(root),"controller-material-roster");root.mkdir(mode=0o700)
    row=next(x for x in mod.LOCKS if x["role"]=="bazel")
    usage={"wire":0,"expanded":0,"entries":0,"implicitDirs":0,"stream":0}
    p=mod.download_one(row,root/"bazel.archive",usage,guard_cb(job),d)
    mat={"actualOneAcquisitionPerRole":True,"actualBootstrapOnlyDiagnostic":True,"actualArchiveRoles":{"bazel":p},
         "actualWireBytes":usage["wire"],"actualExpandedFileBytes":0,"actualFullTargetOverlayAndGeneratedConfigSeparateH":False}
    exact_bootstrap_material(mat,mod,job);guard_cb(job)();tick(d);return mat
def stage_main(job,source_root,role,run_pin,monitor_cpu,family_cpu):
    phase("stage-profile");privileges();resource.setrlimit(resource.RLIMIT_AS,(128*M,4*G));guard(job)
    need(source_root/"same-run-controller.py"==Path(__file__),"controller-stage-source-root")
    phase("stage-affinity");os.sched_setaffinity(0,{monitor_cpu});need(os.sched_getaffinity(0)=={monitor_cpu} and family_cpu!=monitor_cpu,"controller-affinity")
    phase("stage-module-load");no_socket_fds();mods=source_modules(source_root)
    phase("stage-contract")
    need(role in STAGES,"controller-stage-role")
    contract,_=read_json(job/"control"/("run-contract-before-"+role+".json"),M,run_pin)
    exact_stage_contract(contract,job,role,source_root/"same-run-controller.py")
    phase("stage-network-rejoin");net,_=read_json(job/"control/network-closed.json",4096,contract["actualNetworkClosedReceiptPin"])
    sf=uint(next(x.split(":",1)[1].strip() for x in small("/proc/self/status").splitlines() if x.startswith("Seccomp_filters:")))
    need(net["actualParentNetworkClosed"] is True and net["actualRetainedSocketFds"]==0 and
         net["seccompAfter"]==sf and net["seccompAfter"]==net["seccompBefore"]+1,"controller-stage-network-closed")
    phase("stage-material-rejoin");material,mp=read_json(job/"control/material.json",M,contract["actualMaterialReceiptPin"])
    need(mp==contract["actualMaterialReceiptPin"],"controller-material")
    if contract["route"]=="stock-bootstrap-only-diagnostic":
        need(role=="bootstrap","controller-stage-role");exact_bootstrap_material(material,mods["same_run_material_acquisition"],job)
    else:exact_host_material(material,mods["same_run_material_acquisition"],job)
    path=stage_paths(job,role);need(not os.path.lexists(path),"controller-stage-repeat")
    if role=="bootstrap":
        result=bootstrap_stage(job,mods,material,contract,monitor_cpu,family_cpu)
    elif role=="metadata":
        phase("metadata-stage");previous,_=read_json(stage_paths(job,"bootstrap"),M,contract["actualStagePins"]["bootstrap"])
        need(previous["status"]=="GO" and previous["actualKnownOwnedRelease"] is True,"controller-stage-dependency")
        meta=metadata_stage(job/"metadata",family_cpu)
        result={"status":"GO","role":"metadata","actualMetadata":meta,"actualKnownOwnedRelease":True}
    elif role=="host":
        phase("host-stage");result=host_stage(job,mods,material,contract,monitor_cpu,family_cpu,contract["actualStagePins"])
    else:raise Hold("controller-stage-role")
    need(result["status"]=="GO" and result["actualKnownOwnedRelease"] is True,"controller-stage-H")
    phase("stage-receipt");save_json(path,result,M);return 0
CHILD_FIXED_H_CODES=frozenset(["bootstrap-actor-H","bootstrap-final-proof-precharge","bootstrap-material","controller-affinity","controller-architecture","controller-argv","controller-bounded-unexpected","controller-cgroup-control","controller-cgroup-root","controller-cgroup-roster","controller-contract","controller-cpu-profile","controller-deadline","controller-direct-owner","controller-docker-socket","controller-fd","controller-file-cap","controller-file-pin","controller-file-rejoin","controller-fresh-job","controller-fresh-role","controller-host-memory","controller-json-canonical","controller-json-duplicate","controller-material","controller-material-roster","controller-network-policy","controller-nonroot","controller-numeric","controller-output","controller-output-cap","controller-output-root","controller-owned-z","controller-path","controller-pidfd","controller-pidfd-event","controller-preexec-source-pin","controller-privilege","controller-proc","controller-python","controller-read-cap","controller-resource-hold","controller-resource-shape","controller-seccomp","controller-self-pin","controller-socket-fd","controller-source-path","controller-source-roster","controller-stage-H","controller-stage-baseline","controller-stage-contract","controller-stage-dependency","controller-stage-log-cap","controller-stage-network-closed","controller-stage-prior-roster","controller-stage-receipt","controller-stage-release","controller-stage-repeat","controller-stage-role","controller-stage-source-root","controller-target-material-closure-H","controller-unclassified","controller-user-label","host-acquired-source-rejoin","host-actor-H","host-dependency","host-final-proof-precharge","host-installed-executable","host-source-input-rejoin","host-tool-alias","host-tool-rejoin","host-workspace-write","metadata-affinity","metadata-argv","metadata-baseline","metadata-direct-owner","metadata-native-gcc","metadata-path","metadata-policy-ack","metadata-release","metadata-stderr","metadata-tool-shape","tool-canonical","tool-file","tool-name","tool-rejoin","tool-stock-root"])
PHASE_CODES=frozenset(["controller-entry","supervisor-profile","supervisor-acquisition","supervisor-network-close","supervisor-stage-launch","stage-profile","stage-affinity","stage-module-load","stage-contract","stage-network-rejoin","stage-material-rejoin","stage-receipt","bootstrap-root","bootstrap-binary-rejoin","bootstrap-inspect-boundary","bootstrap-zip-stream","bootstrap-manifest-join","bootstrap-marker","bootstrap-plan","bootstrap-family-preflight","bootstrap-family-actor","bootstrap-family-terminal","bootstrap-install-final","metadata-stage","host-stage"])
INNER_DETAIL_CODES=frozenset(["archive-actual-member-cap","archive-actual-size-crc","archive-central-header","archive-central-name","archive-central-offset","archive-central-trailing","archive-compression-flags","archive-data-descriptor","archive-deflate-boundary","archive-deflate-incomplete","archive-deflate-trailing","archive-directory-attribute","archive-directory-data","archive-duplicate-path","archive-eocd","archive-extra-cap","archive-extra-framing","archive-file-dir-conflict","archive-install-actual-cap","archive-install-declared-cap","archive-install-key","archive-install-prefix","archive-local-header","archive-local-name","archive-local-offset","archive-local-sizes","archive-local-span","archive-member-declared-cap","archive-member-type","archive-multidisk-or-zip64","archive-name-ascii","archive-name-path","archive-offset","archive-overlap","archive-special-or-symlink","archive-truncated","family-affinity","family-baseline-change","family-cap","family-cleanup-unknown","family-cpu-stat","family-deadline","family-gap","family-inventory-cap","family-inventory-close","family-inventory-deadline","family-inventory-directory","family-inventory-entry","family-inventory-fixed-change","family-inventory-name","family-inventory-root","family-inventory-type","family-inventory-unknown-disappearance","family-inventory-unstable","family-launch","family-live-identity","family-no-valid-sample","family-output","family-parent-limit","family-peak","family-pidfd-event","family-pidfd-identity","family-preflight","family-proc-shape","family-release","family-resource","family-root-identity","family-root-initial-z","family-root-policy","family-root-rc","family-roster-shape","family-unknown","forest-adopted-identity","forest-adopted-pidfd","forest-adopted-reap","forest-adopted-reap-cap","forest-adopted-z-ready","forest-affinity","forest-baseline","forest-baseline-monitor-children","forest-cgroup-membership","forest-child-list","forest-cleanup-cap","forest-close-repeated","forest-deadline","forest-descendant-pidfd","forest-descendant-z-pidfd","forest-exe-identity","forest-exe-preflight","forest-exe-rejoin","forest-exe-stat","forest-exe-unapproved","forest-fd-close","forest-identity-cap","forest-incomplete-cgroup","forest-lineage-cycle-or-gap","forest-monitor-identity","forest-owned-task-outside-cgroup","forest-owner-preflight","forest-parent-start","forest-pidfd-api","forest-pidfd-cap","forest-pidfd-info","forest-policy-status","forest-premise","forest-release-not-empty","forest-root-identity","forest-root-pidfd","forest-root-pidfd-event","forest-root-reaped","forest-root-wait-required","forest-root-z","forest-root-z-anchor","forest-root-z-pidfd","forest-signal-identity","forest-signal-pidfd","forest-start-or-session","forest-subreaper-read","forest-subreaper-set","forest-subreaper-value","forest-thread-baseline","forest-unknown","forest-unknown-release","forest-unrelated-parent","material-archive-pin","material-content","material-deadline","material-encoding","material-entry","material-expanded","material-expanded-or-entry-cap","material-fresh","material-length","material-link","material-member","material-member-kind","material-member-short","material-member-size","material-path","material-prefix","material-roster","material-stream","material-stream-trailing","material-tree-archive-roster","material-tree-cap","material-tree-dir","material-tree-file","material-tree-hardlink-rejoin","material-tree-link","material-tree-path","material-tree-rejoin","material-tree-root","material-tree-type","material-tree-unsealed","material-url","material-wire","material-write","material-zip","official-binary-hash","official-binary-rejoin","official-binary-size","thread-baseline-cgroup-domain","thread-baseline-cleanup-H","thread-baseline-deadline","thread-baseline-final-mismatch","thread-baseline-group","thread-baseline-identity","thread-baseline-leader","thread-baseline-list","thread-baseline-monitor","thread-baseline-observation-H","thread-baseline-pair","thread-baseline-process","thread-baseline-read-cap","thread-baseline-shape","thread-baseline-tgid","thread-baseline-unknown","thread-baseline-unstable"])
CLASS_CODES=frozenset(("outer-controller-hold","official-zip-hold","bootstrap-boundary-hold","bootstrap-family-hold",
    "bootstrap-forest-hold","thread-baseline-hold","material-acquisition-hold","memory-error","file-not-found",
    "permission-error","file-exists","is-directory","not-directory","interrupted","process-lookup","timeout",
    "os-error","type-error","key-error","value-error","unicode-error","attribute-error","overflow-error",
    "assertion-error","import-error","runtime-error","json-decode-error","struct-error","zlib-error",
    "subprocess-timeout","unclassified"))
CURRENT_PHASE="controller-entry"
def phase(code):
    global CURRENT_PHASE
    need(code in PHASE_CODES,"controller-unclassified");CURRENT_PHASE=code
def fixed_exception(e):
    exact={Hold:"outer-controller-hold",MemoryError:"memory-error",FileNotFoundError:"file-not-found",
        PermissionError:"permission-error",FileExistsError:"file-exists",IsADirectoryError:"is-directory",
        NotADirectoryError:"not-directory",InterruptedError:"interrupted",ProcessLookupError:"process-lookup",
        TimeoutError:"timeout",OSError:"os-error",TypeError:"type-error",KeyError:"key-error",ValueError:"value-error",
        UnicodeError:"unicode-error",UnicodeDecodeError:"unicode-error",UnicodeEncodeError:"unicode-error",
        AttributeError:"attribute-error",OverflowError:"overflow-error",AssertionError:"assertion-error",
        ImportError:"import-error",ModuleNotFoundError:"import-error",RuntimeError:"runtime-error",
        json.JSONDecodeError:"json-decode-error",subprocess.TimeoutExpired:"subprocess-timeout"}
    for mod,attr,label in (("inspect_official_bazel_install_zip","Hold","official-zip-hold"),
                           ("stock_bootstrap_boundaries","Hold","bootstrap-boundary-hold"),
                           ("bootstrap_family_guard","FamilyHold","bootstrap-family-hold"),
                           ("bootstrap_forest","ForestHold","bootstrap-forest-hold"),
                           ("host_thread_baseline","ThreadHold","thread-baseline-hold"),
                           ("same_run_material_acquisition","Hold","material-acquisition-hold"),
                           ("struct","error","struct-error"),("zlib","error","zlib-error")):
        c=getattr(sys.modules.get(mod),attr,None)
        if isinstance(c,type):exact[c]=label
    label=exact.get(type(e),"unclassified")
    codes=set(INNER_DETAIL_CODES)|set(CHILD_FIXED_H_CODES)
    code=e.args[0] if len(e.args)==1 and type(e.args[0]) is str and e.args[0] in codes and label.endswith("-hold") else None
    if label=="outer-controller-hold" and code not in CHILD_FIXED_H_CODES:code=None
    outer=code if label=="outer-controller-hold" and code is not None else ("controller-unclassified" if label=="outer-controller-hold" else "controller-bounded-unexpected")
    return {"stage":"same-run-terminal","status":"H","code":outer,"noRetry":True,
            "phaseCode":CURRENT_PHASE,"classCode":label,"detailCode":code}
def fixed_child_terminal(path,writefd,d,role):
    # Read only the final complete, bounded ASCII control row after direct
    # wait and current held log identity rejoin. Never publish raw output,
    # arbitrary stderr, path, argv or a child-supplied unrecognized code.
    tick(d);check_stage_log(path,writefd)
    a=os.fstat(writefd);n=min(a.st_size,4096)
    if not n:return None
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        need(st9(a)==st9(os.fstat(fd))==st9(path.lstat()),"controller-stage-log-cap")
        tail=os.pread(fd,n,a.st_size-n)
        need(len(tail)==n and st9(a)==st9(os.fstat(fd))==st9(os.fstat(writefd))==st9(path.lstat()),"controller-stage-log-cap")
    finally:os.close(fd)
    tick(d);check_stage_log(path,writefd)
    if not tail.endswith(b"\n"):return None
    before,sep,row=tail[:-1].rpartition(b"\n")
    if a.st_size>n and not sep:return None
    if not 0<len(row)<=512:return None
    try:
        exact_loader=b'{"stage":"same-run-terminal","status":"H","code":"controller-preexec-source-pin","noRetry":true}'
        obj=json.loads(row.decode("ascii"))
        if (encoded(obj)!=row and row!=exact_loader) or type(obj) is not dict:return None
        legacy={"stage","status","code","noRetry"};full=legacy|{"phaseCode","classCode","detailCode"}
        if set(obj) not in (legacy,full) or obj["stage"]!="same-run-terminal" or obj["status"]!="H" or obj["noRetry"] is not True:return None
        if type(obj["code"]) is not str or obj["code"] not in CHILD_FIXED_H_CODES:return None
        if set(obj)==legacy:
            if row!=exact_loader:return None
            return {"code":obj["code"],"phaseCode":None,"classCode":None,"detailCode":None}
        pc=obj["phaseCode"];cl=obj["classCode"];detail=obj["detailCode"]
        if role not in STAGES or pc not in PHASE_CODES or cl not in CLASS_CODES:return None
        phase_ok=(pc=="controller-entry" or pc.startswith("stage-") or
                  (role=="bootstrap" and pc.startswith("bootstrap-")) or pc==role+"-stage")
        if not phase_ok:return None
        if detail is not None and (type(detail) is not str or detail not in INNER_DETAIL_CODES|CHILD_FIXED_H_CODES):return None
        if cl=="outer-controller-hold":
            if detail is not None and detail not in CHILD_FIXED_H_CODES:return None
            if obj["code"]!=(detail if detail is not None else "controller-unclassified"):return None
        else:
            if obj["code"]!="controller-bounded-unexpected" or (not cl.endswith("-hold") and detail is not None):return None
        return {k:obj[k] for k in ("code","phaseCode","classCode","detailCode")}
    except (ValueError,UnicodeError,TypeError):return None

BOOTSTRAP_FAMILY_FIXED_CODES=frozenset(["family-preflight","family-parent-limit","family-affinity","family-root-policy","family-proc-shape","family-roster-shape","family-baseline-change","family-live-identity","family-root-identity","family-root-initial-z","family-pidfd-identity","family-pidfd-event","family-resource","family-peak","family-cpu-stat","family-deadline","family-gap","family-output","family-cap","family-no-valid-sample","family-root-rc","family-release","family-launch","family-cleanup-unknown","family-inventory-root","family-inventory-directory","family-inventory-name","family-inventory-entry","family-inventory-unknown-disappearance","family-inventory-fixed-change","family-inventory-unstable","family-inventory-cap","family-inventory-deadline","family-inventory-type","family-inventory-close","family-unknown"])
MAX_PROJECTED_FAMILY_SAMPLES=1000000
def decode_fixed_bootstrap_actor(row):
    # Only the exact already-emitted schema/status/code. No arbitrary
    # child detail strings, paths, raw stdout or synthetic actor inference.
    if not 0<len(row)<=512:return None
    try:
        o=json.loads(row.decode("ascii"))
        if type(o) is not dict or encoded(o)!=row or set(o)!={"stage","status","code","rootStarts","rootRC","validSamples",
                "actualKnownRelease","actualCreditedEmbeddedJavaValidSamples"}:return None
        if o["stage"]!="stock-bootstrap-actor" or o["status"]!="H" or type(o["code"]) is not str or o["code"] not in BOOTSTRAP_FAMILY_FIXED_CODES:return None
        starts=o["rootStarts"];rc=o["rootRC"];n=o["validSamples"];j=o["actualCreditedEmbeddedJavaValidSamples"];released=o["actualKnownRelease"]
        if type(starts) is not int or starts not in (0,1) or (rc is not None and (type(rc) is not int or not -128<=rc<=255)) or            type(n) is not int or not 0<=n<=MAX_PROJECTED_FAMILY_SAMPLES or type(j) is not int or not 0<=j<=n or type(released) is not bool:return None
        if starts==0 and (rc is not None or n!=0 or j!=0 or released):return None
        if released and (starts!=1 or rc is None):return None
        return {k:o[k] for k in ("status","code","rootStarts","rootRC","validSamples","actualKnownRelease","actualCreditedEmbeddedJavaValidSamples")}
    except (ValueError,UnicodeError,TypeError):return None
def fixed_bootstrap_family_actor(path,writefd,d,role,child):
    # This projection cannot change the old stage acceptance or release.
    # Read only the current already held bounded stdout after direct wait.
    # Require one unique matching actor row immediately before the exact
    # fixed terminal H; invalid/duplicate/partial/unknown is null.
    if role!="bootstrap" or child!={"code":"bootstrap-actor-H","phaseCode":"bootstrap-family-terminal",
                                  "classCode":"outer-controller-hold","detailCode":"bootstrap-actor-H"}:return None
    tick(d);check_stage_log(path,writefd);a=os.fstat(writefd)
    if not 0<a.st_size<=16*M:return None
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    hcount=0;rows=0;prev=None;last=None;actor=None;n=0
    try:
        with os.fdopen(fd,"rb") as f:
            fd=None
            need(st9(a)==st9(os.fstat(f.fileno()))==st9(path.lstat()),"controller-stage-log-cap")
            while True:
                tick(d);b=f.readline(4097)
                if not b:break
                n+=len(b);rows+=1
                if n>a.st_size or rows>65536 or len(b)>4096 or not b.endswith(b"\n"):return None
                raw=b[:-1]
                try:
                    obj=json.loads(raw.decode("ascii"))
                    if type(obj) is not dict or encoded(obj)!=raw or type(obj.get("stage")) is not str:return None
                except (ValueError,UnicodeError,TypeError):return None
                prev,last=last,raw
                if obj["stage"]=="stock-bootstrap-actor":
                    hcount+=1
                    if hcount!=1:return None
                    actor=decode_fixed_bootstrap_actor(raw)
                    if actor is None:return None
            need(n==a.st_size and st9(a)==st9(os.fstat(f.fileno()))==st9(os.fstat(writefd))==st9(path.lstat()),"controller-stage-log-cap")
    finally:
        if fd is not None:os.close(fd)
    tick(d);check_stage_log(path,writefd)
    term=encoded({"stage":"same-run-terminal","status":"H","noRetry":True,**child})
    if last!=term or hcount!=1 or prev is None or decode_fixed_bootstrap_actor(prev)!=actor:return None
    return actor

def stage_release_projection(rc,base,role,out,err,ofd,efd,d):
    # A direct stage-controller wait is not proof that its inner stock actor
    # or descendants were released. On H keep inner release unknown.
    tick(d);need(type(rc) is int and -128<=rc<=255,"controller-stage-release");known_base=None;none_child=None
    try:known_base=baseline()==base
    except Exception:pass
    try:none_child=only_no_children()
    except Exception:pass
    tick(d)
    admitted=rc==0 and known_base is True and none_child is True
    if admitted:
        check_stage_log(out,ofd);check_stage_log(err,efd);tick(d)
        return True
    held_logs=False;child_code=None;bootstrap_actor=None
    try:
        check_stage_log(out,ofd);check_stage_log(err,efd);tick(d);held_logs=True
        child_code=fixed_child_terminal(out,ofd,d,role)
        try:bootstrap_actor=fixed_bootstrap_family_actor(out,ofd,d,role,child_code)
        except Exception:bootstrap_actor=None
        check_stage_log(out,ofd);check_stage_log(err,efd);tick(d)
    except Exception:
        held_logs=False;child_code=None;bootstrap_actor=None
    emit("same-run-stage-controller-release-H",role=role,actualDirectStageControllerWait=True,
         actualDirectStageControllerRC=rc,actualObservedBaselineRestored=known_base,
         actualObservedNoDirectChildren=none_child,actualHeldFinalLogRejoin=held_logs,
         actualChildFixedTerminalHCode=None if child_code is None else child_code["code"],
         actualChildFixedPhaseCode=None if child_code is None else child_code["phaseCode"],
         actualChildFixedExceptionClass=None if child_code is None else child_code["classCode"],
         actualChildFixedDetailCode=None if child_code is None else child_code["detailCode"],
         actualChildFixedBootstrapFamilyActor=bootstrap_actor,
         actualUnknownInnerStageRelease=True,noRetry=True)
    return False
def launch_stage(job,source_root,script,source_pin,role,run_pin,monitor_cpu,family_cpu,d):
    need(only_no_children(),"controller-stage-baseline");b=baseline();guard(job)
    # Explicit new controller process, not a duplicate Bazel/host actor.
    env={"PATH":"/usr/local/bin:/usr/bin","LANG":"C","LC_ALL":"C","TZ":"UTC","HOME":str(job/"empty-home")}
    argv=[sys.executable,"-I","-B","-c",PREEXEC_LOADER,str(script),str(source_pin[0]),source_pin[1],"stage",str(job),str(source_root),role,
          str(run_pin[0]),run_pin[1],str(monitor_cpu),str(family_cpu)]
    out=job/"control"/(role+"-controller.stdout");err=job/"control"/(role+"-controller.stderr")
    child=None;fd=None;waited=False
    def limits():
        resource.setrlimit(resource.RLIMIT_CORE,(0,0));resource.setrlimit(resource.RLIMIT_CPU,(300,300))
        resource.setrlimit(resource.RLIMIT_FSIZE,(256*M,256*M))
    try:
        with out.open("xb") as o,err.open("xb") as e:
            child=subprocess.Popen(argv,cwd=job,env=env,stdin=subprocess.DEVNULL,stdout=o,stderr=e,
                                  close_fds=True,start_new_session=True,preexec_fn=limits)
            fd=os.pidfd_open(child.pid,0);pidfd_id(fd,child.pid)
            a=start_tick(child.pid);need(a[1]==os.getpid(),"controller-direct-owner")
            rc=wait_direct(child,fd,a[:2],d,job,((out,o.fileno()),(err,e.fileno())));waited=True
            need(stage_release_projection(rc,b,role,out,err,o.fileno(),e.fileno(),d),"controller-stage-release")
        result,p=read_json(stage_paths(job,role),M)
        need(result["status"]=="GO" and result["role"]==role and result["actualKnownOwnedRelease"] is True,
             "controller-stage-receipt")
        return result,p
    finally:
        if child is not None and not waited and fd is not None:
            # Controller release unknown. Direct PIDFD only; do not infer
            # descendant release or continue. Platform container stop is
            # separate from a known owner cleanup receipt.
            try:pidfd_id(fd,child.pid);signal.pidfd_send_signal(fd,signal.SIGKILL);child.wait(timeout=3)
            except BaseException:pass
        if fd is not None:os.close(fd)
def supervisor(job,source_root,script,contract_path,expected):
    phase("supervisor-profile");privileges();contract,cp=read_json(contract_path,M,expected);selected_contract(contract)
    need(read_pin(script,256*1024,contract["actualControllerSourcePin"])[1]==contract["actualControllerSourcePin"],
         "controller-self-pin")
    need(not os.path.lexists(job) and job.parent.resolve(strict=True)==job.parent and job.name=="lx-bazel741-host-"+contract["runIdentity"],"controller-fresh-job")
    job.mkdir(mode=0o700);(job/"control").mkdir(mode=0o700);(job/"empty-home").mkdir(mode=0o700)
    cpus=sorted(os.sched_getaffinity(0));need(len(cpus)>=4 and os.uname().machine=="x86_64","controller-cpu-profile")
    resource.setrlimit(resource.RLIMIT_AS,(128*M,4*G));guard(job,True);mods=source_modules(source_root)
    # Exact host-only material roster, no premature large target acquisition.
    # Later full-route controller must bind actual target preparation source
    # before one same-job acquisition of its larger exact selected roster.
    phase("supervisor-acquisition")
    if contract["route"]=="stock-bootstrap-only-diagnostic":
        mat=acquire_bootstrap_material(mods["same_run_material_acquisition"],job,time.monotonic_ns()+180*10**9)
    else:
        mat=mods["same_run_material_acquisition"].acquire_once(job/"material",False,(),guard_cb(job),time.monotonic_ns()+180*10**9)
        exact_host_material(mat,mods["same_run_material_acquisition"],job)
    mp=save_json(job/"control/material.json",mat,M)
    phase("supervisor-network-close");no_socket_fds()
    before=uint(next(x.split(":",1)[1].strip() for x in small("/proc/self/status").splitlines() if x.startswith("Seccomp_filters:")))
    policy(False);after=uint(next(x.split(":",1)[1].strip() for x in small("/proc/self/status").splitlines() if x.startswith("Seccomp_filters:")))
    need(after==before+1,"controller-network-policy")
    no_socket_fds()
    np=save_json(job/"control/network-closed.json",{"actualParentNetworkClosed":True,"seccompBefore":before,
                 "seccompAfter":after,"actualRetainedSocketFds":0},4096)
    contract={**contract,"actualMaterialReceiptPin":mp,"actualNetworkClosedReceiptPin":np,"actualStagePins":{}}
    # Every stage receives a new immutable fixed contract generation, no
    # overwriting earlier evidence or sharing material across runs.
    roles=(("bootstrap",420),) if contract["route"]=="stock-bootstrap-only-diagnostic" else (("bootstrap",420),("metadata",180),("host",540))
    phase("supervisor-stage-launch")
    for role,seconds in roles:
        rp=save_json(job/"control"/("run-contract-before-"+role+".json"),contract,M)
        result,p=launch_stage(job,source_root,script,contract["actualControllerSourcePin"],role,rp,cpus[0],cpus[1],time.monotonic_ns()+seconds*10**9)
        contract={**contract,"actualStagePins":{**contract["actualStagePins"],role:p}}
        emit("same-run-stage",role=role,status="GO",actualKnownOwnedRelease=True)
    if contract["route"]=="stock-bootstrap-only-diagnostic":
        emit("same-run-stock-bootstrap-only",status="GO",actualSourceAcquisitions=1,actualStockBootstrap=True,actualLaterMetadataOrHostOrTargetStarts=0,noCrossRunArtifactReuse=True);return
    emit("same-run-stock-host-prefix",status="GO",actualSourceAcquisitions=len(mat["actualArchiveRoles"]),
         actualStockBootstrap=True,actualGenuineHostQuery=True,actualTargetAnalysisStarts=0,
         actualFullSelectedTargetMaterialClosureStillH=True,noCrossRunArtifactReuse=True)
def main():
    need(sys.platform=="linux" and sys.version_info[:3]==(3,12,16),"controller-python")
    script=Path(__file__).resolve(strict=True)
    if len(sys.argv)==9 and sys.argv[1]=="stage":
        job=root_path(sys.argv[2]);src=root_path(sys.argv[3]);role=sys.argv[4]
        return stage_main(job,src,role,[uint(sys.argv[5]),sys.argv[6]],uint(sys.argv[7]),uint(sys.argv[8]))
    need(len(sys.argv)==7 and sys.argv[1]=="supervisor","controller-argv")
    job=Path(sys.argv[2]);need(job.is_absolute() and not os.path.lexists(job),"controller-fresh-job")
    src=root_path(sys.argv[3]);p=root_path(sys.argv[4]);expected=[uint(sys.argv[5]),sys.argv[6]]
    supervisor(job,src,script,p,expected);return 0
if __name__=="__main__":
    try:raise SystemExit(main())
    except Exception as e:
        r=fixed_exception(e);emit(r.pop("stage"),**r);raise SystemExit(2)
