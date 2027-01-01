#!/usr/bin/env python3
"""One public-only stock SDK libc archive strict-link/provider experiment."""
import contextlib
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import resource
import sys
import time

REPO=Path(__file__).resolve().parents[3]
GATE=REPO/"docs/lx-offline/arrow20-sdk34-platform-gate/repro.py"
GATE_PIN=(41424,"bb2b7a90cb38649be61c2432f26b45e5f913de557dcf38cd879ff8e9a703ca28","de32c99de6c5553d7913dcab2947882fabf7c4cf")
ROOT="lx-arrow20-sdk34-libc-provider-v1"
MIB=1024**2
CAP=256*1024
MODULE_CAP=MIB
TOOL_CAP=512*MIB
LIBC_CAP=32*MIB
ROLE="provider"
SYMBOLS=("pthread_atfork","dlopen","dlsym","dlerror")
WIRES={"pthread_atfork":[[127,127,127],[127]],"dlopen":[[127,127],[127]],
       "dlsym":[[127,127],[127]],"dlerror":[[],[127]]}
class Hold(Exception):pass
def need(ok,code):
    if not ok:raise Hold(code)
def emit(row):
    raw=json.dumps(row,sort_keys=True,separators=(",",":"))
    need(len(raw.encode("utf8"))<=CAP,"proof-size")
    print(raw,flush=True)
