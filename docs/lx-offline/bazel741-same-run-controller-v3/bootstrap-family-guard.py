"""Distinct stock Bazel version install-bootstrap owned-forest guard source only.
Exact prior family resource/elapsed policy retained; new explicit prospective
host JVM/pids/install-output profile is not a measured admission. Requires
independently selected input/inventory/whole-job network+cgroup controls.
No arbitrary group/cgroup kill, source download or WASI target build.
"""
import ctypes, errno, os, re, resource, select, signal, stat, subprocess, time
from pathlib import Path
from bootstrap_forest import Owner, ForestHold, begin_monitor, end_monitor
from stock_bootstrap_boundaries import BootstrapInventory, Hold as BootstrapHold, st9, plan_pin
from host_thread_baseline import BaselineThreads, ThreadHold
M=1024*1024
G=1024*M
PARENT=128*M
CHILD=4*G
EXT_HOST=8069840896
MEMCAP=2*G
PIDCAP=64
CPU_SECONDS=120
WALL=180_000_000_000
FAST=2_000_000
FIRST=1_000_000_000
SLOW=25_000_000
GAP=100_000_000
FILECAP=256*M
LOGCAP=16*M
OUTCAP=1024*M
ENTCAP=20000
FDCAP=256
seen_max=4096
CG=Path("/sys/fs/cgroup")
CODES=frozenset(("family-preflight","family-parent-limit","family-affinity","family-root-policy","family-proc-shape",
 "family-roster-shape","family-baseline-change","family-live-identity","family-root-identity","family-root-initial-z",
 "family-pidfd-identity","family-pidfd-event","family-resource","family-peak","family-cpu-stat","family-deadline",
 "family-gap","family-output","family-cap","family-no-valid-sample","family-root-rc","family-release","family-launch",
 "family-cleanup-unknown","family-inventory-root","family-inventory-directory","family-inventory-name","family-inventory-entry",
 "family-inventory-unknown-disappearance","family-inventory-fixed-change","family-inventory-unstable","family-inventory-cap",
 "family-inventory-deadline","family-inventory-type","family-inventory-close","family-unknown"))
FOREST_CODES=frozenset(['forest-adopted-identity','forest-adopted-pidfd','forest-adopted-reap','forest-adopted-reap-cap','forest-adopted-z-ready','forest-affinity','forest-baseline','forest-baseline-monitor-children','forest-cgroup-membership','forest-child-list','forest-cleanup-cap','forest-close-repeated','forest-deadline','forest-descendant-pidfd','forest-descendant-z-pidfd','forest-exe-identity','forest-exe-preflight','forest-exe-rejoin','forest-exe-stat','forest-exe-unapproved','forest-fd-close','forest-identity-cap','forest-incomplete-cgroup','forest-lineage-cycle-or-gap','forest-monitor-identity','forest-owned-task-outside-cgroup','forest-owner-preflight','forest-parent-start','forest-pidfd-api','forest-pidfd-cap','forest-pidfd-info','forest-policy-status','forest-premise','forest-release-not-empty','forest-root-identity','forest-root-pidfd','forest-root-pidfd-event','forest-root-reaped','forest-root-wait-required','forest-root-z','forest-root-z-anchor','forest-root-z-pidfd','forest-signal-identity','forest-signal-pidfd','forest-start-or-session','forest-subreaper-read','forest-subreaper-set','forest-subreaper-value','forest-unknown-release','forest-unrelated-parent'])
FOREST_OWNERSHIP_UNKNOWN=frozenset(("forest-premise","forest-baseline","forest-root-identity","forest-root-reaped","forest-start-or-session","forest-lineage-cycle-or-gap","forest-unrelated-parent","forest-parent-start","forest-owned-task-outside-cgroup","forest-cgroup-membership","forest-incomplete-cgroup","forest-descendant-pidfd","forest-root-pidfd","forest-pidfd-info","forest-signal-pidfd","forest-signal-identity","forest-adopted-identity","forest-adopted-pidfd","forest-adopted-reap","forest-adopted-reap-cap","forest-unknown-release","forest-cleanup-cap","forest-fd-close"))
class FamilyHold(Exception): pass
def need(v,c):
    if not v: raise FamilyHold(c if c in CODES else "family-unknown")
