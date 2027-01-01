#!/usr/bin/env python3
"""One public role70 dependency diagnostic; original V9 admission unchanged."""
import contextlib, hashlib, io, json, os, resource, shlex, signal, stat, sys, time, types
from pathlib import Path

HERE=Path(__file__).resolve().parent
SOURCE=HERE/"repro.py"
SOURCE_SIZE=76791
SOURCE_SHA="f071d630925acda992776ac9599bdf66e1d81888de5f4571d3786d8b076d26dd"
SOURCE_GIT="9cdc10f1690ed60d276d5112349d1a255f2d08af"
INDEX=70
ROLE="duckdb_build/third_party/brotli/common/shared_dictionary.cpp"
CAP=256*1024
STAGE="dependency-diagnostic"
PHASES={268:"role-paths",269:"utf8-decode",270:"delimiter-or-control",
        271:"delimiter-split",272:"lhs-token-or-target",273:"rhs-token-or-roster",
        274:"manifest-roots",275:"counter-init",276:"dependency-loop",
        277:"dependency-path",278:"path-absolute-or-normalized",
        279:"manifest-root-selection",280:"manifest-root-count",
        281:"manifest-stat-rejoin",282:"result"}
NULLABLE_COUNTS=("rawBytes","colonCount","lhsTokenCount","rhsCount","distinctRhsCount",
                 "dependencyOrdinal","treeMatchCount")
NULLABLE_BOOLS=("crPresent","nulPresent","lhsMatchesTarget","sourcePresent",
                "pathAbsolute","pathNormalized","priorManifestRejoinsComplete")
TNUM=("starts","rc","samples","sampleAttempts","waitObservations","peakRSS","peakVSZ",
      "maxGapNs","maxAcquisitionNs","maxPollWaitNs","maxWakeLatenessNs","initialAvailable",
      "postAvailable","maxDecline","childObservedWallNs","actorWallNs","ownedOutputBytes")
TBOOL=("directOwnedWaitKnown","pidfdReadyObserved")
CLASS_CODES=("hold","unicode-decode","value-error","file-not-found","permission",
             "os-error","key-error","type-error","other")
HOLD_CODES=("dep","source-stat","regular","role","unexpected")
def insist(ok):
    if not ok:raise V.Hold("role")
def load_exact():
    before=SOURCE.lstat()
    if not stat.S_ISREG(before.st_mode) or before.st_size!=SOURCE_SIZE:
        raise RuntimeError("pinned-public-source")
    fd=os.open(SOURCE,os.O_RDONLY|os.O_NOFOLLOW)
    try:
        def identity(x):return (x.st_dev,x.st_ino,x.st_mode,x.st_size,x.st_mtime_ns,x.st_ctime_ns)
        if identity(os.fstat(fd))!=identity(before):raise RuntimeError("pinned-public-source")
        with os.fdopen(fd,"rb",closefd=False) as f:raw=f.read(SOURCE_SIZE+1)
        if identity(os.fstat(fd))!=identity(before) or identity(SOURCE.lstat())!=identity(before):
            raise RuntimeError("pinned-public-source")
    finally:os.close(fd)
    if (len(raw)!=SOURCE_SIZE or hashlib.sha256(raw).hexdigest()!=SOURCE_SHA or
        hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!=SOURCE_GIT):
        raise RuntimeError("pinned-public-source")
    m=types.ModuleType("lx_v9_exact")
    m.__file__=str(SOURCE);sys.modules[m.__name__]=m
    exec(compile(raw,str(SOURCE),"exec"),m.__dict__)
    return m
try:V=load_exact()
except Exception:
    print(json.dumps({"status":"HOLD","code":"pinned-public-source"}),flush=True)
    raise SystemExit(2)
ORIGINAL_DEPS=V.deps
ORIGINAL_REDUCER=V.bounded_failure_rows
def class_code(e):
    return {V.Hold:"hold",UnicodeDecodeError:"unicode-decode",ValueError:"value-error",
            FileNotFoundError:"file-not-found",PermissionError:"permission",OSError:"os-error",
            KeyError:"key-error",TypeError:"type-error"}.get(type(e),"other")
def dep_frame(e):
    # Inspect only the exact immutable function's traceback frame. No traceback,
    # exception string, variable text, file name or path is ever emitted.
    t=e.__traceback__;found=[]
    for _ in range(64):
        if t is None:break
        if t.tb_frame.f_code is ORIGINAL_DEPS.__code__:found.append(t)
        t=t.tb_next
    if t is not None or len(found)!=1:return None,{}
    return found[0].tb_lineno,found[0].tb_frame.f_locals
