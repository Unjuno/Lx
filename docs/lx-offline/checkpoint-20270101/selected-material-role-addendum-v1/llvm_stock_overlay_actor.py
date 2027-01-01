"""One genuine stock LLVM overlay Python actor, same closed target job.
No subprocess, filesystem change or network by import. Actor invocation
requires selected exact current stock source, output reserve and guard.
"""
import base64,hashlib,json,os,resource,select,signal,stat,subprocess,sys,time
from pathlib import Path
M=1<<20
STOCK_SCRIPT_REL="utils/bazel/overlay_directories.py"
STOCK_SCRIPT_PIN=[3299,"285fbd72d4743ecefa4694ea0d21927461a6cd8c6ae951193f67c4064e74b284"]
class Hold(Exception):pass
def need(c,k):
    if not c:raise Hold(k)
def pin(b):return [len(b),hashlib.sha256(b).hexdigest()]
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
LOADER=r"""import base64,hashlib,sys
raw=base64.b64decode(sys.argv[1].encode('ascii'),validate=True)
n=int(sys.argv[2]);h=sys.argv[3];p=sys.argv[4]
if len(raw)!=n or hashlib.sha256(raw).hexdigest()!=h:raise SystemExit(2)
sys.argv=[p]+sys.argv[5:]
exec(compile(raw,p,'exec'),{'__name__':'__main__','__file__':p,'__builtins__':__builtins__})
"""
def overlay_argv(job,plan,plan_pin,source,script_lock,py):
    need(type(plan) is dict and pin(canon(plan))==plan_pin and plan.get("schema")=="lx-stock-llvm-overlay-plan-v1" and
         plan.get("job")==str(job) and plan.get("actualFullTargetAdmission") is False and
         type(plan.get("stockActorTimeoutSeconds")) is int and plan["stockActorTimeoutSeconds"]==20 and
         type(source) is bytes and list(script_lock)==STOCK_SCRIPT_PIN==plan["stockScriptPin"]==pin(source) and 0<len(source)<=64*1024 and
         py=="/usr/local/bin/python3.12","llvm-overlay-plan")
    patched=job/"material/target-derived/llvm-raw-patched";out=job/"material/target-derived/llvm-project-stock"
    leaf=plan["stockScriptRelative"]
    need(leaf==STOCK_SCRIPT_REL and type(leaf) is str and Path(leaf).as_posix()==leaf and not Path(leaf).is_absolute() and all(x not in (".","..") for x in Path(leaf).parts) and
         plan["patchedRaw"]==str(patched) and plan["output"]==plan["stockActorCwd"]==str(out) and
         plan["stockActorArgv"]==["--src",str(patched),"--overlay",str(patched/"utils/bazel/llvm-project-overlay"),"--target","."],
         "llvm-overlay-plan")
    rows=plan["expectedRows"]
    need(type(rows) is list and 0<len(rows)<=500000 and all(type(r) is dict and r.get("kind") in ("dir","file","sym") for r in rows),
         "llvm-overlay-plan")
    paths=[r["path"] for r in rows];need(paths==sorted(paths) and len(paths)==len(set(paths)),"llvm-overlay-plan")
    # Source plan is exact; charge conservative allocation per expected entry
    # in addition to logical content and fixed log caps, inside existing job
    # aggregate. No continuous quota or syscall filesystem sandbox claim.
    logical=0
    for r in rows:
        if r["kind"]=="sym":logical+=len(r["rawLink"].encode("utf8"))
        elif r["kind"]=="file":logical+=r["pin"][0]
    need(logical<=16*M,"llvm-overlay-reserve")
    reservation=logical+4096*(len(rows)+3)+2*M
    argv=[py,"-I","-B","-c",LOADER,base64.b64encode(source).decode("ascii"),
          str(len(source)),script_lock[1],str(patched/leaf)]+plan["stockActorArgv"]
    return argv,reservation