def code(e):
    if type(e) is BootstrapHold and len(e.args)==1 and e.args[0] in CODES:return e.args[0]
    if type(e) is ForestHold: return "family-live-identity"
    if type(e) is ThreadHold: return "family-release"
    if type(e) is FamilyHold and len(e.args)==1 and e.args[0] in CODES: return e.args[0]
    if type(e).__name__=="InventoryHold" and len(e.args)==1 and ("family-"+str(e.args[0])) in CODES:
        return "family-"+str(e.args[0])
    return "family-unknown"
def uint(s):
    need(re.fullmatch(r"0|[1-9][0-9]{0,19}",s) is not None,"family-proc-shape")
    return int(s)
def small(path,cap=65536):
    with open(path,"rb") as f: b=f.read(cap+1)
    need(len(b)<=cap,"family-proc-shape")
    return b.decode("ascii","strict")
def fields(path):
    d={}
    for l in small(path).splitlines():
        a=l.split(); need(len(a)==2 and a[0] not in d,"family-cpu-stat")
        d[a[0]]=uint(a[1])
    return d
def parse_proc(raw,pid):
    k=raw.rfind(")")
    need(k>0 and raw.startswith(str(pid)+" (") and raw[k+1:k+2]==" ","family-proc-shape")
    a=raw[k+2:].split()
    need(len(a)>=22 and len(a[0])==1 and a[0] in "RSDZTtXxKWPI","family-proc-shape")
    start,ppid,grp,sid=map(uint,(a[19],a[1],a[2],a[3]))
    need(start>0 and grp>0 and sid>0,"family-proc-shape")
    return (start,ppid,grp,sid,a[0])
def proc(pid):
    return parse_proc(small("/proc/%d/stat"%pid,4096),pid)
def ids():
    x=[uint(z) for z in small(CG/"cgroup.procs",4096).splitlines()]
    need(1<=len(x)<=PIDCAP and len(x)==len(set(x)) and os.getpid() in x and all(z>0 for z in x),"family-roster-shape")
    return set(x)
def baseline():
    a=ids(); rows={p:proc(p)[0] for p in a}; need(ids()==a,"family-baseline-change")
    return rows
def check_pidfd(fd,pid):
    row=[x for x in small("/proc/self/fdinfo/%d"%fd,4096).splitlines() if x.startswith("Pid:")]
    need(len(row)==1 and row[0].split()==["Pid:",str(pid)],"family-pidfd-identity")
def ready_exact(poll,fd,ms=0):
    q=poll.poll(ms)
    if not q: return False
    need(q==[(fd,select.POLLIN)],"family-pidfd-event")
    return True
def check_root(p,anchor,fd):
    check_pidfd(fd,p)
    row=proc(p)
    need(row[:4]==anchor,"family-root-identity")
    return row[4]
def baseline_match(b,rs,final):
    need(set(b)<=final and all(p in rs and rs[p][0]==start for p,start in b.items()),"family-baseline-change")
def snapshot_model(b,root,anchor,first,rows,last,aff,cpu,allow_root_absence=False):
    """Pure ownership logic. Missing transient rows receive no credit, live unknown H."""
    need(set(rows)<=first and len(last)<=PIDCAP,"family-roster-shape")
    baseline_match(b,rows,last)
    need(last<=set(rows),"family-live-identity")
    if not allow_root_absence:
        need(root in last and root in rows and rows[root][:4]==anchor,"family-root-identity")
        need(rows[root][4]!="Z","family-root-initial-z")
    elif root in rows:
        need(rows[root][:4]==anchor and rows[root][4]=="Z","family-root-identity")
    selected=set(rows)-set(b)
    for p in selected:
        need(rows[p][2:4]==(root,root),"family-live-identity")
        if rows[p][4]!="Z": need(aff.get(p)=={cpu},"family-affinity")
    if allow_root_absence:
        need(last-set(b)<={root},"family-release")
    complete=first==last==set(rows)
    return complete,{(p,rows[p][0]) for p in selected if p!=root}