def clean_telemetry(x):
    # LAST_CHILD_SUMMARY is set by the exact monitor only after direct owned
    # wait, PIDFD observation and clean release; no inference from controller RC.
    if type(x) is not dict or x.get("stage")!="native":return None
    t=x.get("telemetry")
    if type(t) is not dict:return None
    if not all(type(t.get(k)) is int and 0<=t[k]<2**63 for k in TNUM):return None
    if not (t["starts"]==1 and t["rc"]==0 and 1<=t["samples"]<=6000 and
            t["samples"]<=t["sampleAttempts"]<=6001 and
            t["waitObservations"]<=6001 and all(t.get(k) is True for k in TBOOL)):return None
    return {k:t[k] for k in (*TNUM,*TBOOL)}
def valid_telemetry(t):
    return t is None or (type(t) is dict and set(t)==set((*TNUM,*TBOOL)) and
                         clean_telemetry({"stage":"native","telemetry":t})==t)
def failure_row(e,raw):
    x={"stage":STAGE,"status":"HOLD","selectedIndex":INDEX,
       "failurePhase":"unknown","exceptionClass":class_code(e),"holdCode":None,
       "nativeCleanOwnedReleaseTelemetry":None,
       **{k:None for k in (*NULLABLE_COUNTS,*NULLABLE_BOOLS)}}
    if type(e) is V.Hold and len(e.args)==1 and e.args[0] in HOLD_CODES:x["holdCode"]=e.args[0]
    if type(raw) is bytes and len(raw)<=CAP:x["rawBytes"]=len(raw)
    try:
        x["nativeCleanOwnedReleaseTelemetry"]=clean_telemetry(getattr(V.LAST_BASE,"LAST_CHILD_SUMMARY",None))
        line,f=dep_frame(e);x["failurePhase"]=PHASES.get(line,"unknown")
        if type(f.get("s")) is str:
            s=f["s"];x.update(crPresent="\r" in s,nulPresent="\0" in s,colonCount=s.count(":"))
        if line==272 and type(f.get("lhs")) is str:
            # Only a bounded replay of already-held lhs tokens, no I/O or
            # admission; the original parser has already failed.
            try:
                tokens=shlex.split(f["lhs"]);x.update(lhsTokenCount=len(tokens),lhsMatchesTarget=tokens==[str(f["obj"])])
            except ValueError:pass
        if type(f.get("names")) is list and all(type(y) is str for y in f["names"]):
            names=f["names"];x.update(rhsCount=len(names),distinctRhsCount=len(set(names)),
                                      sourcePresent=str(f["source"]) in names)
        if line in (278,280,281) and type(f.get("counts")) is list:
            counts=f["counts"]
            if len(counts)==2 and all(type(y) is int and y>=0 for y in counts):
                x.update(dependencyOrdinal=sum(counts),priorManifestRejoinsComplete=True)
            p=f.get("p");name=f.get("name")
            if isinstance(p,Path) and type(name) is str:
                x.update(pathAbsolute=p.is_absolute(),pathNormalized=p==Path(os.path.normpath(name)))
            if line in (280,281) and type(f.get("m")) is list:x["treeMatchCount"]=len(f["m"])
    except Exception:
        # Diagnostic arithmetic must never replace the original admission H.
        # The exact original exception is re-raised by the calling wrapper.
        x.update({k:None for k in (*NULLABLE_COUNTS,*NULLABLE_BOOLS)})
        x["failurePhase"]="unknown"
    return x
def projected(x):
    expected={"stage","status","selectedIndex","failurePhase","exceptionClass","holdCode",
              "nativeCleanOwnedReleaseTelemetry",*NULLABLE_COUNTS,*NULLABLE_BOOLS}
    if type(x) is not dict or set(x)!=expected:return None
    if not (x["stage"]==STAGE and x["status"]=="HOLD" and
            type(x["selectedIndex"]) is int and x["selectedIndex"]==INDEX and
            x["failurePhase"] in (*PHASES.values(),"unknown") and
            x["exceptionClass"] in CLASS_CODES and x["holdCode"] in (*HOLD_CODES,None) and
            valid_telemetry(x["nativeCleanOwnedReleaseTelemetry"])):return None
    if not all(x[k] is None or type(x[k]) is int and 0<=x[k]<=CAP for k in NULLABLE_COUNTS):return None
    if not all(x[k] is None or type(x[k]) is bool for k in NULLABLE_BOOLS):return None
    if x["dependencyOrdinal"] is not None and not 0<=x["dependencyOrdinal"]<8192:return None
    if x["treeMatchCount"] is not None and not 0<=x["treeMatchCount"]<=2:return None
    if x["distinctRhsCount"] is not None and (x["rhsCount"] is None or x["distinctRhsCount"]>x["rhsCount"]):return None
    return {k:x[k] for k in sorted(expected)}