def run_stock_overlay(job,plan,plan_pin,source,script_lock,python_identity,python_identity_pin,controller,L,family_cpu,
                      current_source_rejoin,reserve_output,d,selected):
    """One direct owned stock actor. Caller separately proves exact expected
    current source and existing cumulative reserve, with no other actor.
    No failed or unknown release produces a usable stock overlay receipt."""
    need(selected is True and controller.get("actualThisChildIrrevocableNetworkClosedBeforePublicHelperModulesOrNativeActor") is True and
         type(controller.get("actualRetainedSocketFds")) is int and controller["actualRetainedSocketFds"]==0 and
         type(controller.get("seccompAfter")) is int and type(controller.get("seccompBefore")) is int and
         controller["seccompAfter"]==controller["seccompBefore"]+1 and
         type(family_cpu) is int and family_cpu>=0 and len(os.listdir("/proc/self/task"))==1 and
         len(os.sched_getaffinity(0))==1 and family_cpu not in os.sched_getaffinity(0) and L.only_no_children(),"llvm-overlay-preactive")
    py=Path("/usr/local/bin/python3.12");real=py.resolve(strict=True)
    argv,reservation=overlay_argv(job,plan,plan_pin,source,script_lock,str(py))
    need(type(python_identity) is dict and python_identity.get("lexicalPath")==str(py) and python_identity.get("canonicalPath")==str(real) and
         python_identity.get("version")==[3,12,16] and all(type(v) is int for v in python_identity["version"]) and
         pin(canon(python_identity))==python_identity_pin,"llvm-overlay-python")
    L.require_stock_host_tool(py,real)
    need(L.st9(real.lstat())==python_identity["stat9"] and current_source_rejoin(plan_pin,python_identity_pin) is True and
         reserve_output(reservation) is True,"llvm-overlay-preactive")
    L.guard(job);L.tick(d)
    out=Path(plan["output"]);logs=job/"control/llvm-stock-overlay-actor"
    need(out.parent.resolve(strict=True)==out.parent and logs.parent.resolve(strict=True)==logs.parent and
         not os.path.lexists(out) and not os.path.lexists(logs),"llvm-overlay-root")
    out.mkdir(mode=0o700);logs.mkdir(mode=0o700);L.guard(job)
    op=logs/"stdout";ep=logs/"stderr";ofd=efd=readfd=writefd=None;pf=None;p=None
    known=False;release_known=False;no_actor_known=False;closure_known=True;launch_attempted=False;rc=None;starts=0;base=L.baseline();first=None
    deadline=min(d,time.monotonic_ns()+20*10**9)
    env={"PATH":"/usr/local/bin:/usr/bin:/bin","LANG":"C.UTF-8","LC_ALL":"C.UTF-8","TZ":"UTC"}
    def child():
        resource.setrlimit(resource.RLIMIT_AS,(384*M,384*M));resource.setrlimit(resource.RLIMIT_CPU,(20,20))
        resource.setrlimit(resource.RLIMIT_FSIZE,(M,M));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
        os.sched_setaffinity(0,{family_cpu});L.policy(True)
        need(os.sched_getaffinity(0)=={family_cpu},"llvm-overlay-affinity")
        os.write(writefd,b"OK\n");os.close(writefd)
    try:
        ofd=os.open(op,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
        efd=os.open(ep,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
        readfd,writefd=os.pipe2(os.O_CLOEXEC)
        L.tick(deadline);L.guard(job)
        launch_attempted=True;starts=None
        p=subprocess.Popen(argv,cwd=out,env=env,stdin=subprocess.DEVNULL,stdout=ofd,stderr=efd,
                           pass_fds=(writefd,),close_fds=True,start_new_session=True,preexec_fn=child)
        starts=1;to_close=writefd;writefd=None
        try:os.close(to_close)
        except OSError:closure_known=False;raise
        pf=os.pidfd_open(p.pid,0);L.pidfd_id(pf,p.pid);a=L.start_tick(p.pid);need(a[1]==os.getpid(),"llvm-overlay-direct-owner")
        poll=select.poll();poll.register(readfd,select.POLLIN)
        L.tick(deadline);events=poll.poll(max(0,(deadline-time.monotonic_ns())//1000000))
        need(bool(events) and os.read(readfd,4)==b"OK\n","llvm-overlay-policy-ack")
        rc=L.wait_direct(p,pf,a[:2],deadline,job,((op,ofd),(ep,efd)));known=True
        release_known=L.baseline()==base and L.only_no_children()
        need(rc==0 and release_known,"llvm-overlay-release")
        need(os.fstat(ofd).st_size==os.fstat(efd).st_size==0 and L.st9(os.fstat(ofd))==L.st9(op.lstat()) and
             L.st9(os.fstat(efd))==L.st9(ep.lstat()),"llvm-overlay-output")
        L.require_stock_host_tool(py,real)
        need(L.st9(real.lstat())==python_identity["stat9"] and current_source_rejoin(plan_pin,python_identity_pin) is True,"llvm-overlay-current")
        L.guard(job);L.tick(deadline)
    except BaseException:
        first="stock-overlay-actor-H"
    finally:
        if p is not None and not known and pf is not None:
            # Exact held directly owned PIDFD only. Do not claim normal
            # stop/wait/release after an unknown cleanup path.
            try:L.pidfd_id(pf,p.pid);signal.pidfd_send_signal(pf,signal.SIGKILL);p.wait(timeout=3)
            except BaseException:pass
        for fd in (pf,readfd,writefd,ofd,efd):
            if fd is not None:
                try:os.close(fd)
                except OSError:closure_known=False;first=first or "stock-overlay-actor-H"
    if first is None:
        try:
            need(known and closure_known and rc==0 and L.baseline()==base and L.only_no_children() and current_source_rejoin(plan_pin,python_identity_pin) is True,
                 "llvm-overlay-final")
            L.guard(job);L.tick(deadline)
        except BaseException:first="stock-overlay-actor-H"
    if first is not None:
        # Rejoin current normal process baseline only if actual root direct
        # release was proved; never turn settlement into a success result.
        if release_known:
            try:release_known=L.baseline()==base and L.only_no_children()
            except BaseException:release_known=False
        if not launch_attempted:
            try:no_actor_known=L.baseline()==base and L.only_no_children()
            except BaseException:no_actor_known=False
        baseline_known=release_known or no_actor_known
        return {"status":"H","rootStarts":starts if launch_attempted or no_actor_known else None,"rootRC":rc,
                "rootPIDFDReady":known,"rootDirectOwnedWait":known,"groupEmpty":baseline_known,"baselineRestored":baseline_known,
                "unknownRelease":not (baseline_known and closure_known),"actualLaunchAttempted":launch_attempted,
                "actualNoActorStartedKnown":no_actor_known,"actualDescriptorClosureKnown":closure_known,
                "actualFirstH":"stock-overlay-actor-H","actualNoRetry":True}
    return {"status":"GO","rootStarts":1,"rootRC":0,"rootPIDFDReady":True,"rootDirectOwnedWait":True,
            "groupEmpty":True,"baselineRestored":True,"unknownRelease":False,"actualStockOverlayPlanPin":plan_pin,
            "actualStockOverlaySourcePin":list(script_lock),"actualCurrentPythonIdentityPin":python_identity_pin,
            "actualLaunchAttempted":True,"actualNoActorStartedKnown":False,"actualDescriptorClosureKnown":True,
            "actualNoProcessCreationPolicyAck":True,"actualNoActorOutputLogBytes":True,
            "actualPhysicalOverlayInventoryStillRequired":True,"actualNoContinuousFilesystemQuotaClaim":True}
