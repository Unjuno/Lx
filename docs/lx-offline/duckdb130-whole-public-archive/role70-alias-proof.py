#!/usr/bin/env python3
"""One role70 candidate: prove each distinct emitted alias of one provider."""
import contextlib, hashlib, io, json, os, resource, shlex, signal, stat, sys, types
from pathlib import Path

HERE=Path(__file__).resolve().parent
DONOR=HERE/"role70-normalization.py"
DONOR_BYTES=19989
DONOR_SHA="86467c94807ca500631ea8f97c55b74e4101d010dafab23792d22cd3f906d538"
DONOR_GIT="da3d6cfc3b5b582addb28c65e44e62c7e0c90453"
INDEX=70
ROLE="duckdb_build/third_party/brotli/common/shared_dictionary.cpp"
MAX_ALIAS_PAIRS=256
STAGE="dependency-alias-proof-H"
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
    m=types.ModuleType("lx_v11_exact");m.__file__=str(DONOR);sys.modules[m.__name__]=m
    exec(compile(raw,str(DONOR),"exec"),m.__dict__);return m
try:Q=exact_donor()
except Exception:
    print(json.dumps({"status":"HOLD","code":"pinned-public-source"}),flush=True)
    raise SystemExit(2)
D=Q.D;V=Q.V
PHASES=Q.PHASES|frozenset(("provider-identity","alias-bound","alias-prior-rejoin",
    "alias-provider","alias-raw-identity","alias-stable-final","alias-dual-bound",
    "alias-dual-root","alias-dual-component","alias-dual-parent","alias-dual-leaf",
    "alias-dual-canonical","alias-dual-manifest","alias-dual-final","alias-dual-close"))
COUNT_FIELDS=(*Q.COUNT_FIELDS,"verifiedAliasCount","aliasPriorRouteRejoins","aliasFirstOrdinal")
BOOL_FIELDS=(*Q.BOOL_FIELDS,"aliasFirstPathNormalized","aliasSameProvider")
def need(x):V.need(x,"dep")
def stage(c,p):
    need(p in PHASES);c["failurePhase"]=p
def fresh_context():
    return {**Q.fresh_context(),"verifiedAliasCount":0,"aliasPriorRouteRejoins":0,
            "aliasFirstOrdinal":None,"aliasFirstPathNormalized":None,"aliasSameProvider":None}
def provider_witness(canonical,i,trees,rows,c):
    stage(c,"provider-identity")
    need(canonical.is_absolute() and canonical.is_relative_to(trees[i]))
    key=str(canonical.relative_to(trees[i]));row=rows[i][key]
    p=row["pin"];s=row["stat"]
    need(type(p) is list and len(p)==2 and type(p[0]) is int and p[0]>=0 and
         type(p[1]) is str and len(p[1])==64 and all(x in "0123456789abcdef" for x in p[1]) and
         type(s) is list and len(s)==9 and all(type(x) is int for x in s) and
         stat.S_ISREG(s[2]) and s[5]>=1 and p[0]==s[6] and V.regular(canonical)==s)
    return (i,key,tuple(p),tuple(s))
def qualify(name,ordinal,trees,rows,c,logical=True):
    c.update(anchorCount=None,pathAbsolute=None,pathNormalized=None)
    stage(c,"absolute")
    p=Path(name);absolute=p.is_absolute();normalized=p==Path(os.path.normpath(name))
    c.update(pathAbsolute=absolute,pathNormalized=normalized)
    V.need(absolute,"dep")
    stage(c,"anchor")
    m=[i for i,t in enumerate(trees) if p.is_relative_to(t)]
    c["anchorCount"]=len(m);V.need(len(m)==1,"dep");i=m[0]
    if normalized:
        stage(c,"normalized-rejoin")
        row=V.rejoin(p,trees[i],rows[i]);canonical=p.resolve(strict=True)
        V.need(canonical.is_relative_to(trees[i]) and V.regular(canonical)==row["stat"],"dep")
    else:
        canonical=Q.descriptor_walk(name,p,trees[i],rows[i],c)
        if logical:c["normalizedCorrections"]+=1
    return {"raw":name,"ordinal":ordinal,"normalized":normalized,"canonical":canonical,
            "provider":provider_witness(canonical,i,trees,rows,c)}
