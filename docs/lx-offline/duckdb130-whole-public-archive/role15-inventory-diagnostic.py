#!/usr/bin/env python3
"""One exact public role15 snapshot-H diagnostic; no guard changes."""
import contextlib, hashlib, io, json, os, resource, signal, stat, sys, time, types
from pathlib import Path

HERE=Path(__file__).resolve().parent
DONOR=HERE/"whole-archive-v13.py"
DONOR_BYTES=13458
DONOR_SHA="3941c51bbbe46a0bcecd3c3f85a642c2a9fe21a267d6499176bdb29ba69df350"
DONOR_GIT="1a7c3b15785ef2cf6f6b61b98b7aaae47794fca2"
INDEX=15
ROLE="duckdb_build/extension/icu/icu_extension.cpp"
STAGE="inventory-unstable-role15-diagnostic"
BRANCHES={"same-listing-changed-generation":138,"second-pass-unstable-or-pending":249,
          "defensive-exhaustion":251,"unknown":None}
NUMBERS=("snapshotPass","directoryDepth","beforeCount","afterCount","changedEntryCount",
         "observedCount","seenHintCount","directoryCount","entryCount","curPendingCount","inventoryPendingCount",
         "completeSnapshots","boundedReenumerations","maxRetainedFDs","currentRetainedFDs",
         "maxAccountedBytes","roleCapBytes","roleMaxFiles","snapshotPassLimit","boundedRemainingDeadlineNs")
BOOLS=("sameListing","sameGeneration","directoryIdentityEqual","mtimeChanged","ctimeChanged","nlinkChanged",
       "unstable","observedCapBreachSticky","roleLimits","deadlineAlreadyElapsed")
DIR_CLASSES=("root","out","tmp","other","none")
LAST=None;CAPTURES=0
def ident(s):
    return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def load_exact():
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
    m=types.ModuleType("lx_v13_exact");m.__file__=str(DONOR);sys.modules[m.__name__]=m
    exec(compile(raw,str(DONOR),"exec"),m.__dict__);return m
try:G=load_exact()
except Exception:
    print(json.dumps({"status":"HOLD","code":"pinned-public-source"}),flush=True)
    raise SystemExit(2)
V=G.V;A=G.A;D=G.D
def insist(x):V.need(x,"role")
def selected(P):
    insist(G.selected_role(P,INDEX)==ROLE)
def empty_row():
    return {"stage":STAGE,"status":"HOLD","selectedIndex":INDEX,"predicate":"unknown","sourceLine":None,
            "directoryClass":"none",**{k:None for k in (*NUMBERS,*BOOLS)}}
def diagnostic_frame(e,I):
    t=e.__traceback__;matched=[]
    codes={I.OwnedInventory.classify_changes.__code__:"classify",I.OwnedInventory._snapshot.__code__:"snapshot"}
    # No traceback strings, arbitrary class names, raw dir names, inodes,
    # filesystem paths, env, or compiler output are projected.
    for _ in range(64):
        if t is None:break
        kind=codes.get(t.tb_frame.f_code)
        if kind:matched.append((kind,t.tb_lineno,dict(t.tb_frame.f_locals)))
        t=t.tb_next
    if t is not None or len({x[0] for x in matched})!=len(matched):return [],None
    return matched,next((x[2] for x in matched if x[0]=="snapshot"),None)
