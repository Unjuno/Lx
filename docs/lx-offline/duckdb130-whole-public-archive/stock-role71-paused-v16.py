#!/usr/bin/env python3
"""One unmeasured exact public stock role under the proven V15 pause method."""
import contextlib,hashlib,json,os,re,resource,signal,stat,sys,time,types
from pathlib import Path
G=1024**3
M=1024**2
CGMEM=10*G
CGPIDS=16
CGCPU=(400000,100000)
PROTECTED=5*G
CHILDHARD=2*G
ENVELOPE=3*G
FRESH=PROTECTED+ENVELOPE+16*M
INTERNAL=PROTECTED+ENVELOPE
CG=Path("/sys/fs/cgroup")
OBS={"hardChecks":0,"memoryReads":0,"maxObservedCgroupCurrent":0,
     "maxObservedCgroupPids":0,"minObservedHostAvailable":None,
     "minObservedCgroupAvailable":None,"firstGateFailureCode":None,"firstEventFailure":None}
class GateHold(Exception):pass
def need(ok,code):
    if not ok:
        if OBS["firstGateFailureCode"] is None:
            OBS["firstGateFailureCode"]=code
        raise GateHold(code)
def uint_text(s,code):
    need(type(s) is str and 0<len(s)<=32 and s.isascii() and s.isdecimal(),code)
    return int(s)
def control(name):
    need(name in ("memory.max","memory.swap.max","pids.max","cpu.max","memory.current",
                  "pids.current","memory.events","pids.events"),"cgroup-control")
    return (CG/name).read_text().strip()
EVENT_KEYS={"memory.events":("low","high","max","oom","oom_kill","oom_group_kill","sock_throttled"),
            "pids.events":("max",)}
EVENT_REQUIRED={"memory.events":frozenset(("max","oom","oom_kill")),"pids.events":frozenset(("max",))}
EVENT_REASONS=frozenset(("read-failure","invalid-file","size-or-type","row-shape","unknown-key",
                         "duplicate-key","numeric-shape","nonzero-known","missing-required"))
def event_hold(file,reason,ordinal,parsed_count,known_mask):
    if OBS["firstEventFailure"] is None:
        OBS["firstEventFailure"]={"file":file if file in EVENT_KEYS else "unknown",
             "reason":reason if reason in EVENT_REASONS else "unknown",
             "ordinal":ordinal if type(ordinal) is int and 1<=ordinal<=1024 else None,
             "parsedKnownCount":parsed_count if type(parsed_count) is int and 0<=parsed_count<=7 else None,
             "knownMask":known_mask if type(known_mask) is int and 0<=known_mask<128 else None}
    need(False,"cgroup-events")
def event_rows(s,file):
    if file not in EVENT_KEYS:event_hold(file,"invalid-file",None,0,0)
    allowed=EVENT_KEYS[file];required=EVENT_REQUIRED[file]
    if type(s) is not str or len(s)>1024:event_hold(file,"size-or-type",None,0,0)
    rows={};mask=0
    for ordinal,line in enumerate(s.splitlines(),1):
        x=line.split()
        if len(x)!=2:event_hold(file,"row-shape",ordinal,len(rows),mask)
        key,value=x
        if key not in allowed:event_hold(file,"unknown-key",ordinal,len(rows),mask)
        if key in rows:event_hold(file,"duplicate-key",ordinal,len(rows),mask)
        if not (type(value) is str and 0<len(value)<=32 and value.isascii() and value.isdecimal()):
            event_hold(file,"numeric-shape",ordinal,len(rows),mask)
        rows[key]=int(value);mask|=1<<allowed.index(key)
        if rows[key]!=0:event_hold(file,"nonzero-known",ordinal,len(rows),mask)
    if not required<=rows.keys():event_hold(file,"missing-required",None,len(rows),mask)
    return rows,mask
def observe_events(file):
    try:s=control(file)
    except Exception:event_hold(file,"read-failure",None,0,0)
    return event_rows(s,file)