def observed_deps(root,P,index,raw):
    insist(index==INDEX and P["native"][index]==ROLE)
    try:return ORIGINAL_DEPS(root,P,index,raw)
    except Exception as e:
        try:
            x=projected(failure_row(e,raw))
            if x is not None:print(json.dumps(x,sort_keys=True),flush=True)
        except Exception:pass
        raise
def reducer(records,role,index):
    diagnostic=[x for x in records if x.get("stage")==STAGE]
    safe=ORIGINAL_REDUCER([x for x in records if x.get("stage")!=STAGE],role,index)
    if role==ROLE and index==INDEX and len(diagnostic)==1:
        try:
            row=projected(diagnostic[0])
            if row is not None:safe.append(row)
        except Exception:pass
    return safe
def selected(P):
    insist(len(P["native"])==354 and len(set(P["native"]))==354 and P["native"][INDEX]==ROLE)
def one_unit(root,d,index,stage):
    insist(index==INDEX and stage in ("probe","compile"))
    # Validate the exact selected role inside the original single plan load.
    original_load=V.load_plan
    def load_selected(r,expected=None):
        P,h=original_load(r,expected);selected(P);return P,h
    V.load_plan=load_selected
    if stage=="compile":V.deps=observed_deps
    # Same exact role probe and compile including all monitoring and output
    # admission. The wrapper adds diagnostics only if the original deps fails.
    V.unit(root,d,index,stage)
def diagnostic(root):
    P,d=V.load_plan(root);selected(P)
    B=V.base()
    B.guard(root,True);B.install_policy(False)
    resource.setrlimit(resource.RLIMIT_AS,(128*V.M,V.HEAVY_HARD))
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    signal.signal(signal.SIGTERM,lambda sig,frame:(_ for _ in ()).throw(V.Hold("actor-time")))
    begin=V.start_clock()
    n,src,rr,obj,dep=V.role_paths(root,P,INDEX)
    rr.mkdir(mode=0o700);(rr/"out").mkdir(mode=0o700);(rr/"tmp").mkdir(mode=0o700)
    cmd=[sys.executable,"-IB",str(Path(__file__).resolve())]
    V.bounded_failure_rows=reducer
    m=V.run_stage(root,cmd+["unit",str(root),d,str(INDEX),"probe"],f"{INDEX:04d}-metadata",150,begin,V.UNIT_CAP,n,INDEX)
    V.need(m["stage"]=="metadata" and m["index"]==INDEX and m["nativeStarts"]==0 and m["telemetry"]["rc"]==0,"metadata")
    print(json.dumps({"stage":"role70-metadata-complete","selectedIndex":INDEX,
                      "metadataStarts":1,"nativeStarts":0,"argc":m["argc"]},sort_keys=True),flush=True)
    r=V.run_stage(root,cmd+["unit",str(root),d,str(INDEX),"compile"],f"{INDEX:04d}-native",150,begin,V.UNIT_CAP,n,INDEX)
    V.need(r["stage"]=="native" and r["index"]==INDEX and r["telemetry"]["rc"]==0 and r["telemetry"]["starts"]==1,"role")
    telemetry=clean_telemetry({"stage":"native","telemetry":r["telemetry"]})
    insist(telemetry is not None)
    print(json.dumps({"stage":"role70-diagnostic-complete","selectedIndex":INDEX,
        "metadataStarts":1,"nativeStarts":1,"originalDependencyAdmissionPassed":True,
        "object":r["object"],"dependencyCounts":r["dependencies"],
        "nativeCleanOwnedReleaseTelemetry":telemetry,
        "prefixCompileStarts":0,"archiveStarts":0,"linkStarts":0,"guestStarts":0},sort_keys=True),flush=True)