def same_provider(a,b):
    return a["canonical"]==b["canonical"] and a["provider"]==b["provider"]
def raw_identity(w):
    p=Path(w["raw"]);q=w["canonical"];expected=w["provider"][3]
    # The old normalized noncollision route is unchanged. A new alias group
    # requires normalized spelling itself to be canonical, not a symlink
    # path. The nonnormalized route has passed the retained nofollow walk.
    need(not w["normalized"] or p==q)
    need(p.resolve(strict=True)==q and ident(os.stat(w["raw"],follow_symlinks=False))==expected
         and stat.S_ISREG(expected[2]) and tuple(V.regular(q))==expected)
def retain_route(w,trees,rows,c,owned,held):
    # Alias-only requalification of the exact same route predicates as Q.
    # Both routes share the same ExitStack and combined descriptor/step budget;
    # all visited directories (including popped ones) remain open together.
    stage(c,"alias-dual-bound")
    name=w["raw"];p=Path(name);i=w["provider"][0];tree=trees[i]
    normalized=p==Path(os.path.normpath(name))
    need(type(name) is str and len(name.encode("utf8"))<=Q.MAX_PATH_BYTES and p.anchor=="/"
         and p.is_absolute() and normalized==w["normalized"] and
         [j for j,t in enumerate(trees) if p.is_relative_to(t)]==[i] and
         (not normalized or p==w["canonical"]))
    parts=p.relative_to(tree).parts
    need(0<len(parts)<=Q.MAX_COMPONENTS and parts[-1]!=".." and tree.is_absolute()
         and c["descriptorSteps"]+len(parts)+1<=Q.MAX_TOTAL_STEPS)
    dflags=os.O_PATH|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC
    fflags=os.O_PATH|os.O_NOFOLLOW|os.O_CLOEXEC
    def opening(n,flags,at,path,kind):
        need(len(held)<Q.MAX_HELD_FDS and c["descriptorSteps"]<Q.MAX_TOTAL_STEPS)
        fd=os.open(n,flags,dir_fd=at)
        owned.callback(os.close,fd)
        st=os.fstat(fd);actual=ident(st)
        need((stat.S_ISDIR(st.st_mode) if kind=="dir" else stat.S_ISREG(st.st_mode))
             and st.st_nlink>=1 and ident(path.lstat())==actual)
        held.append((fd,path,actual))
        c["descriptorSteps"]+=1;c["maxDescriptorFDs"]=max(c["maxDescriptorFDs"],len(held))
        return fd,actual
    stage(c,"alias-dual-root")
    need(tree.resolve(strict=True)==tree)
    rootfd,rootident=opening(str(tree),dflags,None,tree,"dir")
    chain=[(rootfd,tree,rootident)]
    for comp in parts[:-1]:
        if comp=="..":
            stage(c,"alias-dual-parent");need(len(chain)>1)
            prev=chain[-2]
            fd,st=opening("..",dflags,chain[-1][0],prev[1],"dir")
            need(st==prev[2] and ident(os.fstat(prev[0]))==prev[2]);chain.pop()
        else:
            stage(c,"alias-dual-component")
            need(comp not in ("",".","..") and "/" not in comp and "\0" not in comp)
            q=chain[-1][1]/comp
            fd,st=opening(comp,dflags,chain[-1][0],q,"dir");chain.append((fd,q,st))
    stage(c,"alias-dual-leaf")
    leaf=parts[-1];need(leaf not in ("",".","..") and "/" not in leaf and "\0" not in leaf)
    canonical=chain[-1][1]/leaf
    fd,leafident=opening(leaf,fflags,chain[-1][0],canonical,"file")
    need(normalized or leafident[5]==1)
    stage(c,"alias-dual-canonical")
    normal=Path(os.path.normpath(name))
    need(normal==canonical==w["canonical"] and canonical.is_relative_to(tree)
         and p.resolve(strict=True)==canonical and ident(os.stat(name,follow_symlinks=False))==leafident
         and canonical.resolve(strict=True)==canonical)
    stage(c,"alias-dual-manifest")
    row=V.rejoin(canonical,tree,rows[i])
    need(tuple(row["stat"])==leafident==w["provider"][3] and
         provider_witness(canonical,i,trees,rows,c)==w["provider"])
    stage(c,"alias-dual-final")
    need(tree.resolve(strict=True)==tree and p.resolve(strict=True)==canonical and
         ident(os.stat(name,follow_symlinks=False))==leafident)
    return canonical