def sample_roster(b,root,anchor,cpu,allow_root_absence=False):
    # One bounded re-enumeration only. No success for a still-live unknown PID.
    for at in range(2):
        a=ids(); row={}; aff={}
        for p in a:
            try:
                r=proc(p)
                if p not in b and r[4]!="Z":
                    aff[p]=os.sched_getaffinity(p)
                row[p]=r
            except (FileNotFoundError,ProcessLookupError):
                pass
        c=ids()
        if a==c==set(row) or at==1:
            return snapshot_model(b,root,anchor,a,row,c,aff,cpu,allow_root_absence)
    raise FamilyHold("family-live-identity")
def status(pid):
    d={}
    for l in small("/proc/%d/status"%pid).splitlines():
        if l.startswith(("CapEff:","CapPrm:","NoNewPrivs:","Seccomp:","Seccomp_filters:")):
            k,v=l.split(":",1); need(k not in d,"family-root-policy"); d[k]=v.strip()
    return d
def check_root_policy(pid,parent_filters,cpu):
    d=status(pid)
    need(d.get("CapEff")==d.get("CapPrm")=="0000000000000000" and d.get("NoNewPrivs")=="1"
         and d.get("Seccomp")=="2" and uint(d.get("Seccomp_filters",""))==parent_filters+1
         and os.sched_getaffinity(pid)=={cpu},"family-root-policy")
    limits=small("/proc/%d/limits"%pid)
    wanted={"Max cpu time":(CPU_SECONDS,CPU_SECONDS,"seconds"),"Max file size":(FILECAP,FILECAP,"bytes"),
            "Max core file size":(0,0,"bytes"),"Max address space":(CHILD,CHILD,"bytes")}
    found={}
    for l in limits.splitlines():
        for k,v in wanted.items():
            if l.startswith(k+" "):
                a=l[len(k):].split(); need(len(a)==3 and k not in found,"family-root-policy")
                found[k]=(uint(a[0]),uint(a[1]),a[2])
    need(found==wanted,"family-root-policy")
# Exact additional child-ownership policy. Existing V5 parent no-network seccomp
# remains inherited. x86_64 legacy clone flags are args[0] at offset 16.
# clone3 returns ENOSYS, preserving normal libc legacy fallback; no new namespaces.
def policy_rows():
    KILL=0x80000000; ALLOW=0x7fff0000; EPERM=0x00050001; ENOSYS=0x00050026
    r=[(0x20,0,0,4),(0x15,1,0,0xc000003e),(0x06,0,0,KILL),
       (0x20,0,0,0),(0x35,0,1,0x40000000),(0x06,0,0,KILL),
       (0x15,0,1,435),(0x06,0,0,ENOSYS),
       (0x15,0,4,56),(0x20,0,0,16),(0x45,0,1,0x7e020080),(0x06,0,0,EPERM),(0x06,0,0,ALLOW)]
    for n in (109,203,272,308):
        # setsid(112) allowed only in this distinct owned-forest profile; stock
        # process-wrapper forks then setsid before the genuine GCC command.
        r.extend([(0x15,0,1,n),(0x06,0,0,EPERM)])
    return r+[(0x06,0,0,ALLOW)]
def install_family_policy():
    need(os.uname().machine=="x86_64","family-root-policy")
    class Filter(ctypes.Structure):
        _fields_=[("code",ctypes.c_ushort),("jt",ctypes.c_ubyte),("jf",ctypes.c_ubyte),("k",ctypes.c_uint32)]
    class Program(ctypes.Structure):
        _fields_=[("len",ctypes.c_ushort),("filter",ctypes.POINTER(Filter))]
    rows=policy_rows(); a=(Filter*len(rows))(*(Filter(*x) for x in rows)); p=Program(len(rows),a)
    libc=ctypes.CDLL(None,use_errno=True)
    need(libc.prctl(38,1,0,0,0)==0 and libc.prctl(22,2,ctypes.byref(p),0,0)==0,"family-root-policy")