def hard_controls():
    # Nonprivileged immutable cgroup namespace and exact job hard controls.
    need(CG.resolve(strict=True)==CG and (Path("/proc/self/cgroup").read_text().strip()=="0::/") and
         bool(os.statvfs(CG).f_flag&os.ST_RDONLY),"cgroup-identity")
    status=dict(line.split(":",1) for line in Path("/proc/self/status").read_text().splitlines() if ":" in line)
    need(os.getuid()==os.getgid()==1001 and os.getgroups()==[1001] and
         int(status.get("CapEff","1").strip(),16)==int(status.get("CapPrm","1").strip(),16)==0 and
         status.get("NoNewPrivs","").strip()=="1" and status.get("Seccomp","").strip()=="2" and
         not os.access("/var/run/docker.sock",os.W_OK),"container-privilege")
    memmax=uint_text(control("memory.max"),"cgroup-memory")
    swapmax=uint_text(control("memory.swap.max"),"cgroup-memory")
    pidsmax=uint_text(control("pids.max"),"cgroup-pids")
    cp=control("cpu.max").split()
    need(len(cp)==2 and tuple(uint_text(x,"cgroup-cpu") for x in cp)==CGCPU,"cgroup-cpu")
    need(memmax==CGMEM and swapmax==0 and pidsmax==CGPIDS,"cgroup-hard")
    current=uint_text(control("memory.current"),"cgroup-memory")
    pids=uint_text(control("pids.current"),"cgroup-pids")
    need(0<current<=CGMEM and 0<pids<=CGPIDS,"cgroup-current")
    memevents,memmask=observe_events("memory.events")
    pidsevents,pidsmask=observe_events("pids.events")
    OBS["hardChecks"]+=1
    OBS["maxObservedCgroupCurrent"]=max(OBS["maxObservedCgroupCurrent"],current)
    OBS["maxObservedCgroupPids"]=max(OBS["maxObservedCgroupPids"],pids)
    return {"memoryMax":memmax,"memorySwapMax":swapmax,"pidsMax":pidsmax,"cpuMax":list(CGCPU),
            "memoryCurrent":current,"pidsCurrent":pids,"memoryEventsZero":True,"pidsEventsZero":True,
            "memoryEventKnownMask":memmask,"pidsEventKnownMask":pidsmask,
            "documentedMemorySockThrottledPresent":"sock_throttled" in memevents}
def checked_mem(original):
    # Preserve the old monitor guard's actual host/ancestor memory readings;
    # require exact finite container controls both around each old read.
    hard_controls()
    m=original()
    hard_controls()
    need(type(m) is tuple and len(m)==4 and all(type(x) is int for x in m) and
         m[2]==CGMEM and 0<=m[3]<=CGMEM and 0<m[1]<=m[0],"cgroup-finite")
    OBS["memoryReads"]+=1
    a=OBS["minObservedHostAvailable"]
    OBS["minObservedHostAvailable"]=m[1] if a is None else min(a,m[1])
    a=OBS["minObservedCgroupAvailable"]
    OBS["minObservedCgroupAvailable"]=m[3] if a is None else min(a,m[3])
    return m