def capture(e,I,inv,deadline):
    q=empty_row()
    try:
        frames,snapshot=diagnostic_frame(e,I)
        match=next((x for x in frames if x[0]=="classify" and x[1]==138),None)
        if match is not None:
            f=match[2];old=f["old_gen"];new=f["new_gen"];before=f["before"];after=f["after"];path=f["path"]
            q.update(predicate="same-listing-changed-generation",sourceLine=138,
                directoryClass=("root" if not path else path[0] if path[0] in ("out","tmp") else "other"),
                directoryDepth=len(path),beforeCount=len(before),afterCount=len(after),
                changedEntryCount=sum(before.get(k)!=after.get(k) for k in set(before)|set(after)),
                sameListing=before==after,sameGeneration=old==new,
                directoryIdentityEqual=old[0]==new[0],mtimeChanged=old[1]!=new[1],
                ctimeChanged=old[2]!=new[2],nlinkChanged=old[3]!=new[3])
        else:
            x=next((x for x in frames if x[0]=="snapshot" and x[1] in (249,251)),None)
            if x is not None:q.update(predicate="second-pass-unstable-or-pending" if x[1]==249 else "defensive-exhaustion",sourceLine=x[1])
        if type(snapshot) is dict:
            cur=snapshot.get("cur")
            q["snapshotPass"]=snapshot.get("attempt")
            if type(cur) is dict:
                q.update(observedCount=len(cur["observed"]),seenHintCount=len(cur["seen_hints"]),
                    directoryCount=len(cur["dirs"]),entryCount=cur["entries"],curPendingCount=len(cur["pending"]),
                    unstable=cur["unstable"])
        q.update(inventoryPendingCount=len(inv.pending),completeSnapshots=inv.snapshots,boundedReenumerations=inv.rejoined,
            maxRetainedFDs=inv.max_handles,currentRetainedFDs=len(inv.handles),maxAccountedBytes=inv.max_accounted,
            roleCapBytes=inv.cap,roleMaxFiles=inv.maxfiles,snapshotPassLimit=2,
            observedCapBreachSticky=inv.cap_breached,roleLimits=inv.role_limits)
        now=time.monotonic_ns()
        q.update(deadlineAlreadyElapsed=now>deadline,boundedRemainingDeadlineNs=max(0,min(100000000,deadline-now)))
    except Exception:
        # Never replace the original guard H with a diagnostic failure.
        return empty_row()
    return q
def projection(x):
    fields={"stage","status","selectedIndex","predicate","sourceLine","directoryClass","captureCount",*NUMBERS,*BOOLS}
    if type(x) is not dict or set(x)!=fields:return None
    if not (x["stage"]==STAGE and x["status"]=="HOLD" and type(x["selectedIndex"]) is int and x["selectedIndex"]==INDEX
            and x["predicate"] in BRANCHES and x["sourceLine"]==BRANCHES[x["predicate"]] and
            x["directoryClass"] in DIR_CLASSES and type(x["captureCount"]) is int and 1<=x["captureCount"]<=10000):return None
    if not all(x[k] is None or type(x[k]) is int and 0<=x[k]<2**63 for k in NUMBERS):return None
    if not all(x[k] is None or type(x[k]) is bool for k in BOOLS):return None
    for k,limit in {"snapshotPass":1,"directoryDepth":16,"beforeCount":280,"afterCount":280,
        "changedEntryCount":560,"observedCount":10000,"seenHintCount":10000,"directoryCount":129,
        "entryCount":280,"curPendingCount":10000,"inventoryPendingCount":10000,"completeSnapshots":10000,
        "boundedReenumerations":10000,"maxRetainedFDs":152,"currentRetainedFDs":152,
        "maxAccountedBytes":32*V.M,"boundedRemainingDeadlineNs":100000000}.items():
        if x[k] is not None and x[k]>limit:return None
    if x["roleCapBytes"] not in (None,V.UNIT_CAP) or x["roleMaxFiles"] not in (None,152) or x["snapshotPassLimit"] not in (None,2):return None
    if x["predicate"]=="same-listing-changed-generation":
        if not (x["sameListing"] is True and x["sameGeneration"] is False and x["changedEntryCount"]==0):return None
    if x["predicate"]=="second-pass-unstable-or-pending":
        if not (x["snapshotPass"]==1 and (x["unstable"] is True or type(x["curPendingCount"]) is int and x["curPendingCount"]>0)):return None
    return {k:x[k] for k in sorted(fields)}
def instrument(I):
    original=I.OwnedInventory.snapshot
    def observed(inv,deadline):
        global LAST,CAPTURES
        try:return original(inv,deadline)
        except I.InventoryHold as e:
            if inv.role_limits is True and type(e) is I.InventoryHold and e.args==("inventory-unstable",):
                CAPTURES+=1
                if LAST is None:
                    try:LAST=capture(e,I,inv,deadline)
                    except Exception:LAST=empty_row()
            raise
    I.OwnedInventory.snapshot=observed
    def restore():I.OwnedInventory.snapshot=original
    return restore
