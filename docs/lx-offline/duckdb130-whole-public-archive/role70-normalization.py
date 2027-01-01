#!/usr/bin/env python3
"""One role70 candidate: prove a nonnormalized emitted path, not a stub."""
import contextlib, hashlib, io, json, os, resource, shlex, signal, stat, sys, types
from pathlib import Path, PurePosixPath

HERE=Path(__file__).resolve().parent
DONOR=HERE/"role70-diagnostic.py"
DONOR_BYTES=15843
DONOR_SHA="6d49914adf5f50b79c875bf2afbcd3c8893239d8005eb4df6231563a75f8fc5b"
DONOR_GIT="13003d84974bbeb6287ba3d86263a06d9a8cbbbc"
INDEX=70
ROLE="duckdb_build/third_party/brotli/common/shared_dictionary.cpp"
MAX_PATH_BYTES=4096
MAX_COMPONENTS=128
MAX_HELD_FDS=130
MAX_TOTAL_STEPS=32768
STAGE="dependency-normalization-H"
PHASES=frozenset(("role","syntax","lhs","rhs","absolute","anchor","normalized-rejoin",
    "route-bound","route-root","route-component","route-parent","route-leaf",
    "route-identity","route-canonical","route-manifest","canonical-duplicate","unknown"))
COUNT_FIELDS=("rawBytes","rhsCount","distinctRhsCount","dependencyOrdinal","anchorCount",
              "normalizedCorrections","descriptorSteps","maxDescriptorFDs","canonicalUniqueCount")
BOOL_FIELDS=("sourcePresent","pathAbsolute","pathNormalized")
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
    m=types.ModuleType("lx_v10_exact");m.__file__=str(DONOR);sys.modules[m.__name__]=m
    exec(compile(raw,str(DONOR),"exec"),m.__dict__);return m
try:D=exact_donor()
except Exception:
    print(json.dumps({"status":"HOLD","code":"pinned-public-source"}),flush=True)
    raise SystemExit(2)
V=D.V
def need(x):V.need(x,"dep")
def fresh_context():
    return {"failurePhase":"unknown",**{k:None for k in (*COUNT_FIELDS,*BOOL_FIELDS)},
            "normalizedCorrections":0,"descriptorSteps":0,"maxDescriptorFDs":0,"canonicalUniqueCount":0}
def stage(c,p):
    need(p in PHASES);c["failurePhase"]=p