HERE=Path(__file__).resolve().parent
ROLE_INDEX=71
OLD_DONOR=HERE/"whole-archive-v13.py"
OLD_PIN=(13458,"3941c51bbbe46a0bcecd3c3f85a642c2a9fe21a267d6499176bdb29ba69df350")
NEW_MONITOR=HERE/"monitor-paused-snapshot-v15.py"
NEW_MONITOR_PIN=(96419,"ff17a24df0585bbf45e3c2720fccaf3b59d6bffd7e9e0528db3a3ee0074e70a4")
NEW_MONITOR_GIT="a23d0cc66c24aff720224dc863cd355faf28df27"
def pin(b):return (len(b),hashlib.sha256(b).hexdigest())
def ident(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def exact_source(path,expected):
    need(path.resolve(strict=True)==path,"source-pin")
    st=path.lstat();fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        a=os.fstat(fd);need(stat.S_ISREG(a.st_mode) and ident(st)==ident(a) and a.st_size==expected[0],"source-pin")
        chunks=[];remaining=expected[0]
        while remaining:
            b=os.read(fd,min(remaining,65536));need(bool(b),"source-pin")
            chunks.append(b);remaining-=len(b)
        b=b"".join(chunks)
        need(not os.read(fd,1) and ident(os.fstat(fd))==ident(a)==ident(path.lstat()) and
             path.resolve(strict=True)==path and pin(b)==expected,"source-pin")
    finally:os.close(fd)
    return b
def load_donor():
    raw=exact_source(OLD_DONOR,OLD_PIN)
    m=types.ModuleType("lx_v16_exact_v13_donor");m.__file__=str(OLD_DONOR);sys.modules[m.__name__]=m
    exec(compile(raw,str(OLD_DONOR),"exec",dont_inherit=True),m.__dict__)
    return m
def hard_summary():
    row=hard_controls()
    need(OBS["firstEventFailure"] is None and OBS["firstGateFailureCode"] is None,"cgroup-events")
    return {"hard":row,"sampled":dict(OBS)}
def finite_summary(v):
    if type(v) is not dict or set(v)!={"hard","sampled"}:return False
    h,s=v["hard"],v["sampled"]
    if type(h) is not dict or type(s) is not dict:return False
    return (h.get("memoryMax")==CGMEM and h.get("memorySwapMax")==0 and h.get("pidsMax")==CGPIDS and
            h.get("cpuMax")==list(CGCPU) and h.get("memoryEventsZero") is True and h.get("pidsEventsZero") is True and
            type(h.get("memoryEventKnownMask")) is int and 0<h["memoryEventKnownMask"]<128 and
            h["memoryEventKnownMask"]&28==28 and h.get("pidsEventKnownMask")==1 and
            type(s.get("memoryReads")) is int and 0<s["memoryReads"]<=50000 and
            type(s.get("hardChecks")) is int and 2*s["memoryReads"]<=s["hardChecks"]<=100002 and
            s.get("firstGateFailureCode") is None and s.get("firstEventFailure") is None and
            type(s.get("maxObservedCgroupCurrent")) is int and 0<s["maxObservedCgroupCurrent"]<=CGMEM and
            type(s.get("maxObservedCgroupPids")) is int and 0<s["maxObservedCgroupPids"]<=CGPIDS and
            type(s.get("minObservedHostAvailable")) is int and s["minObservedHostAvailable"]>=PROTECTED and
            type(s.get("minObservedCgroupAvailable")) is int and PROTECTED<=s["minObservedCgroupAvailable"]<=CGMEM)
def pause_summary(t):
    if type(t) is not dict or not finite_summary(t.get("finiteCgroupThroughRunOnce")):return False
    p=t.get("pauseSnapshot")
    if type(p) is not dict or set(p)!={"enabled","attempts","stopRequests","stoppedVerified","snapshotsCompleted",
          "resumeRequests","resumedVerified","completed","maxStopWaitNs","maxResumeWaitNs","maxPausedNs","maxCycleNs"}:return False
    n=t.get("samples")
    if type(n) is not int or not 0<n<=6000 or p["enabled"] is not True:return False
    counts=("attempts","stopRequests","stoppedVerified","snapshotsCompleted","resumeRequests","resumedVerified","completed")
    times=("maxStopWaitNs","maxResumeWaitNs","maxPausedNs","maxCycleNs")
    return (all(type(p[k]) is int and p[k]==n for k in counts) and
            all(type(p[k]) is int and 0<=p[k]<=100_000_000 for k in times) and
            all(p[k]<=p["maxCycleNs"] for k in times[:-1]) and
            t.get("starts")==1 and t.get("rc")==0 and t.get("directOwnedWaitKnown") is True and t.get("pidfdReadyObserved") is True and
            t.get("childHardAS")==CHILDHARD and t.get("parentHardAS")==128*M and
            type(t.get("maxGapNs")) is int and t["maxGapNs"]<=100_000_000 and
            type(t.get("maxAcquisitionNs")) is int and t["maxAcquisitionNs"]<=100_000_000)
def bind_monitor(C):
    V=C.V
    # Original base() keeps the exact V6 public donor and all old V9 generator
    # code, loading only this independently proved V15 monitor derivative.
    need(pin(exact_source(NEW_MONITOR,NEW_MONITOR_PIN))==NEW_MONITOR_PIN,"source-pin")
    original=V.base
    V.BASE=NEW_MONITOR;V.BASE_BLOB=NEW_MONITOR_GIT
    def base():
        B=original();oldmem=B.mem;oldrun=B.run_once
        B.mem=lambda:checked_mem(oldmem)
        def run_checked(root,argv,label,anchor):
            t=oldrun(root,argv,label,anchor)
            t["finiteCgroupThroughRunOnce"]=hard_summary()
            if label=="native":need(pause_summary(t),"pause-native-telemetry")
            else:need(finite_summary(t["finiteCgroupThroughRunOnce"]),"cgroup-native-telemetry")
            return t
        B.run_once=run_checked
        return B
    V.base=base
FINITE_CODES=frozenset(("cgroup-control","cgroup-events","cgroup-identity","container-privilege",
    "cgroup-memory","cgroup-pids","cgroup-cpu","cgroup-hard","cgroup-current","cgroup-finite",
    "source-pin","pause-native-telemetry","cgroup-native-telemetry","role-scope"))
def finite_h_projection(x):
    if (type(x) is not dict or x.get("stage")!="stock-role71-paused-terminal" or x.get("status")!="HOLD" or
        type(x.get("selectedIndex")) is not int or x["selectedIndex"]!=ROLE_INDEX):return None
    c=x.get("finiteGateFirstFailure");d=x.get("finiteEventFirstFailure")
    if c is not None and (type(c) is not str or c not in FINITE_CODES):return None
    if d is not None:
        if (type(d) is not dict or set(d)!={"file","reason","ordinal","parsedKnownCount","knownMask"} or
            d["file"] not in (*EVENT_KEYS,"unknown") or d["reason"] not in (*EVENT_REASONS,"unknown")):return None
        for k,lo,hi in (("ordinal",1,1024),("parsedKnownCount",0,7),("knownMask",0,127)):
            if d[k] is not None and (type(d[k]) is not int or not lo<=d[k]<=hi):return None
    return {"stage":"stock-role71-paused-terminal","status":"HOLD","selectedIndex":ROLE_INDEX,
            "finiteGateFirstFailure":c,"finiteEventFirstFailure":d,"noRetry":True}
def pause_h_projection(x):
    if type(x) is not dict or x.get("stage")!="native" or x.get("status")!="HOLD":return None
    p=x.get("pauseSnapshot")
    keys=("attempts","stopRequests","stoppedVerified","snapshotsCompleted","resumeRequests","resumedVerified","completed")
    times=("maxStopWaitNs","maxResumeWaitNs","maxPausedNs","maxCycleNs")
    if (type(p) is not dict or set(p)!={"enabled",*keys,*times} or p["enabled"] is not True or
        not all(type(p[k]) is int and 0<=p[k]<=6000 for k in keys) or
        not all(type(p[k]) is int and 0<=p[k]<=100_000_000 for k in times)):
        return None
    # Partial attempt counters are evidence only, not complete sample credit.
    return {"stage":"native-pause-H","selectedIndex":ROLE_INDEX,"partialPauseSnapshot":{k:p[k] for k in (*keys,*times)},
            "observedValidSamples":x.get("validSamples") if type(x.get("validSamples")) is int and 0<=x["validSamples"]<=6000 else None,
            "actualNativeAdmission":False}
def role_reducer(C,records,role,index):
    if type(index) is not int or index!=ROLE_INDEX:return C.reducer(records,role,index)
    terminal=[x for x in records if x.get("stage")=="stock-role71-paused-terminal"]
    safe=C.reducer([x for x in records if x.get("stage")!="stock-role71-paused-terminal"],role,index)
    if len(terminal)==1:
        q=finite_h_projection(terminal[0])
        if q is not None:safe.append(q)
    pause=[q for x in records if (q:=pause_h_projection(x)) is not None]
    if len(pause)==1:safe.append(pause[0])
    return safe

def role71(C,root):
    V=C.V;P,d=V.load_plan(root);B=V.base()
    V.native_compile_profile(B)
    B.guard(root,True);B.install_policy(False)
    resource.setrlimit(resource.RLIMIT_AS,(128*M,CHILDHARD));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    signal.signal(signal.SIGTERM,lambda sig,frame:(_ for _ in ()).throw(V.Hold("actor-time")))
    begin=V.start_clock()
    i=ROLE_INDEX;n=C.selected_role(P,i)
    role,src,rr,obj,dep=V.role_paths(root,P,i);V.need(role==n,"role")
    rr.mkdir(mode=0o700);(rr/"out").mkdir(mode=0o700);(rr/"tmp").mkdir(mode=0o700)
    command=[sys.executable,"-IB",str(Path(__file__).resolve())]
    previous=V.bounded_failure_rows;V.bounded_failure_rows=lambda records,role,index:role_reducer(C,records,role,index)
    try:
        meta=C.checked_stage(root,command+["unit",str(root),d,str(i),"probe"],f"{i:04d}-metadata",150,begin,V.UNIT_CAP,n,i)
        V.need(meta["stage"]=="metadata" and meta["index"]==i and meta["nativeStarts"]==0 and
               meta["telemetry"]["rc"]==0 and finite_summary(meta["telemetry"]["finiteCgroupThroughRunOnce"]) and
               "pauseSnapshot" not in meta["telemetry"],"metadata")
        B.guard(root,False)
        out=C.checked_stage(root,command+["unit",str(root),d,str(i),"compile"],f"{i:04d}-native",150,begin,V.UNIT_CAP,n,i)
        V.need(out["stage"]=="native" and out["index"]==i and C.A.valid_object_pin(out["object"]) and
               C.A.valid_pairs(out["dependencies"]) and pause_summary(out["telemetry"]),"role")
        B.guard(root,False);V.aggregate(root)
        final=hard_summary()
        print(json.dumps({"stage":"one-stock-role71-paused-native","selectedPublicRole":n,"selectedIndex":i,
              "metadataStarts":1,"nativeStarts":1,"object":out["object"],"dependencies":out["dependencies"],
              "nativeTelemetry":out["telemetry"],"sampledGlobalInventory":out["sampledGlobalInventory"],
              "supervisorFiniteCgroup":final,"priorPrefixRebuilt":0,"archiveStarts":0,"linkStarts":0,"guestStarts":0,
              "nativeArchiveClosure":False},sort_keys=True),flush=True)
    finally:V.bounded_failure_rows=previous
def main():
    C=load_donor();V=C.V;bind_monitor(C)
    need(len(sys.argv)>=2,"role-scope");stage=sys.argv[1]
    if stage=="source-preflight":
        need(len(sys.argv)==2,"role-scope")
        B=V.base();V.native_compile_profile(B);m=B.mem();B.memory_ok(m,True)
        disk=B.disk(Path("/tmp"));B.need(B.disk_ok(disk,disk,True),"disk-floor")
        B.fresh_cpu();V.locks()
        print(json.dumps({"stage":"stock-role71-paused-source-preflight","status":"GO",
              "hard":hard_summary(),"originalNativeHard":CHILDHARD,"originalProtected":PROTECTED,
              "originalExternalFresh":FRESH,"actualCompilerStarts":0},sort_keys=True),flush=True)
        return
    need(len(sys.argv)>=3,"role-scope");root=Path(sys.argv[2])
    if stage=="prepare":
        need(len(sys.argv)==3,"role-scope");V.prepare(root);hard_summary()
    elif stage=="selected-role71":
        need(len(sys.argv)==3,"role-scope");role71(C,root)
    elif stage=="unit":
        need(len(sys.argv)==6 and re.fullmatch("[0-9a-f]{64}",sys.argv[3]) and
             sys.argv[4]==str(ROLE_INDEX) and sys.argv[5] in ("probe","compile"),"role-scope")
        C.one_unit(root,sys.argv[3],ROLE_INDEX,sys.argv[5])
    else:raise GateHold("role-scope")
if __name__=="__main__":
    try:main()
    except Exception:
        print(json.dumps({"stage":"stock-role71-paused-terminal","status":"HOLD",
            "selectedIndex":ROLE_INDEX,"finiteGateFirstFailure":OBS["firstGateFailureCode"],"finiteEventFirstFailure":OBS["firstEventFailure"],
            "noRetry":True},sort_keys=True),flush=True)
        raise SystemExit(2)