def rejoin_held(held):
    need(len(held)>0 and all(ident(os.fstat(fd))==saved==ident(path.lstat()) and
                            path.resolve(strict=True)==path for fd,path,saved in held))
def certify_alias(first,now,trees,rows,c):
    stage(c,"alias-bound")
    need(c["verifiedAliasCount"]<MAX_ALIAS_PAIRS and first["ordinal"]<now["ordinal"]
         and type(first["normalized"]) is bool and type(now["normalized"]) is bool and
         type(first["raw"]) is str and type(now["raw"]) is str and first["raw"]!=now["raw"])
    c.update(aliasFirstOrdinal=first["ordinal"],aliasFirstPathNormalized=first["normalized"],aliasSameProvider=False)
    stage(c,"alias-provider")
    need(same_provider(first,now))
    # Crucial dual-retention boundary: neither route releases any descriptor
    # before the other completes and both final identity checks are done.
    held=[]
    with contextlib.ExitStack() as owned:
        a=retain_route(first,trees,rows,c,owned,held)
        b=retain_route(now,trees,rows,c,owned,held)
        stage(c,"alias-dual-final")
        need(a==b==now["canonical"] and len(held)<=Q.MAX_HELD_FDS)
        raw_identity(first);raw_identity(now);rejoin_held(held)
        i=now["provider"][0]
        need(provider_witness(b,i,trees,rows,c)==first["provider"]==now["provider"])
        stage(c,"alias-dual-final")
        raw_identity(first);raw_identity(now);rejoin_held(held)
        retained=len(held)
        # A failure on any close is H, not a completed pair. ExitStack
        # invokes all registered closures even when one raises.
        stage(c,"alias-dual-close")
    c["aliasPriorRouteRejoins"]+=1;c["verifiedAliasCount"]+=1;c["aliasSameProvider"]=True
    return {"firstOrdinal":first["ordinal"],"laterOrdinal":now["ordinal"],
            "firstPathNormalized":first["normalized"],"laterPathNormalized":now["normalized"],
            "bothRawSpellingsDistinct":True,"priorRouteRejoined":True,
            "sameCanonicalManifestProvider":True,"samePhysicalInodeAndStat":True,
            "bothRoutesHeldThroughFinalRejoin":True,"combinedRetainedFDs":retained,
            "allVisitedDescriptorsAndPathsRejoined":True,"bothRouteHandlesClosedBeforeAcceptance":True}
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
    counts=[0,0];canonical_seen={};pairs=[]
    for ordinal,name in enumerate(names):
        c.update(dependencyOrdinal=ordinal,aliasFirstOrdinal=None,aliasFirstPathNormalized=None,aliasSameProvider=None)
        now=qualify(name,ordinal,trees,rows,c)
        key=now["canonical"];i=now["provider"][0]
        if key in canonical_seen:pairs.append(certify_alias(canonical_seen[key],now,trees,rows,c))
        else:canonical_seen[key]=now
        c["canonicalUniqueCount"]=len(canonical_seen);counts[i]+=1
    need(len(names)==len(canonical_seen)+len(pairs) and len(pairs)==c["verifiedAliasCount"]==c["aliasPriorRouteRejoins"])
    return {"total":len(names),"rawUniqueCount":len(set(names)),"publicBuild":counts[0],"sdk":counts[1],
            "exactPrehashedManifestStatRejoin":True,"canonicalUniqueCount":len(canonical_seen),
            "exactNonnormalizedPathCorrections":c["normalizedCorrections"],
            "descriptorSteps":c["descriptorSteps"],"maxDescriptorFDs":c["maxDescriptorFDs"],
            "verifiedSameProviderAliasCount":len(pairs),"aliasPriorRouteRejoins":c["aliasPriorRouteRejoins"],
            "verifiedSameProviderAliasPairs":pairs}
def fixed_row(e,c):
    return {"stage":STAGE,"status":"HOLD","selectedIndex":INDEX,
            "exceptionClass":D.class_code(e),"holdCode":e.args[0] if type(e) is V.Hold and len(e.args)==1 and e.args[0] in D.HOLD_CODES else None,
            "nativeCleanOwnedReleaseTelemetry":D.clean_telemetry(getattr(V.LAST_BASE,"LAST_CHILD_SUMMARY",None)),**c}