def descriptor_walk(name,p,tree,rows,c):
    # Only the new, nonnormalized branch enters this function. Every visited
    # directory (including those later popped by ..) remains pinned until the
    # raw-resolution / manifest / final path and fd rejoin succeeds.
    stage(c,"route-bound")
    need(type(name) is str and len(name.encode("utf8"))<=MAX_PATH_BYTES and p.anchor=="/"
         and p.is_absolute() and p.is_relative_to(tree))
    parts=p.relative_to(tree).parts
    need(0<len(parts)<=MAX_COMPONENTS and parts[-1]!=".." and tree.is_absolute()
         and c["descriptorSteps"]+len(parts)+1<=MAX_TOTAL_STEPS)
    dflags=os.O_PATH|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC
    fflags=os.O_PATH|os.O_NOFOLLOW|os.O_CLOEXEC
    with contextlib.ExitStack() as owned:
        held=[]
        def opening(n,flags,at,path,kind):
            need(len(held)<MAX_HELD_FDS and c["descriptorSteps"]<MAX_TOTAL_STEPS)
            fd=os.open(n,flags,dir_fd=at)
            owned.callback(os.close,fd)
            s=os.fstat(fd);actual=ident(s)
            need((stat.S_ISDIR(s.st_mode) if kind=="dir" else stat.S_ISREG(s.st_mode))
                 and s.st_nlink>=1 and ident(path.lstat())==actual)
            held.append((fd,path,actual))
            c["descriptorSteps"]+=1;c["maxDescriptorFDs"]=max(c["maxDescriptorFDs"],len(held))
            return fd,actual
        stage(c,"route-root")
        need(tree.resolve(strict=True)==tree)
        rootfd,rootident=opening(str(tree),dflags,None,tree,"dir")
        chain=[(rootfd,tree,rootident)]
        for comp in parts[:-1]:
            if comp=="..":
                stage(c,"route-parent")
                need(len(chain)>1)
                prev=chain[-2]
                fd,st=opening("..",dflags,chain[-1][0],prev[1],"dir")
                need(st==prev[2] and ident(os.fstat(prev[0]))==prev[2])
                chain.pop()
            else:
                stage(c,"route-component")
                need(comp not in ("",".","..") and "/" not in comp and "\0" not in comp)
                q=chain[-1][1]/comp
                fd,st=opening(comp,dflags,chain[-1][0],q,"dir")
                chain.append((fd,q,st))
        stage(c,"route-leaf")
        leaf=parts[-1];need(leaf not in ("",".","..") and "/" not in leaf and "\0" not in leaf)
        canonical=chain[-1][1]/leaf
        fd,leafident=opening(leaf,fflags,chain[-1][0],canonical,"file")
        # A newly admitted nonnormalized spelling may not hide a hardlink
        # alias. Normalized old-path admission keeps its original nlink rule.
        need(leafident[5]==1)
        stage(c,"route-canonical")
        normal=Path(os.path.normpath(name))
        need(normal==canonical and canonical.is_relative_to(tree)
             and p.resolve(strict=True)==canonical
             and ident(os.stat(name,follow_symlinks=False))==leafident
             and canonical.resolve(strict=True)==canonical)
        stage(c,"route-manifest")
        row=V.rejoin(canonical,tree,rows)
        need(tuple(row["stat"])==leafident)
        stage(c,"route-identity")
        need(tree.resolve(strict=True)==tree and p.resolve(strict=True)==canonical
             and ident(os.stat(name,follow_symlinks=False))==leafident
             and all(ident(os.fstat(f))==s==ident(q.lstat()) for f,q,s in held))
        return canonical

def qualified_deps(root,P,index,raw,c):
    stage(c,"role")
    n,source,rr,obj,dep=V.role_paths(root,P,index)
    need(index==INDEX and n==ROLE and type(raw) is bytes and len(raw)<=D.CAP)
    c["rawBytes"]=len(raw)
    stage(c,"syntax")
    s=raw.decode("utf8").replace("\\\n"," ")
    V.need("\r" not in s and "\0" not in s and s.count(":")==1,"dep")
    lhs,rhs=s.split(":",1)
    stage(c,"lhs")
    V.need(shlex.split(lhs)==[str(obj)],"dep")
    stage(c,"rhs")
    names=shlex.split(rhs)
    c.update(rhsCount=len(names),distinctRhsCount=len(set(names)),sourcePresent=str(source) in names)
    V.need(0<len(names)<=8192 and len(names)==len(set(names)) and str(source) in names,"dep")
    trees=[root/"build",root/"sdk"/P["sdkRoot"]];rows=[P["buildRows"],P["sdkRows"]]
    counts=[0,0];canonical_seen=set()
    for ordinal,name in enumerate(names):
        c.update(dependencyOrdinal=ordinal,anchorCount=None,pathAbsolute=None,pathNormalized=None)
        stage(c,"absolute")
        p=Path(name);absolute=p.is_absolute();normalized=p==Path(os.path.normpath(name))
        c.update(pathAbsolute=absolute,pathNormalized=normalized)
        V.need(absolute,"dep")
        stage(c,"anchor")
        m=[i for i,t in enumerate(trees) if p.is_relative_to(t)]
        c["anchorCount"]=len(m);V.need(len(m)==1,"dep");i=m[0]
        if normalized:
            # Original V9 acceptance (same lexical-root predicate and rejoin);
            # only collect the canonical destination for the shared alias gate.
            stage(c,"normalized-rejoin")
            row=V.rejoin(p,trees[i],rows[i])
            canonical=p.resolve(strict=True)
            V.need(canonical.is_relative_to(trees[i]) and V.regular(canonical)==row["stat"],"dep")
        else:
            canonical=descriptor_walk(name,p,trees[i],rows[i],c)
            c["normalizedCorrections"]+=1
        stage(c,"canonical-duplicate")
        V.need(canonical not in canonical_seen,"dep")
        canonical_seen.add(canonical);c["canonicalUniqueCount"]=len(canonical_seen)
        counts[i]+=1
    return {"total":len(names),"publicBuild":counts[0],"sdk":counts[1],
            "exactPrehashedManifestStatRejoin":True,
            "canonicalUniqueCount":len(canonical_seen),
            "exactNonnormalizedPathCorrections":c["normalizedCorrections"],
            "descriptorSteps":c["descriptorSteps"],"maxDescriptorFDs":c["maxDescriptorFDs"]}

