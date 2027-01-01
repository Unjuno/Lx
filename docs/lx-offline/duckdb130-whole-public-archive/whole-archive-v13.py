#!/usr/bin/env python3
"""Complete exact public V9 roster, using the V12.1 proved dependency method."""
import contextlib, hashlib, io, json, os, re, stat, sys, types
from pathlib import Path

HERE=Path(__file__).resolve().parent
DONOR=HERE/"role70-alias-proof.py"
DONOR_BYTES=29378
DONOR_SHA="0730ccef2556584a1e5762ce4d840b28a9543036f4cf04c780aa1dd009efddd9"
DONOR_GIT="956a6a9009bc0385953b91f61906dcd9eed52e09"
def ident(s):
    return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,
            s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def exact_donor():
    before=DONOR.lstat()
    if not stat.S_ISREG(before.st_mode) or before.st_size!=DONOR_BYTES:raise RuntimeError("pinned-public-source")
    fd=os.open(DONOR,os.O_RDONLY|os.O_NOFOLLOW)
    try:
        if ident(os.fstat(fd))!=ident(before):raise RuntimeError("pinned-public-source")
        with os.fdopen(fd,"rb",closefd=False) as f:raw=f.read(DONOR_BYTES+1)
        if ident(os.fstat(fd))!=ident(before) or ident(DONOR.lstat())!=ident(before):raise RuntimeError("pinned-public-source")
    finally:os.close(fd)
    if (len(raw)!=DONOR_BYTES or hashlib.sha256(raw).hexdigest()!=DONOR_SHA or
        hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!=DONOR_GIT):
        raise RuntimeError("pinned-public-source")
    m=types.ModuleType("lx_v12_1_exact");m.__file__=str(DONOR);sys.modules[m.__name__]=m
    exec(compile(raw,str(DONOR),"exec"),m.__dict__);return m
try:A=exact_donor()
except Exception:
    print(json.dumps({"status":"HOLD","code":"pinned-public-source"}),flush=True)
    raise SystemExit(2)
Q=A.Q;D=A.D;V=A.V
ORIG_STAGE=V.run_stage
ORIG_REDUCER=V.bounded_failure_rows
ORIG_UNIT=V.unit
ORIG_BATCH=V.batch
def insist(x):V.need(x,"role")
def selected_role(P,index):
    insist(type(index) is int and 0<=index<=354 and type(P["native"]) is list and
           len(P["native"])==len(set(P["native"]))==354)
    n=P["native"][index] if index<354 else "public_link_root.c"
    insist(V.public_role_path(n)==n and (index==354)==(n=="public_link_root.c"))
    return n
def valid_bound_role(role,index):
    return (type(index) is int and 0<=index<=354 and V.public_role_path(role)==role and
            (index==354)==(role=="public_link_root.c"))
@contextlib.contextmanager
def bound_role(role,index):
    insist(valid_bound_role(role,index))
    previous=(A.ROLE,A.INDEX)
    A.ROLE,A.INDEX=role,index
    try:yield
    finally:A.ROLE,A.INDEX=previous

def qualified_deps(root,P,index,raw):
    # Bind only to the actual authenticated V9 plan row used by V9.unit.
    # All original V12.1 syntax, canonical route, dual retained alias,
    # per-route identity, bounded counts, and failure projection are reused
    # directly; no generic parser copy or alternate source/provider.
    role=selected_role(P,index)
    with bound_role(role,index):
        result=A.observed_deps(root,P,index,raw)
        V.need(A.valid_pairs(result),"dep")
        return result

def reducer(records,role,index):
    if role is None:
        # Archive/link never own a dependency parser. Reject an injected
        # dependency diagnostic rather than forwarding untrusted fields.
        return ORIG_REDUCER([x for x in records if x.get("stage")!=A.STAGE],role,index)
    with bound_role(role,index):
        return A.reducer(records,role,index)

def checked_stage(root,argv,label,seconds,begin,groupcap,role=None,index=None):
    if role is not None:
        insist(valid_bound_role(role,index) and label in (f"{index:04d}-metadata",f"{index:04d}-native"))
    # Exact original controller, deadlines, inventory, guard, log reduction,
    # process ownership and direct release. Only post-return admission added.
    r=ORIG_STAGE(root,argv,label,seconds,begin,groupcap,role,index)
    if role is not None and label==f"{index:04d}-native":
        V.need(r["stage"]=="native" and type(r["index"]) is int and r["index"]==index and
               A.valid_object_pin(r["object"]) and A.valid_pairs(r["dependencies"]) and
               D.clean_telemetry({"stage":"native","telemetry":r["telemetry"]}) is not None,"role")
    return r