def projection(x):
    fields={"stage","status","selectedIndex","exceptionClass","holdCode","nativeCleanOwnedReleaseTelemetry",
            "failurePhase",*COUNT_FIELDS,*BOOL_FIELDS}
    if type(x) is not dict or set(x)!=fields:return None
    if not (x["stage"]==STAGE and x["status"]=="HOLD" and
            type(x["selectedIndex"]) is int and x["selectedIndex"]==INDEX and x["failurePhase"] in PHASES and
            x["exceptionClass"] in D.CLASS_CODES and x["holdCode"] in (*D.HOLD_CODES,None) and
            D.valid_telemetry(x["nativeCleanOwnedReleaseTelemetry"])):return None
    if not all(x[k] is None or type(x[k]) is int and 0<=x[k]<=D.CAP for k in COUNT_FIELDS):return None
    if not all(x[k] is None or type(x[k]) is bool for k in BOOL_FIELDS):return None
    if not (type(x["verifiedAliasCount"]) is int and type(x["aliasPriorRouteRejoins"]) is int and
            0<=x["verifiedAliasCount"]<=x["aliasPriorRouteRejoins"]<=MAX_ALIAS_PAIRS and
            type(x["descriptorSteps"]) is int and 0<=x["descriptorSteps"]<=Q.MAX_TOTAL_STEPS and
            type(x["maxDescriptorFDs"]) is int and 0<=x["maxDescriptorFDs"]<=Q.MAX_HELD_FDS and
            type(x["normalizedCorrections"]) is int and 0<=x["normalizedCorrections"]<=8192 and
            type(x["canonicalUniqueCount"]) is int and 0<=x["canonicalUniqueCount"]<=8192):return None
    if any(x[k] is not None and not 0<=x[k]<8192 for k in ("dependencyOrdinal","aliasFirstOrdinal")):return None
    if x["anchorCount"] is not None and not 0<=x["anchorCount"]<=2:return None
    return {k:x[k] for k in sorted(fields)}
def observed_deps(root,P,index,raw):
    c=fresh_context()
    try:return qualified_deps(root,P,index,raw,c)
    except Exception as e:
        try:
            row=projection(fixed_row(e,c))
            if row is not None:print(json.dumps(row,sort_keys=True),flush=True)
        except Exception:pass
        raise
def reducer(records,role,index):
    diagnostic=[x for x in records if x.get("stage")==STAGE]
    safe=Q.reducer([x for x in records if x.get("stage")!=STAGE],role,index)
    if role==ROLE and index==INDEX and len(diagnostic)==1:
        try:
            row=projection(diagnostic[0])
            if row is not None:safe.append(row)
        except Exception:pass
    return safe