def fixed_row(e,c):
    t=D.clean_telemetry(getattr(V.LAST_BASE,"LAST_CHILD_SUMMARY",None))
    return {"stage":STAGE,"status":"HOLD","selectedIndex":INDEX,
            "exceptionClass":D.class_code(e),"holdCode":e.args[0] if type(e) is V.Hold and len(e.args)==1 and e.args[0] in D.HOLD_CODES else None,
            "nativeCleanOwnedReleaseTelemetry":t,**c}
def projection(x):
    fields={"stage","status","selectedIndex","exceptionClass","holdCode","nativeCleanOwnedReleaseTelemetry",
            "failurePhase",*COUNT_FIELDS,*BOOL_FIELDS}
    if type(x) is not dict or set(x)!=fields:return None
    if not (x["stage"]==STAGE and x["status"]=="HOLD" and
            type(x["selectedIndex"]) is int and x["selectedIndex"]==INDEX and
            x["failurePhase"] in PHASES and x["exceptionClass"] in D.CLASS_CODES and
            x["holdCode"] in (*D.HOLD_CODES,None) and D.valid_telemetry(x["nativeCleanOwnedReleaseTelemetry"])):return None
    if not all(x[k] is None or type(x[k]) is int and 0<=x[k]<=D.CAP for k in COUNT_FIELDS):return None
    if not all(x[k] is None or type(x[k]) is bool for k in BOOL_FIELDS):return None
    if (x["descriptorSteps"] is None or not 0<=x["descriptorSteps"]<=MAX_TOTAL_STEPS or
        x["maxDescriptorFDs"] is None or not 0<=x["maxDescriptorFDs"]<=MAX_HELD_FDS or
        x["normalizedCorrections"] is None or not 0<=x["normalizedCorrections"]<=8192 or
        x["canonicalUniqueCount"] is None or not 0<=x["canonicalUniqueCount"]<=8192 or
        x["dependencyOrdinal"] is not None and not 0<=x["dependencyOrdinal"]<8192 or
        x["anchorCount"] is not None and not 0<=x["anchorCount"]<=2):return None
    return {k:x[k] for k in sorted(fields)}
def observed_deps(root,P,index,raw):
    c=fresh_context()
    try:return qualified_deps(root,P,index,raw,c)
    except Exception as e:
        try:
            x=projection(fixed_row(e,c))
            if x is not None:print(json.dumps(x,sort_keys=True),flush=True)
        except Exception:pass
        raise
def reducer(records,role,index):
    diagnostic=[x for x in records if x.get("stage")==STAGE]
    safe=D.reducer([x for x in records if x.get("stage")!=STAGE],role,index)
    if role==ROLE and index==INDEX and len(diagnostic)==1:
        try:
            row=projection(diagnostic[0])
            if row is not None:safe.append(row)
        except Exception:pass
    return safe
def one_unit(root,d,index,which):
    D.observed_deps=observed_deps
    D.one_unit(root,d,index,which)
def diagnostic(root):
    P,d=V.load_plan(root);D.selected(P)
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
    t=D.clean_telemetry({"stage":"native","telemetry":r["telemetry"]});depcounts=r["dependencies"]
    D.insist(t is not None and depcounts["total"]==depcounts["canonicalUniqueCount"] and
             depcounts["exactPrehashedManifestStatRejoin"] is True)
    print(json.dumps({"stage":"role70-normalization-complete","selectedIndex":INDEX,
        "metadataStarts":1,"nativeStarts":1,"correctedDependencyAdmissionPassed":True,
        "originalCompilerAndGuardUnchanged":True,"object":r["object"],"dependencyCounts":depcounts,
        "nativeCleanOwnedReleaseTelemetry":t,
        "prefixCompileStarts":0,"archiveStarts":0,"linkStarts":0,"guestStarts":0},sort_keys=True),flush=True)