def child_limits(cpu):
    need(os.getpid()==os.getpgrp()==os.getsid(0),"family-root-policy")
    resource.setrlimit(resource.RLIMIT_AS,(CHILD,CHILD))
    resource.setrlimit(resource.RLIMIT_CPU,(CPU_SECONDS,CPU_SECONDS))
    resource.setrlimit(resource.RLIMIT_FSIZE,(FILECAP,FILECAP))
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    os.sched_setaffinity(0,{cpu}); need(os.sched_getaffinity(0)=={cpu},"family-affinity")
    install_family_policy()
def resource_model(row,peak,cpu,prior):
    need(type(peak) is int and 0<row["memoryCurrent"]<=peak<=MEMCAP,"family-peak")
    need(row["memoryMax"]==MEMCAP and row["memorySwapMax"]==0 and row["pidsMax"]==PIDCAP
         and row["cpuQuota"]==row["cpuPeriod"]==100000 and 1<=row["pidsCurrent"]<=PIDCAP
         and row["hostMemAvailable"]>=EXT_HOST
         and all(row["memoryEvents"].get(k)==0 for k in ("max","oom","oom_kill")) and row["pidsEventsMax"]==0,"family-resource")
    keys=("usage_usec","user_usec","system_usec","nr_periods","nr_throttled","throttled_usec")
    need(all(k in cpu and type(cpu[k]) is int and cpu[k]>=0 and (prior is None or cpu[k]>=prior[k]) for k in keys),"family-cpu-stat")
    return {k:cpu[k] for k in keys}
def resource_row(guard,prior):
    # Exact V5 fresh guard is kept throughout (stricter than active 5 GiB reserve).
    row=guard(False); peak=uint(small(CG/"memory.peak",64).strip())
    cpu=resource_model(row,peak,fields(CG/"cpu.stat"),prior)
    return row,peak,cpu
def next_due(begin,completed,deadline):
    return min(completed+(FAST if completed-begin<FIRST else SLOW),deadline)