def valid_pairs(s):
    fields={"total","rawUniqueCount","publicBuild","sdk","exactPrehashedManifestStatRejoin",
            "canonicalUniqueCount","exactNonnormalizedPathCorrections","descriptorSteps","maxDescriptorFDs",
            "verifiedSameProviderAliasCount","aliasPriorRouteRejoins","verifiedSameProviderAliasPairs"}
    if type(s) is not dict or set(s)!=fields:return False
    pairs=s["verifiedSameProviderAliasPairs"];n=s["total"];a=s["verifiedSameProviderAliasCount"]
    keys={"firstOrdinal","laterOrdinal","firstPathNormalized","laterPathNormalized",
          "bothRawSpellingsDistinct","priorRouteRejoined","sameCanonicalManifestProvider","samePhysicalInodeAndStat",
          "bothRoutesHeldThroughFinalRejoin","combinedRetainedFDs","allVisitedDescriptorsAndPathsRejoined",
          "bothRouteHandlesClosedBeforeAcceptance"}
    if not (type(n) is int and 1<=n<=8192 and type(a) is int and 0<=a<=MAX_ALIAS_PAIRS and
            type(pairs) is list and len(pairs)==a and type(s["rawUniqueCount"]) is int and s["rawUniqueCount"]==n and
            type(s["canonicalUniqueCount"]) is int and 1<=s["canonicalUniqueCount"]<=n and n==s["canonicalUniqueCount"]+a and
            type(s["aliasPriorRouteRejoins"]) is int and s["aliasPriorRouteRejoins"]==a and
            type(s["publicBuild"]) is int and 0<=s["publicBuild"]<=n and type(s["sdk"]) is int and 0<=s["sdk"]<=n and
            s["publicBuild"]+s["sdk"]==n and s["exactPrehashedManifestStatRejoin"] is True and
            type(s["exactNonnormalizedPathCorrections"]) is int and 0<=s["exactNonnormalizedPathCorrections"]<=n and
            type(s["descriptorSteps"]) is int and 0<=s["descriptorSteps"]<=Q.MAX_TOTAL_STEPS and
            type(s["maxDescriptorFDs"]) is int and 0<=s["maxDescriptorFDs"]<=Q.MAX_HELD_FDS):return False
    later=set();last=-1
    for p in pairs:
        if not (type(p) is dict and set(p)==keys and type(p["firstOrdinal"]) is int and
                type(p["laterOrdinal"]) is int and 0<=p["firstOrdinal"]<p["laterOrdinal"]<n and
                p["laterOrdinal"]>last and p["laterOrdinal"] not in later and p["firstOrdinal"] not in later and
                type(p["firstPathNormalized"]) is bool and type(p["laterPathNormalized"]) is bool and
                type(p["combinedRetainedFDs"]) is int and 2<=p["combinedRetainedFDs"]<=Q.MAX_HELD_FDS and
                p["combinedRetainedFDs"]<=s["maxDescriptorFDs"] and
                all(p[k] is True for k in ("bothRawSpellingsDistinct","priorRouteRejoined",
                    "sameCanonicalManifestProvider","samePhysicalInodeAndStat","bothRoutesHeldThroughFinalRejoin",
                    "allVisitedDescriptorsAndPathsRejoined","bothRouteHandlesClosedBeforeAcceptance"))):return False
        later.add(p["laterOrdinal"]);last=p["laterOrdinal"]
    return True
def valid_object_pin(p):
    return (type(p) is dict and set(p)=={"bytes","sha256"} and type(p["bytes"]) is int and
            8<p["bytes"]<=16*V.M and type(p["sha256"]) is str and len(p["sha256"])==64 and
            all(x in "0123456789abcdef" for x in p["sha256"]))
def one_unit(root,d,index,which):
    Q.observed_deps=observed_deps
    Q.one_unit(root,d,index,which)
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
    t=D.clean_telemetry({"stage":"native","telemetry":r["telemetry"]});s=r["dependencies"]
    D.insist(t is not None and valid_pairs(s) and valid_object_pin(r["object"]))
    print(json.dumps({"stage":"role70-same-provider-dual-retained-complete","selectedIndex":INDEX,
        "metadataStarts":1,"nativeStarts":1,"correctedDependencyAdmissionPassed":True,
        "originalCompilerAndGuardUnchanged":True,"object":r["object"],"dependencyCounts":s,
        "nativeCleanOwnedReleaseTelemetry":t,
        "prefixCompileStarts":0,"archiveStarts":0,"linkStarts":0,"guestStarts":0},sort_keys=True),flush=True)