def tests():
    import tempfile
    from unittest.mock import patch
    positive=negative=0
    with tempfile.TemporaryDirectory(prefix="lx-role70-pure-") as td:
        root=Path(td);build=root/"build";sdk=root/"sdk"/"sdk"
        (build/"duckdb_build"/"d"/"q").mkdir(parents=True);sdk.mkdir(parents=True)
        P={"native":[f"duckdb_build/u{i}.cpp" for i in range(354)],"sdkRoot":"sdk",
           "buildRows":{},"sdkRows":{}}
        P["native"][INDEX]=ROLE;D.selected(P)
        _,src,rr,obj,dep=V.role_paths(root,P,INDEX);src.parent.mkdir(parents=True)
        src.write_bytes(b"source");d=build/"duckdb_build";x=d/"x.h";x.write_bytes(b"header")
        y=sdk/"y.h";y.write_bytes(b"sdk")
        def add(path,tree,rows):rows[str(path.relative_to(tree))]={"stat":V.regular(path)}
        add(src,build,P["buildRows"]);add(x,build,P["buildRows"]);add(y,sdk,P["sdkRows"])
        prefix=(str(obj)+": "+str(src)+" ").encode()
        def make(*names):return prefix+" ".join(str(n) for n in names).encode()
        def q(raw):return qualified_deps(root,P,INDEX,raw,fresh_context())
        old=D.ORIGINAL_DEPS(root,P,INDEX,make(x,y));cur=q(make(x,y))
        D.insist(all(cur[k]==v for k,v in old.items()) and cur["exactNonnormalizedPathCorrections"]==0 and cur["descriptorSteps"]==0);positive+=1
        normalized_spelling=str(d)+"//./x.h"
        cur=q(make(normalized_spelling,y))
        D.insist(cur["total"]==3 and cur["exactNonnormalizedPathCorrections"]==0 and cur["descriptorSteps"]==0);positive+=1
        for alias in (str(d)+"/d/../x.h",str(d)+"/d/q/../../x.h",str(d)+"/d/./../x.h",str(d)+"/d//../x.h"):
            cur=q(make(alias,y));D.insist(cur["total"]==3 and cur["canonicalUniqueCount"]==3 and
                cur["publicBuild"]==2 and cur["sdk"]==1 and cur["exactNonnormalizedPathCorrections"]==1);positive+=1
        def bad(raw,phase=None):
            nonlocal negative
            b=io.StringIO()
            with contextlib.redirect_stdout(b):
                try:observed_deps(root,P,INDEX,raw)
                except Exception:pass
                else:raise V.Hold("role")
            x=json.loads(b.getvalue());D.insist(projection(x)==x and reducer([x],ROLE,INDEX)==[x]
                and td not in b.getvalue() and (phase is None or x["failurePhase"]==phase))
            negative+=1;return x
        alias=str(d)+"/d/../x.h"
        bad(make(x)+b":","syntax")
        bad(make(x)+b"\r","syntax")
        bad(make(x)+b"\0","syntax")
        bad(b"wrong: "+str(src).encode(),"lhs")
        bad((str(obj)+": "+str(x)).encode(),"rhs")
        bad(make(alias,normalized_spelling),"canonical-duplicate")
        bad(make(alias,x),"canonical-duplicate")
        bad(make(x,alias),"canonical-duplicate")
        bad(make(str(build)+"/../build/duckdb_build/x.h"),"route-parent")
        bad(make(str(root)+"/sdk/../build/duckdb_build/x.h"),"anchor")
        bad(make(str(d)+"/missing/../x.h"),"route-component")
        bad(make(str(d)+"/x.h/../x.h"),"route-component")
        bad(make(str(d)+"/d/.."),"route-bound")
        bad(make("relative.h"),"absolute")
        bad(make(str(d)+"/d/../missing.h"),"route-leaf")
        bad(make(str(d)+"/d/../x.h",str(d)+"/d/../x.h"),"rhs")
        symlink=d/"sym";symlink.symlink_to(d/"d",target_is_directory=True)
        bad(make(str(symlink)+"/../x.h"),"route-component")
        sl=d/"sym.h";sl.symlink_to(x)
        bad(make(str(d)+"/d/../sym.h"),"route-leaf")
        link=d/"hard.h";os.link(x,link);add(link,build,P["buildRows"])
        add(x,build,P["buildRows"])
        # Original normalized hard-link rule remains accepted; new route fails.
        D.insist(q(make(link))["exactNonnormalizedPathCorrections"]==0);positive+=1
        bad(make(str(d)+"/d/../hard.h"),"route-leaf")
        link.unlink();add(x,build,P["buildRows"])
        orig_open=os.open
        def race_open(name,flags,*a,**kw):
            fd=orig_open(name,flags,*a,**kw)
            if name=="x.h" and kw.get("dir_fd") is not None:
                x.rename(d/"old-x.h");x.write_bytes(b"header")
            return fd
        with patch("os.open",side_effect=race_open):
            bad(make(alias),"route-leaf")
        x.unlink();(d/"old-x.h").rename(x);add(x,build,P["buildRows"])
        def race_root(name,flags,*a,**kw):
            fd=orig_open(name,flags,*a,**kw)
            if name==str(build):
                build.rename(root/"old-build");build.mkdir()
            return fd
        with patch("os.open",side_effect=race_root):
            bad(make(alias),"route-root")
        build.rmdir();(root/"old-build").rename(build)
        def race_popped(name,flags,*a,**kw):
            fd=orig_open(name,flags,*a,**kw)
            if name=="x.h" and kw.get("dir_fd") is not None:
                (d/"d").rename(d/"old-d");(d/"d").mkdir()
            return fd
        with patch("os.open",side_effect=race_popped):
            bad(make(alias),"route-identity")
        (d/"d").rmdir();(d/"old-d").rename(d/"d")
        # Same canonical file name, wrong authenticated inode/stat.
        x.write_bytes(b"changed")
        bad(make(alias),"route-manifest")
        add(x,build,P["buildRows"])
        with patch.object(sys.modules[__name__],"MAX_TOTAL_STEPS",1):
            bad(make(alias),"route-bound")
        with patch.object(sys.modules[__name__],"MAX_HELD_FDS",1):
            bad(make(alias),"route-component")
        r=bad(make(alias,x),"canonical-duplicate")
        for k,v in (("selectedIndex",69),("failurePhase","raw"),("descriptorSteps",MAX_TOTAL_STEPS+1),
                    ("pathAbsolute",1),("maxDescriptorFDs",MAX_HELD_FDS+1),("holdCode",td)):
            D.insist(projection({**r,k:v}) is None and reducer([{**r,k:v}],ROLE,INDEX)==[]);negative+=1
        D.insist(reducer([r,r],ROLE,INDEX)==[] and reducer([r],"other",INDEX)==[]);negative+=2
    print(json.dumps({"stage":"role70-normalization-source-only-selftest","positive":positive,"negative":negative,
        "actualCompilerStarts":0,"actualDownloads":0,"actualLinks":0,"actualGuestStarts":0},sort_keys=True))
def main():
    D.insist(len(sys.argv)>=2);which=sys.argv[1]
    if which=="selftest":
        D.insist(len(sys.argv)==2);V.selftest();D.tests();tests();return
    if which=="prepare":
        D.insist(len(sys.argv)==3);V.prepare(Path(sys.argv[2]));return
    if which=="diagnostic":
        D.insist(len(sys.argv)==3);diagnostic(Path(sys.argv[2]));return
    D.insist(which=="unit" and len(sys.argv)==6 and sys.argv[4]==str(INDEX)
        and len(sys.argv[3])==64 and all(c in "0123456789abcdef" for c in sys.argv[3]))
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
