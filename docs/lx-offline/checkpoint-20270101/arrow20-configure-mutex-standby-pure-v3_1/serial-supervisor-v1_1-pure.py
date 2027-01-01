import ast,copy,json,hashlib,types
src="\"\"\"One same-job serial supervisor with exact held direct-child receipt.\nThe outer never relaxes hard cgroup, network closure, or child family limits.\nImport and pure helpers start no actor.\n\"\"\"\nimport json,os,resource,select,signal,time\nM=1024*1024\nRECEIPT_CAP=16384\n# Existing actor deadline 180s + existing cleanup 3s + bounded stage controller\n# startup/receipt slack. This never extends the actor's own 180s or 100ms gap.\nSTAGE_NS=185_000_000_000\nclass StageHold(Exception):pass\ndef need(v,c):\n    if not v:raise StageHold(c)\ndef exact_pairs(rows):\n    out={}\n    for k,v in rows:\n        need(k not in out,\"stage-receipt-shape\");out[k]=v\n    return out\ndef result_shape(result):\n    return (type(result) is dict and type(result.get(\"status\")) is str and result[\"status\"] in (\"GO\",\"H\")\n         and (result.get(\"rootRC\") is None or type(result[\"rootRC\"]) is int)\n         and type(result.get(\"rootStarts\")) is int and result[\"rootStarts\"] in (0,1)\n         and type(result.get(\"rootPIDFDReady\")) is bool and type(result.get(\"rootDirectOwnedWait\")) is bool\n         and type(result.get(\"unknownRelease\")) is bool and type(result.get(\"groupEmpty\")) is bool\n         and type(result.get(\"baselineRestored\")) is bool)\ndef inventory_diagnostic_gate(role,result):\n    return (role==\"configure\" and result_shape(result) and result[\"status\"]==\"H\"\n         and result.get(\"code\")==\"family-inventory-directory\" and result[\"rootStarts\"]==1\n         and result[\"rootPIDFDReady\"] is True and result[\"rootDirectOwnedWait\"] is True\n         and result[\"groupEmpty\"] is True and result[\"baselineRestored\"] is True and result[\"unknownRelease\"] is False)\ndef inventory_diagnostic_shape(x,pairs):\n    # Only exact fixed public projection schema from the pinned inventory module.\n    keys={\"code\",\"predicate\",\"sourceCoordinate\",\"pathClass\",\"entryKind\",\"alreadyRetainedScratch\",\n          \"completeSnapshots\",\"boundedReenumerations\",\"retainedScratchDirectoryCount\",\"observedCapBreachSticky\"}\n    if type(x) is not dict or set(x)!=keys or x[\"code\"]!=\"inventory-directory\":return False\n    p,c=x[\"predicate\"],x[\"sourceCoordinate\"]\n    if type(p) is not str:return False\n    if p==\"unknown\":\n        if c is not None or x[\"pathClass\"]!=\"unknown\" or x[\"entryKind\"]!=\"unknown\" or x[\"alreadyRetainedScratch\"] is not None:return False\n    elif type(c) is not int or (p,c) not in pairs:return False\n    paths={\"unknown\",\"root\",\"cmake-scratch-parent\",\"cmake-scratch-root\",\"cmake-scratch-descendant\",\"cmake-scratch-unmatched\",\n           \"cmake-legacy-tmp-root\",\"cmake-legacy-tmp-descendant\",\"cmake-platform-info-root\",\"cmake-platform-info-other\",\n           \"cmake-files-other\",\"out\",\"tmp\",\"control\",\"other\"}|{a+b for a in (\"cmake-compiler-id-c\",\"cmake-compiler-id-cxx\",\"cmake-compiler-id-asm\") for b in (\"-root\",\"-descendant\")}\n    if type(x[\"pathClass\"]) is not str or x[\"pathClass\"] not in paths or type(x[\"entryKind\"]) is not str or x[\"entryKind\"] not in (\"unknown\",\"symlink\",\"regular\",\"directory\",\"other\"):return False\n    if any(x[k] is not None and type(x[k]) is not bool for k in (\"alreadyRetainedScratch\",\"observedCapBreachSticky\")):return False\n    return all(x[k] is None or (type(x[k]) is int and 0<=x[k]<=limit) for k,limit in\n        ((\"completeSnapshots\",1000000000),(\"boundedReenumerations\",1000000000),(\"retainedScratchDirectoryCount\",240)))\ndef capture_inventory_diagnostic(role,result,callback,pairs):\n    # In the child supervisor, before exit; the parent COW module is not authority.\n    if not inventory_diagnostic_gate(role,result):return None\n    try:\n        x=callback()\n        return x if inventory_diagnostic_shape(x,pairs) else None\n    except BaseException:return None\ndef receipt(raw,role,rc,pairs):\n    need(type(raw) is bytes and 0<len(raw)<=RECEIPT_CAP,\"stage-receipt-cap\")\n    x=json.loads(raw.decode(\"ascii\",\"strict\"),object_pairs_hook=exact_pairs)\n    need(type(x) is dict and set(x)=={\"schema\",\"role\",\"state\",\"result\",\"inventoryDiagnostic\"} and type(x[\"schema\"]) is int and x[\"schema\"]==2 and x[\"role\"]==role,\"stage-receipt-shape\")\n    if rc==0:\n        need(x[\"state\"]==\"returned\" and result_shape(x[\"result\"]),\"stage-receipt-shape\")\n        aux=x[\"inventoryDiagnostic\"]\n        # Independently validate received auxiliary. Invalid or unexpected\n        # projection must not replace the primary family result/hold.\n        if not inventory_diagnostic_gate(role,x[\"result\"]) or not inventory_diagnostic_shape(aux,pairs):aux=None\n        return x[\"result\"],aux\n    need(rc==2 and x[\"state\"]==\"unknown\" and x[\"result\"] is None and x[\"inventoryDiagnostic\"] is None,\"stage-receipt-shape\")\n    raise StageHold(\"stage-family-return-unknown\")\ndef known_family_go(r):\n    return (result_shape(r) and r[\"status\"]==\"GO\" and r[\"rootStarts\"]==1 and r.get(\"rootRC\")==0\n         and r[\"rootPIDFDReady\"] and r[\"rootDirectOwnedWait\"] and r[\"groupEmpty\"] and r[\"baselineRestored\"]\n         and not r[\"unknownRelease\"] and r.get(\"parentHardAfterSpawnVerified\") is True and r.get(\"rootPolicyAndLimitsVerified\") is True\n         and r.get(\"actualKernelHardCgroupObserved\") is True and type(r.get(\"validSamples\")) is int and r[\"validSamples\"]>=1\n         and r.get(\"pauseFramePartialUnknown\") is False and r.get(\"pauseFdCloseFailure\") is False\n         and r.get(\"pausePidfdReserve\")==16 and r.get(\"inventoryEffectiveRetainedFDLimit\")==240\n         and type(r.get(\"inventory\")) is dict and r[\"inventory\"].get(\"observedCapBreachSticky\") is False\n         and r.get(\"finalBaselineThreadProof\") is False)\ndef run_stage(role,argv,cwd,env,generated,family,inventory,inventory_diagnostic,pairs,guard,monitor_cpu,family_cpu,obs):\n    need(role in (\"configure\",\"mutex-leaf\"),\"stage-role\")\n    need(resource.getrlimit(resource.RLIMIT_AS)==(128*M,384*M)\n         and os.sched_getaffinity(0)=={monitor_cpu} and len(os.listdir(\"/proc/self/task\"))==1\n         and signal.getsignal(signal.SIGCHLD)==signal.SIG_DFL,\"stage-parent\")\n    guard(False);base=family[\"baseline\"]()\n    need(family[\"baseline\"]()==base,\"stage-baseline\")\n    readfd=writefd=held=None;pid=None;waited=False;known=False;ready=False\n    begin=time.monotonic_ns();deadline=begin+STAGE_NS\n    def tick():\n        need(time.monotonic_ns()<=deadline,\"stage-deadline\")\n    obs.update({\"supervisorStarts\":None,\"supervisorLaunchUnknown\":True,\"supervisorDirectWait\":False,\n                \"supervisorPIDFDReady\":False,\"supervisorBaselineRestored\":False,\"supervisorKnownRelease\":False,\n                \"supervisorRC\":None,\"stageWallNs\":None,\"familyResultKnown\":False})\n    try:\n        readfd,writefd=os.pipe2(os.O_CLOEXEC)\n        tick();pid=os.fork()\n        if pid==0:\n            # Trusted exact child supervisor only. Actual root is started by\n            # the old family monitor. Its child cannot inherit the receipt FD\n            # because old Popen close_fds=True and pipe CLOEXEC.\n            rc=2\n            try:\n                os.close(readfd)\n                try:\n                    result=family[\"run_family\"](argv,cwd,env,generated,inventory,guard,monitor_cpu,family_cpu)\n                    need(result_shape(result),\"stage-receipt-shape\")\n                    aux=capture_inventory_diagnostic(role,result,inventory_diagnostic,pairs)\n                    packet={\"schema\":2,\"role\":role,\"state\":\"returned\",\"result\":result,\"inventoryDiagnostic\":aux}\n                    raw=json.dumps(packet,sort_keys=True,separators=(\",\",\":\"),ensure_ascii=True).encode(\"ascii\")\n                    need(0<len(raw)<=RECEIPT_CAP,\"stage-receipt-cap\");rc=0\n                except BaseException:\n                    raw=json.dumps({\"schema\":2,\"role\":role,\"state\":\"unknown\",\"result\":None,\"inventoryDiagnostic\":None},separators=(\",\",\":\")).encode(\"ascii\")\n                    rc=2\n                off=0\n                while off<len(raw):\n                    n=os.write(writefd,raw[off:]);need(n>0,\"stage-receipt-write\");off+=n\n                os.close(writefd)\n            except BaseException:rc=2\n            os._exit(rc)\n        obs[\"supervisorStarts\"]=1;obs[\"supervisorLaunchUnknown\"]=False\n        os.close(writefd);writefd=None\n        held=os.pidfd_open(pid,0);family[\"check_pidfd\"](held,pid)\n        rr=family[\"proc\"](pid);anchor=rr[:4]\n        need(anchor[1:]==(os.getpid(),os.getpgrp(),os.getsid(0)),\"stage-identity\")\n        family[\"check_pidfd\"](held,pid);tick()\n        os.set_blocking(readfd,False)\n        po=select.poll();po.register(readfd,select.POLLIN|select.POLLHUP);po.register(held,select.POLLIN)\n        raw=bytearray();eof=False\n        while not (ready and eof):\n            tick();remaining=deadline-time.monotonic_ns();need(remaining>0,\"stage-deadline\")\n            evt=po.poll((remaining+999999)//1000000)\n            for fd,event in evt:\n                if fd==held:\n                    need(not ready and event==select.POLLIN,\"stage-pidfd-event\")\n                    ready=True;obs[\"supervisorPIDFDReady\"]=True;po.unregister(held)\n                elif fd==readfd:\n                    need(not eof and event!=0 and not(event&~(select.POLLIN|select.POLLHUP)),\"stage-receipt-event\")\n                    while True:\n                        tick()\n                        try:chunk=os.read(readfd,RECEIPT_CAP+1-len(raw))\n                        except BlockingIOError:break\n                        if not chunk:eof=True;po.unregister(readfd);break\n                        raw.extend(chunk);need(len(raw)<=RECEIPT_CAP,\"stage-receipt-cap\")\n                else:raise StageHold(\"stage-event\")\n        tick();family[\"check_pidfd\"](held,pid)\n        rr=family[\"proc\"](pid);need(rr[:4]==anchor and rr[4]==\"Z\",\"stage-identity\")\n        family[\"check_pidfd\"](held,pid);tick()\n        k,status=os.waitpid(pid,0);need(k==pid,\"stage-direct-wait\");waited=True\n        rc=os.waitstatus_to_exitcode(status);obs[\"supervisorDirectWait\"]=True;obs[\"supervisorRC\"]=rc\n        try:restored=family[\"baseline\"]()==base\n        except BaseException:restored=False\n        obs[\"supervisorBaselineRestored\"]=restored\n        guard(False);tick()\n        # An exact bounded return may be reported even if its underlying\n        # family release is unknown. The caller must gate every next stage\n        # and any generated-output read on this separate combined status.\n        result,aux=receipt(bytes(raw),role,rc,pairs);obs[\"familyResultKnown\"]=True\n        known=restored and not result[\"unknownRelease\"] and (result[\"rootStarts\"]==0 or\n               (result[\"rootPIDFDReady\"] and result[\"rootDirectOwnedWait\"] and result[\"groupEmpty\"] and result[\"baselineRestored\"]))\n        obs[\"supervisorKnownRelease\"]=known\n        os.close(readfd);readfd=None\n        os.close(held);held=None\n        tick()\n        need(resource.getrlimit(resource.RLIMIT_AS)==(128*M,384*M),\"stage-parent\")\n        return result,aux\n    finally:\n        # No post-reap signal, no numeric group signal or next stage on any H.\n        # If supervisor/family ownership is unknown, the hosted container\n        # teardown is separate; do not pretend this was known direct release.\n        for fd in (writefd,readfd,held):\n            if fd is not None:\n                try:os.close(fd)\n                except OSError:obs[\"supervisorKnownRelease\"]=False\n        obs[\"stageWallNs\"]=time.monotonic_ns()-begin\n        if not waited or not known or obs[\"stageWallNs\"]>STAGE_NS:obs[\"supervisorKnownRelease\"]=False\n"
assert [len(src.encode()),hashlib.sha256(src.encode()).hexdigest()]==[11313,"471fe7d42a2fb4407d423b251dd886bcbd3759e3ee9c4ab6081bfadcf18f9232"]
ns={"__name__":"pure"};exec(compile(src,"<exact stage source>","exec"),ns)
good={"status":"GO","rootStarts":1,"rootRC":0,"rootPIDFDReady":True,"rootDirectOwnedWait":True,"groupEmpty":True,"baselineRestored":True,"unknownRelease":False,
"parentHardAfterSpawnVerified":True,"rootPolicyAndLimitsVerified":True,"actualKernelHardCgroupObserved":True,"validSamples":1,"pauseFramePartialUnknown":False,"pauseFdCloseFailure":False,"pausePidfdReserve":16,"inventoryEffectiveRetainedFDLimit":240,"inventory":{"observedCapBreachSticky":False},"finalBaselineThreadProof":False}
assert ns["known_family_go"](good)
wrong=copy.deepcopy(good);wrong["rootRC"]=False;assert not ns["result_shape"](wrong)
try:ns["receipt"](json.dumps({"schema":True,"role":"configure","state":"returned","result":good,"inventoryDiagnostic":None}).encode(),"configure",0,frozenset())
except ns["StageHold"]:pass
else:raise AssertionError("boolean schema")
class Sim:
 def __init__(self,mode="good"):
  self.mode=mode;self.clock=0;self.proc_calls=0;self.base_calls=0;self.closes=[];self.waits=[];self.forks=0;self.npoll=0;self.obs={};self.result=copy.deepcopy(good)
  if mode=="known-H":self.result["status"]="H";self.result["rootRC"]=1
  if mode=="unknown-family":self.result["status"]="H";self.result["unknownRelease"]=True;self.result["groupEmpty"]=False
  self.rc=2 if mode=="child-unknown" else 0
  self.raw=json.dumps({"schema":2,"role":"configure","state":"unknown" if self.rc else "returned","result":None if self.rc else self.result,"inventoryDiagnostic":None}).encode()
  if mode=="duplicate-receipt":self.raw=self.raw[:-1]+b',"role":"configure"}'
  self.reads=[self.raw,b""]
 def tick(self):self.clock+=1000;return self.clock
 def baseline(self):
  self.base_calls+=1
  return {10:111,11:112} if self.mode=="baseline-drift" and self.base_calls>=3 else {10:111}
 def fork(self):self.forks+=1;return 20
 def proc(self,p):
  self.proc_calls+=1
  return (999 if self.mode=="identity" and self.proc_calls>1 else 222,10,1,1,"R" if self.proc_calls==1 else "Z")
 def check(self,fd,p):
  assert (fd,p)==(40,20)
 def close(self,fd):
  self.closes.append(fd)
  if self.mode=="close-fail" and fd==30:raise OSError("synthetic")
 def read(self,fd,n):
  assert fd==30 and n>0
  return self.reads.pop(0)
 def waitpid(self,p,flags):self.waits.append((p,flags));return (20,self.rc)
 def poll(self,*args):
  x=types.SimpleNamespace()
  x.register=lambda *a:None;x.unregister=lambda *a:None
  def pol(ms):
   self.npoll+=1
   if self.mode=="deadline":
    self.clock=185000000001;return []
   if self.mode=="event":return [(40,8)]
   return [(30,17),(40,1)] if self.mode!="ready-first" else [(40,1),(30,17)]
  x.poll=pol;return x
 def run(self):
  ns["time"]=types.SimpleNamespace(monotonic_ns=self.tick)
  ns["resource"]=types.SimpleNamespace(RLIMIT_AS=1,getrlimit=lambda _: (128*(1<<20),384*(1<<20)))
  ns["signal"]=types.SimpleNamespace(SIGCHLD=17,SIG_DFL=0,getsignal=lambda _:0)
  ns["os"]=types.SimpleNamespace(sched_getaffinity=lambda _:{0},listdir=lambda _:["10"],pipe2=lambda _:(30,31),O_CLOEXEC=1,fork=self.fork,close=self.close,pidfd_open=lambda p,f:40,getpid=lambda:10,getpgrp=lambda:1,getsid=lambda _:1,set_blocking=lambda *a:None,read=self.read,waitpid=self.waitpid,waitstatus_to_exitcode=lambda x:x)
  ns["select"]=types.SimpleNamespace(POLLIN=1,POLLHUP=16,poll=self.poll)
  family={"baseline":self.baseline,"proc":self.proc,"check_pidfd":self.check}
  return ns["run_stage"]("configure",["fixed"],"/fixed",{},"fixed",family,None,lambda:None,frozenset(),lambda _:None,0,1,self.obs)