def tests():
    import tempfile
    from unittest.mock import patch
    positive=negative=0
    with tempfile.TemporaryDirectory(prefix="lx-alias-pure-") as td:
        root=Path(td);build=root/"build";sdk=root/"sdk"/"sdk"
        (build/"duckdb_build"/"d"/"q").mkdir(parents=True);sdk.mkdir(parents=True)
        P={"native":[f"duckdb_build/u{i}.cpp" for i in range(354)],"sdkRoot":"sdk",
           "buildRows":{},"sdkRows":{}}
        P["native"][INDEX]=ROLE;D.selected(P)
        _,src,rr,obj,dep=V.role_paths(root,P,INDEX);src.parent.mkdir(parents=True)
        src.write_bytes(b"source");d=build/"duckdb_build";x=d/"x.h";x.write_bytes(b"x")
        y=sdk/"y.h";y.write_bytes(b"y");z=d/"z.h";z.write_bytes(b"z")
        def add(p,t,rows):
            b=p.read_bytes();rows[str(p.relative_to(t))]={"stat":V.regular(p),"pin":[len(b),hashlib.sha256(b).hexdigest()]}
        for p in (src,x,z):add(p,build,P["buildRows"])
        add(y,sdk,P["sdkRows"])
        trees=[build,sdk];rows=[P["buildRows"],P["sdkRows"]]
        prefix=(str(obj)+": "+str(src)+" ").encode()
        def make(*nn):return prefix+" ".join(str(n) for n in nn).encode()
        def q(raw):return qualified_deps(root,P,INDEX,raw,fresh_context())
        alias=str(d)+"/d/../x.h";alias2=str(d)+"/d/q/../../x.h";normal2=str(d)+"//./x.h"
        for names,want in (((x,y),(0,0)),((x,alias),(1,1)),((alias,x),(1,1)),((alias,alias2),(1,2)),
                           ((x,normal2),(1,0)),((alias,x,alias2),(2,2))):
            r=q(make(*names));D.insist(valid_pairs(r) and r["verifiedSameProviderAliasCount"]==want[0]
                and r["exactNonnormalizedPathCorrections"]==want[1]);positive+=1
        def bad(raw,phase=None):
            nonlocal negative
            b=io.StringIO()
            with contextlib.redirect_stdout(b):
                try:observed_deps(root,P,INDEX,raw)
                except Exception:pass
                else:raise V.Hold("role")
            x=json.loads(b.getvalue());D.insist(projection(x)==x and reducer([x],ROLE,INDEX)==[x]
                and td not in b.getvalue() and (phase is None or x["failurePhase"]==phase));negative+=1;return x
        bad(make(alias,alias),"rhs")
        bad(make(str(build)+"/../build/duckdb_build/x.h"),"route-parent")
        sl=d/"sym.h";sl.symlink_to(x)
        bad(make(x,sl),"alias-dual-bound")
        bad(make(str(d)+"/d/../sym.h"),"route-leaf")
        # Independently tamper each internal witness; no raw data exposure.
        first=qualify(alias,1,trees,rows,fresh_context());now=qualify(str(x),2,trees,rows,fresh_context())
        def witness_bad(a,b,phase):
            nonlocal negative
            c=fresh_context();c["dependencyOrdinal"]=2
            try:certify_alias(a,b,trees,rows,c)
            except Exception:D.insist(c["failurePhase"]==phase);negative+=1
            else:raise V.Hold("role")
        p=first["provider"];ss=p[3]
        witness_bad({**first,"provider":(1,*p[1:])},now,"alias-provider")
        witness_bad({**first,"provider":(p[0],"other",*p[2:])},now,"alias-provider")
        witness_bad({**first,"provider":(p[0],p[1],(p[2][0],"a"*64),p[3])},now,"alias-provider")
        witness_bad({**first,"provider":(p[0],p[1],p[2],(ss[0],ss[1]+1,*ss[2:]))},now,"alias-provider")
        witness_bad({**first,"canonical":z},now,"alias-provider")
        witness_bad({**first,"raw":str(x)},now,"alias-bound")
        witness_bad({**first,"raw":str(z)},now,"alias-dual-bound")
        witness_bad({**first,"raw":str(d)+"/missing/../x.h"},now,"alias-dual-component")
        # Both routes initially qualify. During the dual first rewalk, the
        # later popped directory becomes a symlink to a sibling. Its raw
        # resolution still reaches x, but the retained nofollow route must H.
        (d/"first-parent"/"d").mkdir(parents=True);(d/"second-parent"/"e").mkdir(parents=True)
        first_alias=str(d)+"/first-parent/d/../../x.h";second=str(d)+"/second-parent/e/../../x.h"
        old_open=os.open;hits=0
        def race_later(name,flags,*a,**kw):
            nonlocal hits
            if name=="d" and kw.get("dir_fd") is not None:
                hits+=1
                if hits==2:
                    (d/"second-parent"/"e").rename(d/"second-parent"/"old-e");(d/"second-parent"/"e").symlink_to(d/"second-parent"/"old-e",target_is_directory=True)
            return old_open(name,flags,*a,**kw)
        before_fds=len(os.listdir("/proc/self/fd"))
        with patch("os.open",side_effect=race_later):r=bad(make(first_alias,second),"alias-dual-component")
        D.insist(len(os.listdir("/proc/self/fd"))==before_fds);positive+=1
        (d/"second-parent"/"e").unlink();(d/"second-parent"/"old-e").rename(d/"second-parent"/"e")
        # Symmetric race: first popped directory changes during later dual
        # rewalk; still-held first descriptor forces final identity H.
        hits=0
        def race_first(name,flags,*a,**kw):
            nonlocal hits
            if name=="e" and kw.get("dir_fd") is not None:
                hits+=1
                if hits==2:
                    (d/"first-parent"/"d").rename(d/"first-parent"/"old-d");(d/"first-parent"/"d").symlink_to(d/"first-parent"/"old-d",target_is_directory=True)
            return old_open(name,flags,*a,**kw)
        with patch("os.open",side_effect=race_first):bad(make(first_alias,second),"alias-dual-final")
        D.insist(len(os.listdir("/proc/self/fd"))==before_fds);positive+=1
        (d/"first-parent"/"d").unlink();(d/"first-parent"/"old-d").rename(d/"first-parent"/"d")
        first=qualify(first_alias,1,trees,rows,fresh_context());now2=qualify(second,2,trees,rows,fresh_context())
        with patch.object(Q,"MAX_HELD_FDS",10):
            witness_bad(first,now2,"alias-dual-component")
        D.insist(len(os.listdir("/proc/self/fd"))==before_fds);positive+=1
        with patch.object(Q,"MAX_TOTAL_STEPS",10):
            witness_bad(first,now2,"alias-dual-bound")
        old_close=os.close;closes=0
        def close_h(fd):
            nonlocal closes
            old_close(fd);closes+=1
            if closes==1:raise OSError("fixed synthetic close failure")
        with patch("os.close",side_effect=close_h):
            witness_bad(first,now2,"alias-dual-close")
        D.insist(closes>=2 and len(os.listdir("/proc/self/fd"))==before_fds);positive+=1
        okpair=q(make(first_alias,second))["verifiedSameProviderAliasPairs"][0]
        D.insist(okpair["bothRoutesHeldThroughFinalRejoin"] and okpair["combinedRetainedFDs"]>=2
                 and okpair["bothRouteHandlesClosedBeforeAcceptance"]
                 and len(os.listdir("/proc/self/fd"))==before_fds);positive+=1
        with patch.object(sys.modules[__name__],"MAX_ALIAS_PAIRS",0):bad(make(alias,x),"alias-bound")
        for k,v in (("selectedIndex",69),("failurePhase","raw-path"),("verifiedAliasCount",MAX_ALIAS_PAIRS+1),
                    ("aliasFirstOrdinal",8192),("aliasSameProvider",1),("holdCode",td)):
            D.insist(projection({**r,k:v}) is None and reducer([{**r,k:v}],ROLE,INDEX)==[]);negative+=1
        good=q(make(alias,x));pm=good["verifiedSameProviderAliasPairs"][0]
        for wrong in ({**good,"raw":td},{**good,"descriptorSteps":Q.MAX_TOTAL_STEPS+1},
                      {**good,"rawUniqueCount":True},{**good,"publicBuild":-1}):
            D.insist(not valid_pairs(wrong));negative+=1
        D.insist(valid_object_pin({"bytes":9,"sha256":"a"*64}));positive+=1
        D.insist(not valid_object_pin({"bytes":9,"sha256":"a"*64,"path":td}));negative+=1
        # Distinct normalized hardlink keys retain old-path acceptance; a
        # nonnormalized hardlink still fails the exact V11 route.
        hard=d/"hard.h";os.link(x,hard);add(hard,build,P["buildRows"]);add(x,build,P["buildRows"])
        D.insist(valid_pairs(q(make(x,hard))) and q(make(x,hard))["verifiedSameProviderAliasCount"]==0);positive+=1
        bad(make(str(d)+"/d/../hard.h"),"route-leaf")
        for wrong in ({**pm,"samePhysicalInodeAndStat":False},{**pm,"laterOrdinal":pm["firstOrdinal"]},{**pm,"raw":td}):
            D.insist(not valid_pairs({**good,"verifiedSameProviderAliasPairs":[wrong]}));negative+=1
    print(json.dumps({"stage":"role70-dual-retained-alias-source-only-selftest","positive":positive,"negative":negative,
        "actualCompilerStarts":0,"actualDownloads":0,"actualLinks":0,"actualGuestStarts":0},sort_keys=True))
def main():
    D.insist(len(sys.argv)>=2);which=sys.argv[1]
    if which=="selftest":
        D.insist(len(sys.argv)==2);V.selftest();D.tests();Q.tests();tests();return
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