def one_unit(root,d,index,which):
    insist(type(index) is int and 0<=index<=354 and which in ("probe","compile"))
    # The original V9 unit performs exactly one pinned plan load. Add the
    # exact role binding at that load, not a second plan/material read.
    original_load=V.load_plan;original_deps=V.deps
    def load_selected(r,expected=None):
        P,h=original_load(r,expected);selected_role(P,index);return P,h
    V.load_plan=load_selected
    if which=="compile":V.deps=qualified_deps
    try:ORIG_UNIT(root,d,index,which)
    finally:V.load_plan=original_load;V.deps=original_deps

def batch(root):
    # The original V9 batch's only dynamic __file__ read is the selected
    # controller script path, now pointing at this exact adapter. REPO/HERE,
    # stock source/tool pins, and all original batch/actor functions remain
    # the exact immutable V9 definitions.
    original_file,original_stage,original_reducer=V.__file__,V.run_stage,V.bounded_failure_rows
    V.__file__=str(Path(__file__).resolve())
    V.run_stage=checked_stage;V.bounded_failure_rows=reducer
    try:ORIG_BATCH(root)
    finally:
        V.__file__=original_file;V.run_stage=original_stage;V.bounded_failure_rows=original_reducer

def tests():
    import tempfile
    from unittest.mock import patch
    from types import SimpleNamespace
    positive=negative=0
    with tempfile.TemporaryDirectory(prefix="lx-v13-pure-") as td:
        root=Path(td);build=root/"build";sdk=root/"sdk"/"sdk"
        (build/"duckdb_build"/"d").mkdir(parents=True);sdk.mkdir(parents=True)
        native=[f"duckdb_build/u{i}.cpp" for i in range(354)]
        native[70]="duckdb_build/third_party/brotli/common/shared_dictionary.cpp"
        P={"native":native,"sdkRoot":"sdk","buildRows":{},"sdkRows":{}}
        x=build/"duckdb_build"/"x.h";x.write_bytes(b"x");y=sdk/"y.h";y.write_bytes(b"y")
        def add(p,t,rows):
            raw=p.read_bytes();rows[str(p.relative_to(t))]={"stat":V.regular(p),"pin":[len(raw),hashlib.sha256(raw).hexdigest()]}
        add(x,build,P["buildRows"]);add(y,sdk,P["sdkRows"])
        initial=(A.ROLE,A.INDEX)
        for i in (0,70,353,354):
            n,src,rr,obj,dep=V.role_paths(root,P,i)
            src.parent.mkdir(parents=True,exist_ok=True);src.write_bytes(b"source");add(src,build,P["buildRows"])
            alias=str(build/"duckdb_build")+"/d/../x.h"
            raw=(str(obj)+": "+str(src)+" "+alias+" "+str(x)+" "+str(y)).encode()
            result=qualified_deps(root,P,i,raw)
            insist(A.valid_pairs(result) and result["total"]==4 and result["canonicalUniqueCount"]==3 and
                   result["verifiedSameProviderAliasCount"]==1 and result["verifiedSameProviderAliasPairs"][0]["bothRoutesHeldThroughFinalRejoin"]
                   and (A.ROLE,A.INDEX)==initial)
            positive+=1
        for i in (True,-1,355):
            try:selected_role(P,i)
            except V.Hold:negative+=1
            else:raise V.Hold("role")
        for changed in ({"native":native[:-1]},{"native":[native[0]]*354},{"native":[ "public_link_root.c",*native[1:]]}):
            try:selected_role({**P,**changed},0)
            except V.Hold:negative+=1
            else:raise V.Hold("role")
        n,src,rr,obj,dep=V.role_paths(root,P,0)
        raw=(str(obj)+": "+str(src)+" "+str(src)).encode();buf=io.StringIO()
        with contextlib.redirect_stdout(buf):
            try:qualified_deps(root,P,0,raw)
            except V.Hold:negative+=1
            else:raise V.Hold("role")
        h=json.loads(buf.getvalue());insist(h["selectedIndex"]==0 and reducer([h],n,0)==[h]
             and reducer([h],native[1],1)==[] and reducer([h],None,None)==[] and
             td not in buf.getvalue() and (A.ROLE,A.INDEX)==initial);positive+=1
    # Exact original full-batch control flow, with every controller, filesystem
    # write, resource policy/limit and process replaced by a tiny mock.
    native=[f"duckdb_build/u{i}.cpp" for i in range(354)]
    native[70]="duckdb_build/third_party/brotli/common/shared_dictionary.cpp"
    P={"native":native};calls=[];failure_at=None
    clean={k:1 for k in D.TNUM}
    clean.update(rc=0,**{k:True for k in D.TBOOL},sampledOwnedInventoryThroughRunOnce={})
    clean.update(initialAvailable=10,maxDecline=1,postAvailable=9)
    deps={"total":1,"rawUniqueCount":1,"publicBuild":1,"sdk":0,"exactPrehashedManifestStatRejoin":True,
          "canonicalUniqueCount":1,"exactNonnormalizedPathCorrections":0,"descriptorSteps":0,"maxDescriptorFDs":0,
          "verifiedSameProviderAliasCount":0,"aliasPriorRouteRejoins":0,"verifiedSameProviderAliasPairs":[]}
    obj={"bytes":9,"sha256":"a"*64}
    def fake_stage(root,argv,label,seconds,begin,groupcap,role=None,index=None):
        insist(argv[:2]==[sys.executable,"-IB"] and argv[2]==str(Path(__file__).resolve()) and seconds==150)
        calls.append((label,role,index))
        if role is not None:
            insist(role==selected_role(P,index))
            if label.endswith("-metadata"):
                return {"stage":"metadata","index":index,"nativeStarts":0,"telemetry":{"rc":0}}
            return {"stage":"native","index":index,"object":obj,"telemetry":clean,
                    "dependencies":({**deps,"rawUniqueCount":0} if failure_at==index else deps),
                    "sampledGlobalInventory":{}}
        if label=="archive":return {"stage":"archive","archive":{"memberCount":354,"indexCount":1,"sha256":"b"*64}}
        if label=="link-metadata":return {"stage":"link-metadata","telemetry":{"rc":0}}
        insist(label=="strict-link");return {"stage":"strict-link","telemetry":{"rc":0}}
    base=SimpleNamespace(guard=lambda *a:None,install_policy=lambda *a:None)
    def run_mock(expected_h):
        nonlocal positive,negative
        buf=io.StringIO();calls.clear();initial=(V.__file__,V.run_stage,V.bounded_failure_rows)
        with patch.object(sys.modules[__name__],"ORIG_STAGE",side_effect=fake_stage),              patch.object(V,"load_plan",return_value=(P,"c"*64)),patch.object(V,"base",return_value=base),              patch.object(V,"aggregate",return_value=1),patch.object(Path,"mkdir",return_value=None),              patch("resource.setrlimit"),patch("signal.signal"),contextlib.redirect_stdout(buf):
            try:batch(Path("/synthetic"))
            except V.Hold:
                insist(expected_h);negative+=1
            else:insist(not expected_h);positive+=1
        insist((V.__file__,V.run_stage,V.bounded_failure_rows)==initial)
        out=[json.loads(x) for x in buf.getvalue().splitlines()]
        return out
    out=run_mock(False)
    insist(len(calls)==713 and [x[0] for x in calls[:710]]==[f"{i:04d}-{kind}" for i in range(355) for kind in ("metadata","native")]
           and [x[0] for x in calls[710:]]==["archive","link-metadata","strict-link"] and
           [x["index"] for x in out if x["stage"]=="unit-complete"]==list(range(355)) and
           out[-1]["stockNativeRoles"]==354 and out[-1]["acceptedNativeStarts"]==355 and
           out[-1]["stockMetadataStarts"]==356 and out[-1]["completeStrictNativeLink"] is True);positive+=1
    failure_at=1;out=run_mock(True)
    insist([x[0] for x in calls]==["0000-metadata","0000-native","0001-metadata","0001-native"] and
           [x["index"] for x in out if x["stage"]=="unit-complete"]==[0]);positive+=1
    print(json.dumps({"stage":"whole-archive-v13-source-only-selftest","positive":positive,"negative":negative,
          "syntheticWholeRosterControllerCalls":713,"syntheticFirstHControllerCalls":4,
          "actualCompilerStarts":0,"actualDownloads":0,"actualArchiveStarts":0,"actualLinks":0,"actualGuestStarts":0},sort_keys=True))