def tests():
    from unittest.mock import patch
    P={"native":[f"duckdb_build/u{i}.cpp" for i in range(354)],"sdkRoot":"sdk",
       "buildRows":{},"sdkRows":{}}
    P["native"][INDEX]=ROLE;selected(P)
    root=Path("/synthetic");_,src,rr,obj,dep=V.role_paths(root,P,INDEX)
    prefix=(str(obj)+": ").encode();source=str(src).encode()
    def fake_rejoin(path,tree,rows):
        if path.name=="absent.h":raise V.Hold("source-stat")
    def example(raw,phase,checks):
        b=io.StringIO()
        with contextlib.redirect_stdout(b):
            try:observed_deps(root,P,INDEX,raw)
            except Exception:pass
            else:raise V.Hold("role")
        q=json.loads(b.getvalue())
        insist(q["failurePhase"]==phase and all(q[k]==v for k,v in checks.items()))
        insist(projected(q)==q and reducer([q],ROLE,INDEX)==[q] and b"synthetic" not in b.getvalue().encode())
        return q
    negative=positive=0
    with patch.object(V,"rejoin",side_effect=fake_rejoin):
        insist(observed_deps(root,P,INDEX,prefix+source)==ORIGINAL_DEPS(root,P,INDEX,prefix+source));positive+=1
        for raw,phase,checks in [
          (prefix+source+b":","delimiter-or-control",{"colonCount":2}),
          (prefix+source+b"\r","delimiter-or-control",{"crPresent":True}),
          (prefix+source+b"\0","delimiter-or-control",{"nulPresent":True}),
          (b"other: "+source,"lhs-token-or-target",{"lhsTokenCount":1,"lhsMatchesTarget":False}),
          (b"': "+source,"lhs-token-or-target",{"exceptionClass":"value-error","lhsTokenCount":None}),
          (prefix+b"'","rhs-token-or-roster",{"exceptionClass":"value-error","rhsCount":None}),
          (prefix,"rhs-token-or-roster",{"rhsCount":0,"sourcePresent":False}),
          (prefix+source+b" "+source,"rhs-token-or-roster",{"rhsCount":2,"distinctRhsCount":1}),
          (prefix+b"/synthetic/build/another.cpp","rhs-token-or-roster",{"sourcePresent":False}),
          (prefix+source+b" relative.h","path-absolute-or-normalized",{"dependencyOrdinal":1,"pathAbsolute":False}),
          (prefix+source+b" /synthetic/build/../bad.h","path-absolute-or-normalized",{"dependencyOrdinal":1,"pathNormalized":False}),
          (prefix+source+b" /unselected/x.h","manifest-root-count",{"dependencyOrdinal":1,"treeMatchCount":0}),
          (prefix+source+b" /synthetic/build/absent.h","manifest-stat-rejoin",{"dependencyOrdinal":1,"holdCode":"source-stat"}),
          (prefix+b"\xff","utf8-decode",{"exceptionClass":"unicode-decode"})]:
            q=example(raw,phase,checks);negative+=1
    t={k:1 for k in TNUM};t.update(rc=0,**{k:True for k in TBOOL})
    insist(clean_telemetry({"stage":"native","telemetry":t})==t);positive+=1
    for k,v in (("selectedIndex",69),("failurePhase","raw-path"),("exceptionClass","raw"),
                ("rawBytes",CAP+1),("crPresent",1),("treeMatchCount",3),("dependencyOrdinal",8192),
                ("nativeCleanOwnedReleaseTelemetry",{**t,"directOwnedWaitKnown":False}),
                ("holdCode","/raw/path")):
        q2={**q,k:v};insist(projected(q2) is None and reducer([q2],ROLE,INDEX)==[]);negative+=1
    insist(reducer([q,q],ROLE,INDEX)==[] and reducer([q],"other",INDEX)==[] and reducer([q],ROLE,69)==[]);negative+=3
    print(json.dumps({"stage":"role70-source-only-selftest","positive":positive,"negative":negative,
          "actualCompilerStarts":0,"actualDownloads":0,"actualLinks":0,"actualGuestStarts":0},sort_keys=True))
def main():
    insist(len(sys.argv)>=2)
    stage=sys.argv[1]
    if stage=="selftest":
        insist(len(sys.argv)==2);V.selftest();tests();return
    if stage=="prepare":
        insist(len(sys.argv)==3);V.prepare(Path(sys.argv[2]));return
    if stage=="diagnostic":
        insist(len(sys.argv)==3);diagnostic(Path(sys.argv[2]));return
    insist(stage=="unit" and len(sys.argv)==6 and sys.argv[4]==str(INDEX) and
           len(sys.argv[3])==64 and all(c in "0123456789abcdef" for c in sys.argv[3]))
    one_unit(Path(sys.argv[2]),sys.argv[3],INDEX,sys.argv[5])
if __name__=="__main__":
    try:main()
    except V.Hold as e:
        print(json.dumps({"status":"HOLD","code":e.args[0] if len(e.args)==1 and e.args[0] in V.CODES else "unexpected"}))
        sys.exit(2)
    except Exception as e:
        B=V.LAST_BASE
        if B is not None and isinstance(e,B.Hold):
            print(json.dumps({"status":"HOLD","code":B.safe_hold_code(e),
                              "originalFailure":B.ORIGINAL_FAILURE,"secondaryFailure":B.SECONDARY_FAILURE},sort_keys=True))
        else:print(json.dumps({"status":"HOLD","code":"unexpected"}))
        sys.exit(2)