for mode in ("good","ready-first","known-H","unknown-family","baseline-drift"):
 t=Sim(mode);r,aux=t.run()
 assert aux is None
 assert t.forks==1 and t.waits==[(20,0)] and t.obs["familyResultKnown"]
 assert t.obs["supervisorKnownRelease"]==(mode in ("good","ready-first","known-H"))
 assert ns["known_family_go"](r)==(mode in ("good","ready-first","baseline-drift"))
 if mode=="baseline-drift":assert not t.obs["supervisorBaselineRestored"]
for mode in ("identity","child-unknown","duplicate-receipt","deadline","event","close-fail"):
 t=Sim(mode)
 try:t.run()
 except BaseException:assert not t.obs["supervisorKnownRelease"] and t.forks==1
 else:raise AssertionError(mode)
# Exact source structure: a single supervisor fork, one underlying family
# invocation, one direct wait, no outer signal or post-reap group action.
tree=ast.parse(src);fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="run_stage")
calls=[n for n in ast.walk(fn) if isinstance(n,ast.Call)]
attrs=[n.func.attr for n in calls if isinstance(n.func,ast.Attribute)]
assert attrs.count("fork")==attrs.count("pidfd_open")==attrs.count("waitpid")==1
assert not any(x in attrs for x in ("kill","killpg","pidfd_send_signal","setsid","setpgid"))
assert "run_family" in ast.unparse(fn) and "os._exit" in ast.unparse(fn)
# Child capture and independent receipt validation; invalid auxiliary cannot
# destroy primary known family result or escape raw data.
pairs=frozenset((("retired-path-reuse",122),("directory-final-identity",263)))
diag={"code":"inventory-directory","predicate":"retired-path-reuse","sourceCoordinate":122,"pathClass":"cmake-scratch-root","entryKind":"directory",
      "alreadyRetainedScratch":True,"completeSnapshots":32,"boundedReenumerations":1,"retainedScratchDirectoryCount":2,"observedCapBreachSticky":False}