def main():
    V.need(len(sys.argv)>=2,"root");stage=sys.argv[1]
    if stage=="selftest":
        V.need(len(sys.argv)==2,"root");V.selftest();D.tests();Q.tests();A.tests();tests();return
    V.need(len(sys.argv)>=3,"root");root=Path(sys.argv[2])
    if stage=="prepare":
        V.need(len(sys.argv)==3,"root");V.prepare(root)
    elif stage=="batch":
        V.need(len(sys.argv)==3,"root");batch(root)
    elif stage=="unit":
        V.need(len(sys.argv)==6 and re.fullmatch(r"[0-9a-f]{64}",sys.argv[3]) is not None and
               re.fullmatch(r"[0-9]{1,4}",sys.argv[4]) is not None,"role")
        one_unit(root,sys.argv[3],int(sys.argv[4]),sys.argv[5])
    elif stage=="archive":
        V.need(len(sys.argv)==4 and re.fullmatch(r"[0-9a-f]{64}",sys.argv[3]) is not None,"role");V.archive_actor(root,sys.argv[3])
    elif stage in ("link-probe","link"):
        V.need(len(sys.argv)==6 and all(re.fullmatch(r"[0-9a-f]{64}",x) is not None for x in sys.argv[3:]),"role")
        {"link-probe":V.link_probe,"link":V.link_actor}[stage](root,*sys.argv[3:])
    else:raise V.Hold("root")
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