def one_unit(root,d,index,which):
    global LAST,CAPTURES
    insist(index==INDEX)
    original_load=V.load_plan;original_inventory=V.inventory_module
    restores=[];LAST=None;CAPTURES=0
    def load_selected(r,expected=None):
        P,h=original_load(r,expected);selected(P);return P,h
    def inventory():
        I=original_inventory()
        if not restores:restores.append(instrument(I))
        return I
    V.load_plan=load_selected
    if which=="compile":V.inventory_module=inventory
    try:G.one_unit(root,d,index,which)
    except Exception:
        # Emission is only after the exact original actor has performed its
        # normal failure path and cleanup (not inside the live sample).
        if LAST is not None:
            try:
                row=projection({**LAST,"captureCount":CAPTURES})
                if row is not None:print(json.dumps(row,sort_keys=True),flush=True)
            except Exception:pass
        raise
    finally:
        V.load_plan=original_load;V.inventory_module=original_inventory
        for restore in restores:restore()
def reducer(records,role,index):
    rows=[x for x in records if x.get("stage")==STAGE]
    safe=G.reducer([x for x in records if x.get("stage")!=STAGE],role,index)
    if role==ROLE and index==INDEX and len(rows)==1:
        try:
            r=projection(rows[0])
            if r is not None:safe.append(r)
        except Exception:pass
    return safe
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
    m=G.checked_stage(root,cmd+["unit",str(root),d,str(INDEX),"probe"],f"{INDEX:04d}-metadata",150,begin,V.UNIT_CAP,n,INDEX)
    V.need(m["stage"]=="metadata" and m["index"]==INDEX and m["nativeStarts"]==0 and m["telemetry"]["rc"]==0,"metadata")
    print(json.dumps({"stage":"role15-metadata-complete","selectedIndex":INDEX,
                      "metadataStarts":1,"nativeStarts":0,"argc":m["argc"]},sort_keys=True),flush=True)
    r=G.checked_stage(root,cmd+["unit",str(root),d,str(INDEX),"compile"],f"{INDEX:04d}-native",150,begin,V.UNIT_CAP,n,INDEX)
    V.need(r["stage"]=="native" and r["index"]==INDEX and r["telemetry"]["rc"]==0 and r["telemetry"]["starts"]==1,"role")
    t=D.clean_telemetry({"stage":"native","telemetry":r["telemetry"]})
    insist(t is not None and A.valid_pairs(r["dependencies"]) and A.valid_object_pin(r["object"]))
    print(json.dumps({"stage":"role15-inventory-diagnostic-complete","selectedIndex":INDEX,
        "metadataStarts":1,"nativeStarts":1,"unstablePredicateNotObserved":True,
        "object":r["object"],"dependencyCounts":r["dependencies"],"nativeCleanOwnedReleaseTelemetry":t,
        "prefixCompileStarts":0,"archiveStarts":0,"linkStarts":0,"guestStarts":0},sort_keys=True),flush=True)