h=copy.deepcopy(good);h.update(status="H",code="family-inventory-directory",rootRC=-9)
calls=[]
def cb():calls.append(1);return diag
assert ns["capture_inventory_diagnostic"]("configure",h,cb,pairs)==diag and calls==[1]
for role,rr in (("mutex-leaf",h),("configure",good),("configure",{**h,"unknownRelease":True}),("configure",{**h,"groupEmpty":False})):
 assert ns["capture_inventory_diagnostic"](role,rr,cb,pairs) is None
assert calls==[1]
def pack(rr,aux,role="configure"):
 return json.dumps({"schema":2,"role":role,"state":"returned","result":rr,"inventoryDiagnostic":aux}).encode()
res,aux=ns["receipt"](pack(h,diag),"configure",0,pairs);assert res==h and aux==diag
unknown={"code":"inventory-directory","predicate":"unknown","sourceCoordinate":None,"pathClass":"unknown","entryKind":"unknown",
 "alreadyRetainedScratch":None,"completeSnapshots":None,"boundedReenumerations":None,"retainedScratchDirectoryCount":None,"observedCapBreachSticky":None}
assert ns["receipt"](pack(h,unknown),"configure",0,pairs)==(h,unknown)
bad_aux=0
for k,v in (("sourceCoordinate",999),("sourceCoordinate",True),("predicate","raw/path"),("pathClass","/private/path"),("entryKind",["other"]),
 ("alreadyRetainedScratch",1),("completeSnapshots",-1),("retainedScratchDirectoryCount",241),("observedCapBreachSticky",0),("code","other")):
 wrong=copy.deepcopy(diag);wrong[k]=v
 assert ns["capture_inventory_diagnostic"]("configure",h,lambda:wrong,pairs) is None
 assert ns["receipt"](pack(h,wrong),"configure",0,pairs)==(h,None);bad_aux+=1
assert ns["receipt"](pack(good,diag),"configure",0,pairs)==(good,None)
assert ns["receipt"](pack(h,diag,"mutex-leaf"),"mutex-leaf",0,pairs)==(h,None)
print(json.dumps({"actualActorStarts":0,"pureStagePositive":5,"pureStageNegative":8,"auxiliaryPositive":3,"auxiliaryInvalidCases":bad_aux,"producerNonGateNoCall":4,"consumerNonGateDrops":2,"exactUnderlyingUnknownNeverCombinedGO":True,"noRealForkSignalOrFilesystem":True,"singleSupervisorForkAndDirectWaitSource":True},sort_keys=True))