def base():
    import stat
    st=GATE.lstat()
    need(stat.S_ISREG(st.st_mode) and st.st_size==GATE_PIN[0],"public-gate-pin")
    fd=os.open(GATE,os.O_RDONLY|os.O_NOFOLLOW)
    try:
        before=os.fstat(fd)
        def stamp(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
        need(stamp(before)==stamp(st),"public-gate-pin")
        with os.fdopen(fd,"rb",closefd=False) as f:b=f.read(GATE_PIN[0]+1)
        need(stamp(os.fstat(fd))==stamp(before)==stamp(GATE.lstat()),"public-gate-pin")
    finally:os.close(fd)
    need((len(b),hashlib.sha256(b).hexdigest(),hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest())==GATE_PIN,"public-gate-pin")
    spec=importlib.util.spec_from_file_location("lx_exact_public_sdk_gate",GATE)
    g=importlib.util.module_from_spec(spec);exec(compile(b,str(GATE),"exec"),g.__dict__)
    return g
def selected_scope(G):
    # Scope-only aliases for one fresh provider role. The verified V4 guard,
    # caps, release handling, network policy, acquisition and parser remain unchanged.
    G.ROOT=ROOT;G.ROLES=(ROLE,)
    return G
def prepare(root):
    G=selected_scope(base());G.prepare(root)
    B=G.base();B.install_policy(False)
    manifests=B.load(root/"manifest.json",32*MIB)
    sdk=root/"src"/G.SDK_PATH
    prior=G.load(root/"gate-authority.json")
    need(prior.get("schema")=="lx.public-sdk-platform-gate-authority/v1" and type(prior.get("libc")) is dict,"public-libc-authority")
    linker=G.selected_sdk_file(sdk,manifests[1],"bin/wasm-ld",False,TOOL_CAP)
    need(Path(linker["relativeCanonicalPath"]).name in ("wasm-ld","lld"),"public-linker-flavor")
    G.write(root/"provider-authority.json",G.enc({"schema":"lx.public-sdk-libc-provider-authority/v1",
          "libc":prior["libc"],"linker":linker}))
    B.guard(root,True)
    emit({"stage":"provider-acquisition","stockSdkLibcAndLinkerManifestBound":True,
          "macroStarts":0,"syntaxStarts":0,"nmStarts":0,"actualLinkStarts":0,"nativeObjectStarts":0,"guestStarts":0})
def argv_for(tool,archive,rr):
    need(tool.name in ("wasm-ld","lld") and archive.name=="libc.a","public-linker-flavor")
    a=[str(tool)]
    if tool.name=="lld":a+=["-flavor","wasm"]
    return a+["-m","wasm32","--threads=1","--no-entry","--fatal-warnings","--unresolved-symbols=report-all",
              "--error-limit=20","--why-extract="+str(rr/"out/why-extract.tsv"),
              *("--trace-symbol="+n for n in SYMBOLS),*("--export="+n for n in SYMBOLS),
              "-o",str(rr/"out/linked.wasm"),str(archive)]
def missing_exports(raw):
    need(type(raw) is bytes and len(raw)<=CAP,"link-diagnostics")
    exact=set();other=0
    for line in raw.decode("utf8","strict").splitlines():
        if not line:continue
        m=re.fullmatch(r"(?:wasm-ld|lld): error: symbol exported via --export not found: (pthread_atfork|dlopen|dlsym|dlerror)",line)
        if m:
            need(m[1] not in exact,"link-diagnostic-duplicate")
            exact.add(m[1]);continue
        other+=1;need(other<=4096,"link-diagnostics")
    return {"exactExplicitRequiredExportNotFound":[n for n in SYMBOLS if n in exact],
            "otherNonemptyDiagnosticLineCount":other,
            "completeLinkFailureCauseClaimed":False,"sdkWideAbsenceProved":False}
def linked_code(raw,V):
    # Final image physical frames, never executed. Unique definitions are
    # resolved by exact required function exports, not by text symbol guesses.
    need(type(raw) is bytes and 8<len(raw)<=MODULE_CAP and raw[:8]==b"\0asm\1\0\0\0","module-framing")
    R=V.Reader;r=R(raw,8);core={};custom=set();count=0
    while r.p<r.e:
        kind,n=r.byte(),r.u();lo=r.p;hi=lo+n
        need(hi<=r.e and count<64,"module-framing");count+=1
        if kind==0:
            q=R(raw,lo,hi);s=q.name()
            need(s not in custom,"module-custom");custom.add(s)
        else:
            need(1<=kind<=13 and kind not in core,"module-section");core[kind]=(lo,hi)
        r.p=hi
    need({1,3,7,10}<=set(core) and 8 not in core and "linking" not in custom
         and not any(x.startswith("reloc.") for x in custom),"module-not-final")
    def section(k):return R(raw,*core[k])
    if 2 in core:
        q=section(2);need(q.u()==0,"module-imports");q.end()
    q=section(1);types=[];n=q.u();need(0<n<=4096,"module-vector")
    for _ in range(n):
        need(q.byte()==0x60,"module-type")
        a,b=list(q.take(q.u())),list(q.take(q.u()))
        need(len(a)+len(b)<=1024 and all(x in V.VALTYPES for x in a+b),"module-type")
        types.append([a,b])
    q.end()
    q=section(3);n=q.u();need(0<n<=100000,"module-vector")
    functions=[q.u() for _ in range(n)];q.end()
    need(all(x<len(types) for x in functions),"module-type")
    q=section(7);n=q.u();need(0<n<=4096,"module-vector");exports={}
    for _ in range(n):
        name,kind,ix=q.name(),q.byte(),q.u()
        need(name not in exports and 0<=kind<=4,"module-export")
        exports[name]=(kind,ix)
    q.end()
    need({k for k,v in exports.items() if v[0]==0}==set(SYMBOLS) and "_start" not in exports,"module-export")
    chosen={}
    for name in SYMBOLS:
        kind,ix=exports[name]
        need(kind==0 and ix<len(functions) and ix not in chosen and types[functions[ix]]==WIRES[name],"module-wire")
        chosen[ix]=name
    q=section(10);need(q.u()==len(functions),"module-code-count");rows={}
    for ix in range(len(functions)):
        n=q.u();lo=q.p;hi=lo+n;need(lo<hi<=q.e and raw[hi-1]==11,"module-body")
        h=R(raw,lo,hi);localgroups=h.u();need(localgroups<=4096,"module-body")
        for _ in range(localgroups):
            h.u();need(h.byte() in V.VALTYPES,"module-body")
        need(h.p<hi,"module-body")
        if ix in chosen:
            name=chosen[ix]
            rows[name]={"exportKind":0,"definedFunctionIndex":ix,"wire":WIRES[name],
                        "physicalBodyFileExtent":[lo,hi],"physicalBodyBytes":hi-lo,
                        "physicalBodySha256":hashlib.sha256(raw[lo:hi]).hexdigest()}
        q.p=hi
    q.end();need(set(rows)==set(SYMBOLS),"module-body")
    return {"moduleBytes":len(raw),"moduleSha256":hashlib.sha256(raw).hexdigest(),
            "importCount":0,"startSectionAbsent":True,"requiredPhysicalCode":{n:rows[n] for n in SYMBOLS},
            "wasmGuestExecutionProved":False}
def member_name(reference,archive):
    # Exact LLVM InputFiles.cpp toString(archiveName(memberName)).
    prefix=str(archive)+"("
    need(type(reference) is str and reference.startswith(prefix) and reference.endswith(")"),"archive-member")
    name=reference[len(prefix):-1]
    need(0<len(name)<=512 and not name.startswith("/") and re.fullmatch(r"[A-Za-z0-9_.+/-]+",name)
         and all(p not in ("",".","..") for p in name.split("/")),"archive-member")
    return name
def provenance(stdout,why,archive):
    need(type(stdout) is bytes and type(why) is bytes and len(stdout)<=CAP and len(why)<=CAP,"link-provenance")
    extracted=set();why_rows=why.decode("utf8","strict").splitlines()
    need(why_rows and why_rows[0]=="reference\textracted\tsymbol" and len(why_rows)<=4097,"why-extract")
    for line in why_rows[1:]:
        x=line.split("\t")
        need(len(x)==3 and 0<len(x[2])<=4096 and "\0" not in x[2],"why-extract")
        if x[0] not in ("--export","-u","<libcall>","<internal>"):
            member_name(x[0],archive)
        member=member_name(x[1],archive);extracted.add(member)
    need(extracted,"why-extract")
    defined={n:[] for n in SYMBOLS};trace_count=0
    for line in stdout.decode("utf8","strict").splitlines():
        if not line:continue
        m=re.fullmatch(r"(.+): (reference to|lazy definition of|definition of) (pthread_atfork|dlopen|dlsym|dlerror)",line)
        need(m is not None,"trace-grammar")
        trace_count+=1;need(trace_count<=4096,"trace-grammar")
        if m[1]=="<internal>" and m[2]=="reference to":continue
        member=member_name(m[1],archive)
        if m[2]=="definition of":defined[m[3]].append(member)
    rows={}
    for name in SYMBOLS:
        need(len(defined[name])==1 and defined[name][0] in extracted,"trace-definition")
        # The selected archive is the sole actual input. Only the public
        # member-name digest, not arbitrary trace text/path, is emitted.
        rows[name]={"exactDefinitiveTraceRows":1,"sameMemberInWhyExtract":True,
                    "publicArchiveMemberNameSha256":hashlib.sha256(defined[name][0].encode()).hexdigest()}
    return {"archiveSoleInput":True,"observedWhyExtractRows":len(why_rows)-1,
            "distinctExtractedMembers":len(extracted),"selectedTraceRows":trace_count,"required":rows}
def measured_row(rc,telemetry):
    return {"stage":"provider-link-child-direct-release","actualLinkStarts":1,"actualChildRC":rc,
            "nativeObjectStarts":0,"guestStarts":0,"telemetry":telemetry}
def retained_output(G,B,root,rr,row):
    B.guard(rr,False);B.output_cap(rr)
    B.save_output(rr,"metadata.json",row)
    B.guard(rr,False)
    total,by=G.aggregate_roles(root)
    need(set(by)=={ROLE},"role-final")
    emit({**row,"generatedRoleBytes":by[ROLE],"generatedAggregateBytes":total})
def provider(root):
    G=selected_scope(base());G.root_check(root)
    B=G.base();B.install_policy(False)
    auth=G.load(root/"provider-authority.json")
    need(auth.get("schema")=="lx.public-sdk-libc-provider-authority/v1","public-libc-authority")
    prior,_=G.aggregate_roles(root);G.reserve_role(prior)
    rr=root/"roles"/ROLE;need(not os.path.lexists(rr),"fresh-role")
    rr.mkdir(mode=0o700);(rr/"out").mkdir(mode=0o700);(rr/"tmp").mkdir(mode=0o700)
    G.bind_role_output_cap(B,root,rr);B.guard(rr,True);B.output_cap(rr)
    sdk=root/"src"/G.SDK_PATH
    tool=G.rejoin_selected(sdk,auth["linker"],TOOL_CAP)
    archive=G.rejoin_selected(sdk,auth["libc"],LIBC_CAP)
    need(archive.name=="libc.a" and B.file_pin(archive,LIBC_CAP)==auth["libc"]["pin"] and G.reg(archive)==auth["libc"]["stat9"],"libc-pin")
    fd=os.open(archive,os.O_RDONLY|os.O_NOFOLLOW)
    try:
        need(G.stamp(os.fstat(fd))==auth["libc"]["stat9"] and os.pread(fd,8,0)==b"!<arch>\n","libc-ar")
    finally:os.close(fd)
    B.paths=lambda local:(None,sdk,tool)
    anchor=B.pinned_compiler_anchor(rr,auth["linker"]["pin"])
    argv=argv_for(tool,archive,rr)
    capture=G.BoundedMonitorCapture()
    try:
        with contextlib.redirect_stdout(capture):
            # Internal metadata label preserves exact inherited guard and
            # release-control schema. This is actually one selected LINK actor.
            t=B.run_once(rr,argv,"metadata",anchor)
    except Exception as e:
        try:h=G.emitted_hold(capture)
        except Exception:raise Hold("monitor-control-unavailable") from None
        emit({**G.monitor_projection(B,h),"stage":"provider-link-monitor-HOLD","role":ROLE,
              "nativeObjectStarts":0,"guestStarts":0})
        if not isinstance(e,B.Hold):raise Hold("monitor-unknown") from None
        saved=G.rejoin_negative_control(G.strict_json(B.read_small(rr/"metadata-H.json",CAP)),h)
        telemetry=G.accepted_negative_telemetry(B,saved)
        need(G.reg(archive)==auth["libc"]["stat9"] and G.reg(tool)==auth["linker"]["stat9"],"provider-input-rejoin")
        emit(measured_row(1,telemetry))
        diagnostic=missing_exports(B.read_small(rr/"out/metadata.stderr",CAP))
        row={"stage":"public-sdk-libc-strict-export-link","status":"HOLD",
             "actualLinkStarts":1,"actualLinkRC":1,"nativeObjectStarts":0,"guestStarts":0,
             "scope":"sole-stock-libc-archive","exactPublicLibcPin":auth["libc"]["pin"],
             "exactPublicLinkerPin":auth["linker"]["pin"],"originalMonitorHoldPreserved":True,
             "exactSavedAndEmittedControlRejoined":True,"requiredPhysicalCodeProved":False,
             "noRetry":True,"diagnostics":diagnostic,"telemetry":telemetry}
        retained_output(G,B,root,rr,row)
        return 2
    need(capture.text()=="" and t["starts"]==1 and t["rc"]==0 and t["directOwnedWaitKnown"] is True
         and t["pidfdReadyObserved"] is True and G.reg(archive)==auth["libc"]["stat9"]
         and G.reg(tool)==auth["linker"]["stat9"],"provider-input-rejoin")
    emit(measured_row(0,t))
    # Successful child release is recorded before any parser admission.
    typed_begin=time.monotonic_ns()
    need(os.sched_getaffinity(0)=={t["monitorCPU"]} and resource.getrlimit(resource.RLIMIT_AS)==(B.PARENT,B.PARENT),"typed-guard")
    B.install_policy(True)
    typed_initial=B.guard(rr,True,True)
    V=B.public_module(B.PARSER)
    typed_internal=B.guard(rr,True,True,external=False)
    need(typed_initial-min(typed_initial,typed_internal)<=B.TYPED_ENVELOPE,"typed-guard")
    raw=B.read_small(rr/"out/linked.wasm",MODULE_CAP)
    physical=linked_code(raw,V)
    origin=provenance(B.read_small(rr/"out/metadata.stdout",CAP),
                      B.read_small(rr/"out/why-extract.tsv",CAP),archive)
    typed_post=B.guard(rr,False,True);B.output_cap(rr)
    hwm=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024;wall=time.monotonic_ns()-typed_begin
    need(hwm<=B.PARENT and wall<=30*10**9 and typed_initial-min(typed_initial,typed_internal,typed_post)<=B.TYPED_ENVELOPE,"typed-guard")
    row={"stage":"public-sdk-libc-strict-export-link","status":"GO",
         "actualLinkStarts":1,"actualLinkRC":0,"nativeObjectStarts":0,"guestStarts":0,
         "scope":"sole-stock-libc-archive","exactPublicLibcPin":auth["libc"]["pin"],
         "exactPublicLinkerPin":auth["linker"]["pin"],"strictNoUnresolvedImports":True,
         "requiredPhysicalCodeProved":True,"physical":physical,"provenance":origin,
         "telemetry":t,"typedResource":{"assignedCPU":t["monitorCPU"],"assignedCPUCount":1,
         "hardAS":B.PARENT,"initialAvailable":typed_initial,"internalAvailable":typed_internal,
         "postAvailable":typed_post,"wallNs":wall,"peakRSS":hwm},
         "runtimeBehaviorProved":False,"privateRuntimeOrFormalPass":False}
    B.save_output(rr,"metadata.json",row)
    final=B.guard(rr,False,True);total,by=G.aggregate_roles(root)
    final_hwm=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024;final_wall=time.monotonic_ns()-typed_begin
    need(set(by)=={ROLE} and final_hwm<=B.PARENT and final_wall<=30*10**9 and
         typed_initial-min(typed_initial,typed_internal,typed_post,final)<=B.TYPED_ENVELOPE,"typed-guard")
    emit({**row,"typedFinalGuard":{"available":final,"peakRSS":final_hwm,"wallNs":final_wall},
          "generatedRoleBytes":by[ROLE],"generatedAggregateBytes":total})
    return 0
def u(n):
    b=bytearray()
    while n>=128:b.append((n&127)|128);n>>=7
    b.append(n);return bytes(b)
def nm(s):
    b=s.encode("utf8");return u(len(b))+b
def sec(k,b):return bytes([k])+u(len(b))+b
def fixture(types=None,exports=None,funcs=None,bodies=None,extra=b""):
    types=types if types is not None else [WIRES[n] for n in SYMBOLS]
    funcs=funcs if funcs is not None else [0,1,2,3]
    exports=exports if exports is not None else [(n,0,i) for i,n in enumerate(SYMBOLS)]
    bodies=bodies if bodies is not None else [b"\0\x41\0\x0b"]*4
    t=u(len(types))+b"".join(b"\x60"+u(len(a))+bytes(a)+u(len(b))+bytes(b) for a,b in types)
    f=u(len(funcs))+b"".join(u(i) for i in funcs)
    e=u(len(exports))+b"".join(nm(n)+bytes([k])+u(i) for n,k,i in exports)
    c=u(len(bodies))+b"".join(u(len(b))+b for b in bodies)
    return b"\0asm\1\0\0\0"+sec(1,t)+sec(3,f)+sec(7,e)+sec(10,c)+extra
def selftest():
    G=base();G.selftest();B=G.base();V=B.public_module(B.PARSER)
    positive=negative=0
    def ok(x):
        nonlocal positive
        need(x,"test-positive");positive+=1
    def bad(f):
        nonlocal negative
        try:f()
        except (Hold,V.Hold,ValueError,UnicodeError,KeyError,IndexError):negative+=1
        else:raise Hold("test-negative-accepted")
    def p(b):return linked_code(b,V)
    got=p(fixture());ok(len(got["requiredPhysicalCode"])==4 and got["importCount"]==0)
    ex=[(n,0,i) for i,n in enumerate(SYMBOLS)]
    bad(lambda:p(fixture(exports=ex[:-1])))
    bad(lambda:p(fixture(exports=ex+[ex[0]])))
    bad(lambda:p(fixture(exports=ex[:2]+[(SYMBOLS[2],0,1),ex[3]])))
    bad(lambda:p(fixture(exports=ex[:3]+[(SYMBOLS[3],1,3)])))
    bad(lambda:p(fixture(exports=ex+[("_start",0,0)])))
    bad(lambda:p(fixture(funcs=[0,1,2,2])))
    bad(lambda:p(fixture(bodies=[b"\0\x41\0\x0b"]*3)))
    bad(lambda:p(fixture(bodies=[b"\0\x41\0\0"]*4)))
    bad(lambda:p(fixture(extra=sec(8,b"\0"))))
    bad(lambda:p(fixture(extra=sec(0,nm("linking")))))
    bad(lambda:p(fixture(extra=sec(0,nm("reloc.CODE")))))
    bad(lambda:p(fixture(extra=sec(2,b"\1"+nm("m")+nm("f")+b"\0\0"))))
    bad(lambda:p(fixture(extra=sec(7,b"\0"))))
    archive=Path("/fixture/libc.a")
    a=str(archive)
    # Multiple required functions can legitimately share an extracted member;
    # why-extract records only the trigger, while trace binds each definition.
    stdout="".join(a+"(dl.c.o): definition of "+n+"\n" for n in SYMBOLS).encode()
    why=("reference\textracted\tsymbol\n--export\t"+a+"(dl.c.o)\t"+SYMBOLS[0]+"\n").encode()
    got=provenance(stdout,why,archive);ok(got["distinctExtractedMembers"]==1 and len(got["required"])==4)
    bad(lambda:provenance(stdout.replace(b"definition of",b"lazy definition of"),why,archive))
    bad(lambda:provenance(stdout+stdout[:stdout.index(b"\n")+1],why,archive))
    bad(lambda:provenance(stdout.replace(b"dl.c.o",b"foreign.c.o",1),why,archive))
    bad(lambda:provenance(stdout,why.replace(b"/fixture/",b"/other/"),archive))
    bad(lambda:provenance(stdout,why.replace(b"dl.c.o",b"../dl.c.o"),archive))
    bad(lambda:provenance(stdout+b"surprise\n",why,archive))
    bad(lambda:provenance(stdout,why.replace(b"reference\t",b"wrong\t"),archive))
    x=missing_exports(b"wasm-ld: error: symbol exported via --export not found: pthread_atfork\n"
                      b"lld: error: symbol exported via --export not found: dlsym\n")
    ok(x["exactExplicitRequiredExportNotFound"]==["pthread_atfork","dlsym"] and x["otherNonemptyDiagnosticLineCount"]==0)
    x=missing_exports(b"note: wasm-ld: error: symbol exported via --export not found: dlopen\n"
                      b"wasm-ld: error: symbol exported via --export not found: different\n")
    ok(x["exactExplicitRequiredExportNotFound"]==[] and x["otherNonemptyDiagnosticLineCount"]==2)
    bad(lambda:missing_exports(b"wasm-ld: error: symbol exported via --export not found: dlerror\n"*2))
    a=argv_for(Path("/fixture/lld"),archive,Path("/fixture/provider"))
    ok(a[:3]==["/fixture/lld","-flavor","wasm"] and a[-1]==str(archive)
       and all("--export="+n in a for n in SYMBOLS) and not any("allow-undefined" in x for x in a))
    bad(lambda:argv_for(Path("/fixture/llvm-nm"),archive,Path("/fixture/provider")))
    emit({"stage":"provider-source-only-selftest","positive":positive,"negative":negative,
          "actualLinkStarts":0,"nativeObjectStarts":0,"guestStarts":0})
def main():
    if len(sys.argv)==2 and sys.argv[1]=="selftest":selftest();return 0
    need(len(sys.argv)==3 and sys.argv[1] in ("prepare","provider"),"cli")
    root=Path(sys.argv[2])
    if sys.argv[1]=="prepare":prepare(root);return 0
    return provider(root)
if __name__=="__main__":
    try:sys.exit(main())
    except Exception as e:
        codes={"public-gate-pin","proof-size","public-libc-authority","public-linker-flavor","link-diagnostics",
               "link-diagnostic-duplicate","module-framing","module-custom","module-section","module-not-final",
               "module-imports","module-vector","module-type","module-export","module-wire","module-code-count",
               "module-body","archive-member","link-provenance","why-extract","trace-grammar","trace-definition",
               "role-final","fresh-role","libc-pin","libc-ar","monitor-control-unavailable","monitor-unknown",
               "provider-input-rejoin","typed-guard","cli","test-positive","test-negative-accepted"}
        code=e.args[0] if isinstance(e,Hold) and len(e.args)==1 and e.args[0] in codes else "unexpected-provider-H"
        emit({"stage":"provider-HOLD","code":code,"nativeObjectStarts":0,"guestStarts":0,"noRetry":True})
        sys.exit(2)