def tests():
    global LAST,CAPTURES
    import tempfile
    from unittest.mock import patch
    I=V.inventory_module();positive=negative=0
    # Real descriptor/rename/utime fixtures, deterministic synthetic clock
    # for predicate-only tests; production deadlines and monitor unchanged.
    with tempfile.TemporaryDirectory(prefix="lx-role15-diag-pure-") as td, patch("time.monotonic_ns",return_value=100):
        top=Path(td)
        def role(n):
            root=top/n;root.mkdir();(root/"out").mkdir();(root/"tmp").mkdir()
            return I.OwnedInventory(root,{"out":"flat","tmp":"tree"},("argv.json",),(),V.UNIT_CAP,152,((),),
                file_cap=16*V.M,log_cap=16*V.M,role_limits=True)
        def deadline():return time.monotonic_ns()+100000000
        def bad(inv,expected):
            nonlocal negative
            try:inv.snapshot(deadline())
            except I.InventoryHold as e:insist(e.args==("inventory-unstable",))
            else:raise V.Hold("role")
            q=projection({**LAST,"captureCount":CAPTURES})
            insist(q is not None and q["predicate"]==expected and td not in json.dumps(q) and
                   reducer([q],ROLE,INDEX)==[q] and reducer([q],ROLE,14)==[])
            negative+=1;return q
        restore=instrument(I)
        try:
            with role("generation") as inv:
                (inv.root/"out"/"a.o").write_bytes(b"x");LAST=None;CAPTURES=0
                insist(inv.snapshot(deadline())==1 and LAST is None);positive+=1
                out=inv.root/"out";outid=I.directory_id(out.stat());raw_listing=inv.listing;hits=[]
                def change(fd,d):
                    v=raw_listing(fd,d)
                    if I.directory_id(os.fstat(fd))==outid:
                        hits.append(1)
                        if len(hits)==2:
                            s=out.stat();os.utime(out,ns=(s.st_atime_ns,s.st_mtime_ns+10000000))
                    return v
                with patch.object(inv,"listing",side_effect=change):
                    q=bad(inv,"same-listing-changed-generation")
                insist(q["sourceLine"]==138 and q["sameListing"] and not q["sameGeneration"] and q["mtimeChanged"]);positive+=1
            with role("repeat") as inv:
                (inv.root/"out"/"a.o").write_bytes(b"ab");LAST=None;CAPTURES=0
                insist(inv.snapshot(deadline())==2)
                raw_open=os.open;seen=[]
                def twice(n,flags,*args,**kw):
                    if n in ("a.o","b.o") and flags&os.O_PATH:
                        dest="b.o" if n=="a.o" else "c.o";seen.append(n)
                        os.rename(n,dest,src_dir_fd=kw["dir_fd"],dst_dir_fd=kw["dir_fd"])
                    return raw_open(n,flags,*args,**kw)
                with patch("os.open",side_effect=twice):q=bad(inv,"second-pass-unstable-or-pending")
                insist(seen==["a.o","b.o"] and q["snapshotPass"]==1 and q["sourceLine"]==249 and q["unstable"]);positive+=1
            for k,v in (("selectedIndex",14),("predicate","unknown"),("sourceLine",138),("raw",td),
                        ("directoryClass",td),("captureCount",0),("boundedRemainingDeadlineNs",100000001),
                        ("entryCount",281),("snapshotPass",2),("unstable",1)):
                insist(projection({**q,k:v}) is None and reducer([{**q,k:v}],ROLE,INDEX)==[]);negative+=1
            with role("fixed") as inv:
                p=inv.root/"argv.json";p.write_bytes(b"x");LAST=None;CAPTURES=0
                insist(inv.snapshot(deadline())==1);p.unlink()
                try:inv.snapshot(deadline())
                except I.InventoryHold as e:insist(e.args==("inventory-fixed-change",) and LAST is None);negative+=1
                else:raise V.Hold("role")
            # A diagnostic exception cannot replace the exact original H.
            with role("capture-fail") as inv:
                LAST=None;CAPTURES=0;e=I.InventoryHold("inventory-unstable")
                with patch.object(inv,"_snapshot",side_effect=e),patch.object(sys.modules[__name__],"capture",side_effect=RuntimeError("fixed")):
                    try:inv.snapshot(deadline())
                    except I.InventoryHold as original:insist(original is e and LAST["predicate"]=="unknown");negative+=1
                    else:raise V.Hold("role")
        finally:restore()
    print(json.dumps({"stage":"role15-inventory-diagnostic-source-only-selftest","positive":positive,"negative":negative,
          "actualCompilerStarts":0,"actualDownloads":0,"actualArchiveStarts":0,"actualLinks":0,"actualGuestStarts":0},sort_keys=True))
def main():
    insist(len(sys.argv)>=2);stage=sys.argv[1]
    if stage=="selftest":
        insist(len(sys.argv)==2);V.selftest();D.tests();G.Q.tests();A.tests();G.tests();tests();return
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