def wait_due(poller,fd,due):
    while True:
        now=time.monotonic_ns()
        if now>=due: return False
        if ready_exact(poller,fd,(due-now+999999)//1000000): return True
def group_empty(pid):
    try: os.killpg(pid,0)
    except ProcessLookupError: return True
    return False
def terminal_model(rc,valid,root_ready,waited,empty,restored,guarded,within,cap,unknown):
    return (rc==0 and valid>=1 and root_ready and waited and empty and restored and guarded and within and cap and not unknown)
def run_bootstrap(argv,cwd,env,generated_root,inventory_class,guard,monitor_cpu,family_cpu,
               allowed_exes,cgroup_path,initial_owned_bytes,inventory_policy):
    """Exactly one pinned stock Bazel version root and inherited family.
    Caller applies same independently selected finite cgroup/network/guard.
    Local receipt contains only bounded counters and installation identities.
    Public log projection must not print path-bearing plan/tree proofs.
    """
    # Output root and directories are exclusively created by caller, no nested input.
    p=None; fd=None; anchor=None; inv=None; b=None; out=None; err=None
    owner=None; monitor=None; previous_subreaper=None; forest_failure_code=None
    thread_baseline=None; thread_failure_code=None
    begin=None; root_ready=False; waited=False; empty=False; restored=False
    guarded=False; hard_observed=False; root_policy_verified=False; parent_after_verified=False; unknown=False; captured=False; started=0; phase="family-preflight"; h=None
    valid=attempts=incomplete=exit_transition=java_credited=0; bootstrap_plan_pin=bootstrap_manifest_pin=None; maxgap=max_observed_gap=max_output=0;max_current=max_peak=max_pids=min_host=None
    seen=set();valid_seen=set(); cpu0=cpu_last=None; completed=None; actor_stop=None; rb=None
    measures={"completeSnapshots":0,"boundedReenumerations":0,"maxRetainedRegularFDs":0,"maxAccountedBytes":0,
              "retainedFDLimit":FDCAP,"snapshotPassLimit":2,"observedCapBreachSticky":False,"continuousKernelQuotaClaim":False}
    def record(row,peak):
        nonlocal max_current,max_peak,max_pids,min_host
        max_current=row["memoryCurrent"] if max_current is None else max(max_current,row["memoryCurrent"])
        max_peak=peak if max_peak is None else max(max_peak,peak)
        max_pids=row["pidsCurrent"] if max_pids is None else max(max_pids,row["pidsCurrent"])
        min_host=row["hostMemAvailable"] if min_host is None else min(min_host,row["hostMemAvailable"])
    try:
        need(type(argv) is list and 2<=len(argv)<=96 and all(type(x) is str and 0<len(x)<=16384 and "\0" not in x for x in argv)
             and Path(argv[0]).is_absolute() and Path(argv[0]).is_file() and os.access(argv[0],os.X_OK),"family-preflight")
        need(isinstance(generated_root,Path) and generated_root.is_absolute() and generated_root.resolve(strict=True)==generated_root
             and Path(cwd).resolve(strict=True)==generated_root/"out"/"workspace" and type(env) is dict and len(env)<=32
             and all(type(k) is str and type(v) is str and "\0" not in v for k,v in env.items()),"family-preflight")
        for d in ("out","tmp","control"):
            q=generated_root/d
            need(q.is_dir() and not q.is_symlink() and q.resolve(strict=True)==q,"family-preflight")
        need(os.sched_getaffinity(0)=={monitor_cpu} and monitor_cpu!=family_cpu
             and len(os.listdir("/proc/self/task"))==1,"family-affinity")
        need(resource.getrlimit(resource.RLIMIT_AS)==(PARENT,CHILD),"family-parent-limit")
        parent_filters=uint(status(os.getpid()).get("Seccomp_filters",""))
        phase="family-resource"; rr,pk,cpu0=resource_row(guard,None);cpu_last=cpu0;hard_observed=True;record(rr,pk)
        monitor,previous_subreaper=begin_monitor()
        b=baseline()
        thread_baseline=BaselineThreads(b,ids,proc,monitor,time.monotonic_ns()+GAP)
        phase="family-output"
        # Exact independently reviewed stock-Bazel inventory adapter required.
        # The older CMake scratch inventory is not asserted applicable.
        plan=inventory_policy["actualExactBootstrapPlan"]
        reserve=plan["actualBootstrapReservedLogicalAndBlockAdmissionBytes"]
        need(inventory_class is BootstrapInventory and type(initial_owned_bytes) is int and
             0<initial_owned_bytes<=M and initial_owned_bytes==plan["actualBootstrapInitialOwnedBytes"] and
             type(reserve) is int and 0<reserve<=OUTCAP-initial_owned_bytes and
             inventory_policy.get("actualExactSelectedStockBazelInventoryQualified") is True and
             inventory_policy.get("actualExactSelectedStockBazelBootstrapOnly") is True and
             argv==plan["argv"] and str(cwd)==plan["cwd"] and env==plan["exactCleanEnvironment"] and
             set(allowed_exes)=={argv[0]} and allowed_exes[argv[0]]==plan["actualExactBootstrapBinaryStat9"],
             "family-inventory-root")
        inv=inventory_class(generated_root,inventory_policy,OUTCAP,ENTCAP,FILECAP,LOGCAP)
        bootstrap_plan_pin=inv.plan_pin;bootstrap_manifest_pin=inv.manifest_pin
        for name in ("bootstrap.stdout","bootstrap.stderr"):
            q=generated_root/"control"/name
            f=os.fdopen(os.open(q,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600),"wb",buffering=0)
            if name.endswith("stdout"): out=f
            else: err=f
        need(inv.snapshot(time.monotonic_ns()+GAP)==initial_owned_bytes+reserve,"family-output")
        phase="family-resource"; rr,pk,cpu_last=resource_row(guard,cpu_last);record(rr,pk)
        need(baseline()==b,"family-baseline-change")
        need(Path(argv[0]).resolve(strict=True)==Path(argv[0]) and
             list(st9(Path(argv[0]).lstat()))==plan["actualExactBootstrapBinaryStat9"],"family-preflight")
        begin=time.monotonic_ns(); deadline=begin+WALL
        phase="family-launch"; unknown=True
        try:
            p=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=out,stderr=err,cwd=cwd,env=env,
                               close_fds=True,start_new_session=True,preexec_fn=lambda:child_limits(family_cpu))
            started=1
        finally:
            resource.setrlimit(resource.RLIMIT_AS,(PARENT,PARENT))
            parent_after_verified=resource.getrlimit(resource.RLIMIT_AS)==(PARENT,PARENT)
            need(parent_after_verified,"family-parent-limit")
        phase="family-root-identity"
        fd=os.pidfd_open(p.pid,0); check_pidfd(fd,p.pid)
        r=proc(p.pid); anchor=r[:4]
        need(anchor[1:]==(os.getpid(),p.pid,p.pid) and r[4]!="Z","family-root-initial-z")
        captured=True; unknown=False
        poll=select.poll();poll.register(fd,select.POLLIN)
        check_root_policy(p.pid,parent_filters,family_cpu);root_policy_verified=True
        owner=Owner(monitor,p.pid,anchor,fd,b,ids,proc,family_cpu,allowed_exes,cgroup_path,thread_baseline,inv)
        completed=begin; last_valid=begin
        while True:
            phase="family-deadline"; now=time.monotonic_ns()
            max_observed_gap=max(max_observed_gap,now-last_valid)
            need(now<=deadline,"family-deadline");need(now-last_valid<=GAP,"family-gap")
            if ready_exact(poll,fd): root_ready=True;break
            attempts+=1
            phase="family-root-identity"; state=check_root(p.pid,anchor,fd)
            if state=="Z":
                # Only exact already-anchored Z and direct PIDFD event; no new valid credit.
                need(valid>=1 and ready_exact(poll,fd),"family-root-initial-z")
                root_ready=True;exit_transition=1;break
            phase="family-resource"; rr,pk,cpu_last=resource_row(guard,cpu_last)
            record(rr,pk)
            phase="family-live-identity"
            try:
                complete,children,forest_rows=owner.snapshot(min(deadline,last_valid+GAP))
                children={key for key in children if key[0]!=p.pid}
            except ForestHold as e:
                # Preserve exact old root pre-reap transition, not a general
                # waiver for a descendant/ownership/unknown-exe failure.
                if e.args[0] not in ("forest-root-identity","forest-root-z"):raise
                need(valid>=1 and check_root(p.pid,anchor,fd)=="Z" and ready_exact(poll,fd)
                     and time.monotonic_ns()<=min(deadline,last_valid+GAP),"family-root-initial-z")
                root_ready=True;exit_transition=1;break
            seen.update(children); need(len(seen)<=seen_max,"family-cap")
            phase="family-output"; amount=inv.snapshot(min(deadline,last_valid+GAP))
            max_output=max(max_output,amount)
            phase="family-live-identity"
            java_candidate=complete and owner.rejoin_complete_java(forest_rows,min(deadline,last_valid+GAP))
            phase="family-root-identity"; state=check_root(p.pid,anchor,fd);completed=time.monotonic_ns()
            max_observed_gap=max(max_observed_gap,completed-last_valid)
            need(completed<=deadline,"family-deadline");need(completed-last_valid<=GAP,"family-gap")
            if state=="Z":
                need(valid>=1 and ready_exact(poll,fd),"family-root-initial-z");root_ready=True;exit_transition=1;break
            if complete:
                maxgap=max(maxgap,completed-last_valid);last_valid=completed;valid+=1;valid_seen.update(children)
                if java_candidate:java_credited+=1
            else: incomplete+=1
            due=next_due(begin,completed,deadline)
            if wait_due(poll,fd,due): root_ready=True;break
        phase="family-release"; actor_stop=time.monotonic_ns()
        max_observed_gap=max(max_observed_gap,actor_stop-last_valid)
        need(root_ready and valid>=1,"family-no-valid-sample")
        need(actor_stop<=deadline,"family-deadline");need(actor_stop-last_valid<=GAP,"family-gap")
        need(check_root(p.pid,anchor,fd)=="Z","family-root-identity")
        complete,remaining,_=owner.snapshot(min(deadline,last_valid+GAP),allow_root_z=True)
        need(complete and all(key[0]==p.pid for key in remaining),"family-release")
        rc=p.wait(timeout=max(0,(deadline-time.monotonic_ns())/1e9));waited=True;owner.waited=True
        need(time.monotonic_ns()<=deadline,"family-deadline")
        phase="family-release"
        try:
            empty=owner.finish(deadline);restored=baseline()==b
            need(empty and restored,"family-release")
        except BaseException:
            unknown=True
            raise
        phase="family-output";amount=inv.snapshot(deadline);max_output=max(max_output,amount);measures=inv.metrics()
        need(measures["actualObservedFinalInstallLink"] is True and measures["actualEmbeddedJavaProvisionalBound"] is True and
             1<=java_credited<=valid and measures["actualBootstrapPlanPin"]==bootstrap_plan_pin and
             measures["actualExactStreamedInstallManifestPin"]==bootstrap_manifest_pin and
             plan_pin(plan)==bootstrap_plan_pin,
             "family-output")
        phase="family-resource"; rr,pk,cpu_last=resource_row(guard,cpu_last)
        record(rr,pk);guarded=True
        need(terminal_model(rc,valid,root_ready,waited,empty,restored,guarded,time.monotonic_ns()<=deadline,
             max_output<=OUTCAP and not measures["observedCapBreachSticky"],unknown),"family-root-rc")
    except BaseException as e:
        h=code(e)
        if h=="family-unknown" and phase in CODES: h=phase
        if owner is not None and owner.unknown:unknown=True
        if type(e) is ThreadHold:
            allowed_thread_codes=frozenset(("thread-baseline-deadline","thread-baseline-read-cap","thread-baseline-list","thread-baseline-tgid","thread-baseline-cgroup-domain","thread-baseline-identity","thread-baseline-shape","thread-baseline-group","thread-baseline-leader","thread-baseline-monitor","thread-baseline-process","thread-baseline-unstable","thread-baseline-pair","thread-baseline-final-mismatch","thread-baseline-observation-H"))
            thread_failure_code=e.args[0] if len(e.args)==1 and e.args[0] in allowed_thread_codes else "thread-baseline-unknown"
            if p is not None:unknown=True
        if type(e) is ForestHold:
            # Fixed code from exact component; no exception text/path.
            forest_failure_code=e.args[0] if len(e.args)==1 and e.args[0] in FOREST_CODES else "forest-unknown"
            if forest_failure_code in FOREST_OWNERSHIP_UNKNOWN or forest_failure_code=="forest-unknown":unknown=True
        if p is not None and owner is None:
            # Root may have started before forest initialization failed. Only
            # the exact known direct root PIDFD may be signalled; descendants
            # are unknown and no group/cgroup-wide fallback is authorized.
            unknown=True
            if captured and fd is not None and anchor is not None and not waited:
                try:
                    check_root(p.pid,anchor,fd)
                    try:signal.pidfd_send_signal(fd,signal.SIGKILL)
                    except ProcessLookupError:pass
                    cd=time.monotonic_ns()+3_000_000_000
                    po=select.poll();po.register(fd,select.POLLIN)
                    need(ready_exact(po,fd,max(0,(cd-time.monotonic_ns())//1000000)),
                         "family-cleanup-unknown")
                    root_ready=True;p.wait(timeout=max(0,(cd-time.monotonic_ns())/1e9));waited=True
                except BaseException:pass
        elif p is not None:
            try:
                need(captured and owner is not None and fd is not None,
                     "family-cleanup-unknown")
                cleanup_deadline=time.monotonic_ns()+3_000_000_000
                owner.waited=waited
                empty=owner.cleanup(p,cleanup_deadline)
                waited=owner.waited;root_ready=root_ready or waited
                restored=baseline()==b
                need(empty and restored and waited and not owner.unknown,
                     "family-cleanup-unknown")
                # A classified operation failure remains H. A prior unknown
                # ownership/release flag is sticky even if cleanup later
                # restores the observable baseline. Never reset it here.
            except BaseException as cleanup_error:
                if owner is not None:waited=owner.waited
                if type(cleanup_error) is ThreadHold and thread_failure_code is None:
                    thread_failure_code="thread-baseline-cleanup-H"
                if type(cleanup_error) is ForestHold and forest_failure_code is None:
                    forest_failure_code=cleanup_error.args[0] if cleanup_error.args[0] in FOREST_CODES else "forest-unknown"
                unknown=True
        if p is None and begin is not None: unknown=True
    finally:
        if owner is not None:
            try:owner.close()
            except BaseException:h=h or "family-release";unknown=True
        if monitor is not None:
            try:end_monitor(monitor,previous_subreaper,(p is None and begin is None and not unknown) or
                            (waited and empty and restored and not unknown))
            except BaseException:h=h or "family-release";unknown=True
        if inv is not None:
            try: measures=inv.metrics();inv.close()
            except BaseException: h=h or "family-inventory-close";unknown=True
        if fd is not None:
            try: os.close(fd)
            except OSError: h=h or "family-release";unknown=True
        for f in (out,err):
            if f is not None:
                try: f.close()
                except OSError: h=h or "family-release";unknown=True
    rc=None if p is None else p.returncode
    go=h is None and terminal_model(rc,valid,root_ready,waited,empty,restored,guarded,
         begin is not None and time.monotonic_ns()-begin<=WALL,max_output<=OUTCAP and not measures["observedCapBreachSticky"],unknown)
    return {"role":"stock-Bazel-bootstrap-version-only","status":"GO" if go else "H","code":None if go else (h or "family-deadline"),"rootStarts":started,
            "rootRC":rc,"rootPIDFDReady":root_ready,"rootDirectOwnedWait":waited,"ownedForestEmptyAndECHILD":empty,"baselineRestored":restored,
            "forestFailureCode":forest_failure_code,"threadBaselineFailureCode":thread_failure_code,
            "actualBaselineThreadIdentityCount":0 if thread_baseline is None else len(thread_baseline.first),
            "actualExactFinalThreadBaselineMatches":0 if thread_baseline is None else thread_baseline.final_matches,
            "actualCompleteTransientThreadCensus":False,
            "actualBootstrapPlanPin":bootstrap_plan_pin,"actualExactStreamedInstallManifestPin":bootstrap_manifest_pin,
            "actualCreditedEmbeddedJavaValidSamples":java_credited,
            "actualSubreaperSelected":monitor is not None,
            "actualObservedExecutableIdentityCount":0 if owner is None else len(owner.exe_roles),
            "actualObservedAdoptedIdentityCount":0 if owner is None else len(owner.adopted_seen),
            "actualDirectAdoptedReapCount":0 if owner is None else len(owner.reaped),
            "unknownRelease":unknown,"actualKernelHardCgroupObserved":hard_observed,"validSamples":valid,"attempts":attempts,
            "incompleteSamples":incomplete,"exitTransitionNoCredit":bool(exit_transition),"observedDescendantIdentities":len(seen),"validSampleDescendantIdentities":len(valid_seen),"allTransientChildrenSampled":False,
            "maxValidGapNs":maxgap,"maxObservedGapNs":max_observed_gap,"maxEmittedMemoryCurrent":max_current,"actualWholeJobMemoryPeak":max_peak,
            "maxPidsCurrent":max_pids,"minHostMemAvailable":min_host,
            "wholeJobCpuStatDelta":None if cpu0 is None or cpu_last is None else {k:cpu_last[k]-cpu0[k] for k in cpu0},
            "actorWallNs":None if begin is None or actor_stop is None else actor_stop-begin,
            "totalActorControlWallNs":None if begin is None else time.monotonic_ns()-begin,
            "maxAccountedGeneratedBytes":max_output,"inventory":measures,"parentHardAS":PARENT,"parentHardAfterSpawnVerified":parent_after_verified,"childHardAS":CHILD,"rootPolicyAndLimitsVerified":root_policy_verified,
            "wallDeadlineNs":WALL,"outputCapBytes":OUTCAP,"outputFileCapBytes":FILECAP,"outputLogCapBytes":LOGCAP,"outputEntryCap":ENTCAP,
            "retainedFDLimit":FDCAP,"noRetry":not go}
