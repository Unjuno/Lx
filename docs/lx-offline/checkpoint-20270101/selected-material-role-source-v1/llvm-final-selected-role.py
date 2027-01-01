"""Inactive final selected LLVM source role materializer.
The stock physical llvm-project-stock role is immutable. This source only creates
one fresh final llvm-project role under a separately selected, charged, guarded
same-run controller after genuine target config source receipt validation.
Pure planner has no filesystem access. No actor, fetch, compiler or Bazel here.
"""
import hashlib,json,os,re,stat,time
from pathlib import Path,PurePosixPath
M=1<<20
ENTRY_CAP=20000
DIR_CAP=64
PLAN_CAP=8*M
ROW_CAP=16*M
FILE_CAP=4*M
COPY_CAP=16*M
ALIAS_CAP=16*M
RESERVE=128*M
ROLE="llvm-project"
STOCK="llvm-project-stock"
STOCK_XLA_NAMED={"BUILD.bazel":("third_party/llvm/llvm.BUILD",0),"mlir/run_lit.sh":("third_party/llvm/run_lit.sh",894)}
STOCK_EMPTY=frozenset(("REPO.bazel","WORKSPACE"))
OLD_REPLACE=frozenset(("llvm/BUILD.bazel","llvm/config.bzl","mlir/BUILD.bazel"))
NEW_ADD=frozenset(("llvm/lx-stock-manual-config/config.h.in","llvm/lx-stock-manual-config/llvm-config.h.in",
 "llvm/lx-wasip1-generated/config.h","llvm/lx-wasip1-generated/llvm-config.h","llvm/lx-wasip1-generated/abi-breaking.h",
 "mlir/lx-wasip1-generated/mlir-config.h"))
OMIT=frozenset(("llvm/include/llvm/Config/config.h","llvm/include/llvm/Config/llvm-config.h"))
class Hold(Exception):pass
def need(x,c):
    if not x:raise Hold(c)
def tick(d):need(type(d) is int and time.monotonic_ns()<=d,"selected-role-deadline")
def pin(b):return [len(b),hashlib.sha256(b).hexdigest()]
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def st9(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def rel(s,empty=False):
    need(type(s) is str and (s=="" and empty or re.fullmatch(r"[A-Za-z0-9_.+@~-]+(?:/[A-Za-z0-9_.+@~-]+)*",s))
         and len(s.encode("utf8"))<=4096,"selected-role-path")
    p=PurePosixPath(s)
    need((empty and s=="") or str(p)==s and all(x not in (".","..") for x in p.parts),"selected-role-path")
    return tuple() if s=="" else p.parts
def root(s):
    need(type(s) is str and s.startswith("/"),"selected-role-root");rel(s[1:]);return Path(s)
def under(p,r):return p.joinpath(*rel(r,True))
def roots(job,run_id):
    j=root(job);need(type(run_id) is str and re.fullmatch(r"[0-9]{1,20}",run_id) and j.name=="lx-bazel741-host-"+run_id,
                     "selected-role-run")
    d=j/"material/target-derived"
    return j,{"llvm-raw":j/"material/llvm-raw","llvm-raw-patched":d/"llvm-raw-patched",STOCK:d/STOCK,"xla":j/"material/xla"},d/ROLE
def stat_shape(s):
    return type(s) is list and len(s)==9 and all(type(x) is int and x>=0 for x in s)
def source_transform_shape(t):
    need(type(t) is dict and t.get("schema")=="lx-selected-wasip1-generated-config-overlay-v1" and
         t.get("actualCompleteSourceTransform") is True and t.get("actualFullTargetMaterialAdmission") is False and
         t.get("actualStockRoleMustRemainImmutable") is True and t.get("actualNoFilesystemMutationByFormatter") is True and
         t.get("actualSystemLibrariesLinkableClaim") is False,"selected-role-transform")
    replacements=t.get("replaceOrAdd");rp=t.get("replacementPins")
    need(type(replacements) is dict and set(replacements)==OLD_REPLACE|NEW_ADD and type(rp) is dict and set(rp)==set(replacements)
         and all(type(v) is bytes and 0<len(v)<=FILE_CAP and pin(v)==rp[k] for k,v in replacements.items())
         and sum(len(v) for v in replacements.values())<=COPY_CAP,"selected-role-transform")
    om=t.get("omitOnlyFromDerivedRole")
    need(type(om) is list and len(om)==2 and set(om)==OMIT,"selected-role-transform")
    return replacements,rp
def endpoint_shape(e,physical_roots,logical_path):
    need(type(e) is dict and set(e)=={"physicalRole","physicalRelative","physicalKind","actualResolvedStat9"}
         and e["physicalRole"] in physical_roots and e["physicalKind"] in ("dir","file","hard")
         and stat_shape(e["actualResolvedStat9"]),"selected-role-endpoint")
    rel(e["physicalRelative"],True)
    mode=e["actualResolvedStat9"][2]
    need(stat.S_ISDIR(mode) if e["physicalKind"]=="dir" else stat.S_ISREG(mode),"selected-role-endpoint")
    if logical_path in STOCK_XLA_NAMED:
        canonical,size=STOCK_XLA_NAMED[logical_path];s=e["actualResolvedStat9"]
        need(e["physicalRole"]=="xla" and e["physicalRelative"]==canonical and e["physicalKind"]=="file" and
             s[3]==1 and not s[2]&0o222 and s[6]==size,"selected-role-named-xla")
    else:need(e["physicalRole"]!="xla","selected-role-named-xla")
    if logical_path in STOCK_EMPTY:
        s=e["actualResolvedStat9"]
        need(e["physicalRole"]=="llvm-raw-patched" and e["physicalRelative"]==logical_path and e["physicalKind"]=="file" and
             s[3]==1 and not s[2]&0o222 and s[6]==0,"selected-role-derived-boundary")
    return under(physical_roots[e["physicalRole"]],e["physicalRelative"])
def plan_final_source_role(job,run_id,transform,ledger_entry,ledger_children,ledger_endpoint):
    """Pure derived sparse tree from a sealed same-run stock logical ledger.
    ledger_entry(STOCK,path) -> None only authenticated absent, else
    {kind,physicalKind}; ledger_children(STOCK,path) exact immediate
    [name,kind,physicalKind] rows; ledger_endpoint(STOCK,path) exact
    resolved physical role,rel,kind,stat9 with supported names only.
    Do not derive any path from the later action graph."""
    j,physical,out=roots(job,run_id);replacement,rp=source_transform_shape(transform)
    edit={tuple(rel(k)) for k in replacement};omit={tuple(rel(k)) for k in OMIT}
    desired_dirs={p[:i] for p in edit|omit for i in range(len(p))}
    need(len(desired_dirs)<=DIR_CAP and not desired_dirs&(edit|omit),"selected-role-dir-cap")
    def entry(p):
        row=ledger_entry(STOCK,p)
        if row is None:return None
        need(type(row) is dict and row.get("kind") in ("dir","file","hard","sym") and
             row.get("physicalKind") in ("dir","file","hard"),"selected-role-stock-entry")
        kind,pk=row["kind"],row["physicalKind"]
        need(kind=="sym" or kind==pk,"selected-role-stock-entry")
        return kind,pk
    for p in sorted(OLD_REPLACE|OMIT):
        row=entry(p);need(row is not None and row[1] in ("file","hard"),"selected-role-old-leaf")
    for p in sorted(NEW_ADD):need(entry(p) is None,"selected-role-new-leaf-collision")
    rows=[];plan_bytes=alias_bytes=0
    for d in sorted(desired_dirs,key=lambda x:(len(x),x)):
        parent="/".join(d)
        old=entry(parent)
        if old is None:found={}
        else:
            need(old[1]=="dir","selected-role-parent")
            ls=ledger_children(STOCK,parent);need(type(ls) is list and len(ls)<=ENTRY_CAP,"selected-role-stock-children")
            found={}
            for z in ls:
                need(type(z) in (tuple,list) and len(z)==3,"selected-role-stock-children")
                name,k,pk=z
                need(len(rel(name))==1 and name not in found and k in ("dir","file","hard","sym")
                    and pk in ("dir","file","hard") and (k=="sym" or k==pk),"selected-role-stock-children")
                found[name]=(k,pk)
        if not d:need(old is not None,"selected-role-stock-root")
        direct={p[len(d)] for p in desired_dirs|edit|omit if len(p)==len(d)+1 and p[:-1]==d}
        for n in direct:
            p="/".join(d+(n,));need(entry(p)==found.get(n),"selected-role-stock-child-rejoin")
        for n in sorted(set(found)|direct):
            parts=d+(n,);p="/".join(parts)
            if parts in omit:
                need(n in found and found[n][1] in ("file","hard"),"selected-role-omit");continue
            if parts in desired_dirs:
                need(n not in found or found[n][1]=="dir","selected-role-parent")
                row={"path":p,"kind":"dir"}
            elif parts in edit:
                row={"path":p,"kind":"file","pin":rp[p]}
            else:
                need(n in found,"selected-role-stock-children")
                ep=ledger_endpoint(STOCK,p);rawlink=str(endpoint_shape(ep,physical,p))
                need(ep["physicalKind"]==found[n][1],"selected-role-endpoint")
                row={"path":p,"kind":"sym","rawLink":rawlink,"endpoint":ep}
                alias_bytes+=len(rawlink.encode("utf8"))
            rows.append(row);plan_bytes+=len(canon(row))
            need(len(rows)<=ENTRY_CAP and plan_bytes<=PLAN_CAP and alias_bytes<=ALIAS_CAP,"selected-role-plan-cap")
    pathmap={r["path"]:r["kind"] for r in rows}
    need(len(pathmap)==len(rows) and {k for k,v in pathmap.items() if v=="file"}==set(replacement)
         and not set(pathmap)&OMIT and {tuple(rel(k)) for k,v in pathmap.items() if v=="dir"}==desired_dirs-{()} and
         all(pathmap.get(p)=="sym" for p in STOCK_EMPTY|set(STOCK_XLA_NAMED)),"selected-role-plan-rejoin")
    return {"schema":"lx-selected-final-llvm-project-role-plan-v1","job":str(j),"runIdentity":run_id,
       "stockRole":STOCK,"finalRole":ROLE,"physicalRoots":{k:str(v) for k,v in physical.items()},"output":str(out),
       "expectedRows":sorted(rows,key=lambda x:x["path"]),"derivedOnlyOmitted":sorted(OMIT),
       "replacementPins":rp,"requiredLogicalReserveInsideExistingAggregate":RESERVE,
       "actualNoFilesystemMutationByPlanner":True,"actualFullTargetMaterialAdmission":False}
def materialize_final_source_role(plan,transform,selected,reserved_bytes,expected_plan_pin,
                                  ledger_entry,ledger_children,ledger_endpoint,stock_rejoin,endpoint_rejoin,guard,d,io):
    """One distinct current owned output. Caller supplies exact already
    authenticated transform+plan and current sealed role rejoin callbacks;
    no arbitrary alias lookup or root creation. io exact prior derived module:
    write_new and stream_pin. Generic ledger writer separate after return."""
    need(selected is True and reserved_bytes==RESERVE and plan.get("schema")=="lx-selected-final-llvm-project-role-plan-v1"
         and plan.get("actualFullTargetMaterialAdmission") is False,"selected-role-scope")
    j,physical,out=roots(plan["job"],plan["runIdentity"]);replacement,rp=source_transform_shape(transform)
    need(plan.get("physicalRoots")=={k:str(v) for k,v in physical.items()} and plan.get("output")==str(out)
         and plan.get("stockRole")==STOCK and plan.get("finalRole")==ROLE and plan.get("replacementPins")==rp
         and plan.get("derivedOnlyOmitted")==sorted(OMIT) and plan.get("requiredLogicalReserveInsideExistingAggregate")==RESERVE,
         "selected-role-plan-rejoin")
    rows=plan.get("expectedRows");need(type(rows) is list and len(rows)<=ENTRY_CAP,"selected-role-plan-rejoin")
    paths={}
    for x in rows:
        p=x.get("path");rel(p);k=x.get("kind")
        need(p not in paths and p not in OMIT and k in ("dir","file","sym"),"selected-role-plan-rejoin")
        if k=="file":need(x.get("pin")==rp.get(p) and p in replacement and set(x)=={"path","kind","pin"},"selected-role-plan-rejoin")
        elif k=="sym":
            need(set(x)=={"path","kind","rawLink","endpoint"} and x["rawLink"]==str(endpoint_shape(x["endpoint"],physical,p)),"selected-role-plan-rejoin")
        else:need(set(x)=={"path","kind"},"selected-role-plan-rejoin")
        paths[p]=x
    need({p for p,x in paths.items() if x["kind"]=="file"}==set(replacement) and
         all(not rel(p)[:-1] or paths.get("/".join(rel(p)[:-1]),{}).get("kind")=="dir" for p in paths),
         "selected-role-plan-rejoin")
    # Bind selected exact plan and recompute directly from current sealed role
    # callbacks before creating anything, not just caller-provided row shapes.
    guard();tick(d);need(stock_rejoin() is True,"selected-role-stock-rejoin")
    need(pin(canon(plan))==expected_plan_pin and
         plan_final_source_role(str(j),plan["runIdentity"],transform,ledger_entry,ledger_children,ledger_endpoint)==plan,
         "selected-role-plan-rejoin");guard();tick(d)
    need(out.parent.resolve(strict=True)==out.parent and not os.path.lexists(out),"selected-role-root")
    out.mkdir(mode=0o700);guard()
    def endpoint(x):
        e=x["endpoint"];q=endpoint_shape(e,physical,x["path"])
        guard();tick(d)
        need(endpoint_rejoin(e) is True and q.resolve(strict=True)==q and st9(q.lstat())==e["actualResolvedStat9"],"selected-role-endpoint-rejoin")
        return q
    for p,x in sorted(paths.items(),key=lambda v:(len(rel(v[0])),v[0])):
        q=under(out,p);tick(d);need(q.parent.resolve(strict=True)==q.parent and not os.path.lexists(q),"selected-role-new-path")
        if x["kind"]=="dir":q.mkdir(mode=0o700)
        elif x["kind"]=="file":io["write_new"](q,replacement[p],0o400,d,guard)
        else:
            ep=endpoint(x);need(str(ep)==x["rawLink"],"selected-role-endpoint-rejoin");os.symlink(x["rawLink"],q)
        guard();tick(d)
    for p in sorted([p for p,x in paths.items() if x["kind"]=="dir"],key=lambda q:(-len(rel(q)),q))+[""]:
        q=under(out,p);a=q.lstat();fd=os.open(q,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
        try:
            need(st9(a)==st9(os.fstat(fd)) and q.resolve(strict=True)==q,"selected-role-dir-rejoin")
            os.fchmod(fd,0o500);need(st9(os.fstat(fd))==st9(q.lstat()),"selected-role-dir-rejoin");os.fsync(fd)
        finally:os.close(fd)
        guard();tick(d)
    expected={}
    for p in paths:
        z=rel(p);expected.setdefault("/".join(z[:-1]),set()).add(z[-1])
    actual=[];aliases=[];row_bytes=logical=0;alias_count=0;copy_bytes=link_bytes=0
    for p,x in sorted({"":{"kind":"dir"},**paths}.items()):
        tick(d);q=under(out,p);a=q.lstat();k=x["kind"]
        sig={"stat9":st9(a),"actualResolvedRelative":None,"actualResolvedStat9":None};fp=rawlink=target=None
        if k=="dir":
            need(stat.S_ISDIR(a.st_mode) and q.resolve(strict=True)==q and not a.st_mode&0o222,"selected-role-dir-type")
            got=set()
            with os.scandir(q) as it:
                for e in it:got.add(e.name);need(len(got)<=ENTRY_CAP,"selected-role-entry-cap")
            need(got==expected.get(p,set()) and st9(a)==st9(q.lstat()),"selected-role-roster")
        elif k=="file":
            fp,ss=io["stream_pin"](q,FILE_CAP,d,guard)
            need(fp==rp[p] and ss==st9(a) and a.st_nlink==1 and stat.S_ISREG(a.st_mode) and not a.st_mode&0o222,
                 "selected-role-file-rejoin");logical+=a.st_size;copy_bytes+=a.st_size
        else:
            ep=endpoint(x);e=x["endpoint"];rawlink=x["rawLink"];target=e["physicalRelative"]
            need(stat.S_ISLNK(a.st_mode) and os.readlink(q)==rawlink and q.resolve(strict=True)==ep and
                 st9(q.lstat())==st9(a) and st9(ep.lstat())==e["actualResolvedStat9"],"selected-role-alias-rejoin")
            sig.update(actualResolvedRelative=target,actualResolvedStat9=e["actualResolvedStat9"])
            alias={"logicalRole":ROLE,"logicalRelative":p,"physicalRole":e["physicalRole"],
              "physicalRelative":target,"aliasKind":"directory-prefix" if e["physicalKind"]=="dir" else "regular-leaf",
              "rawLink":rawlink,"actualAliasStat9":st9(a),"actualResolvedStat9":e["actualResolvedStat9"]}
            need(a.st_size==len(rawlink.encode("utf8")),"selected-role-alias-rejoin")
            row_bytes+=len(canon(alias));aliases.append(alias);logical+=a.st_size;link_bytes+=a.st_size;alias_count+=1
        row={"path":p,"kind":k,"explicit":True,"pin":fp,"rawLink":rawlink,"relativeTarget":target,"physicalIdentity":sig}
        row_bytes+=len(canon(row));actual.append(row)
        need(len(actual)<=ENTRY_CAP+1 and row_bytes<=ROW_CAP and copy_bytes<=COPY_CAP and link_bytes<=ALIAS_CAP
             and logical==copy_bytes+link_bytes,"selected-role-cap");guard()
    need(len(actual)==len(paths)+1 and alias_count==sum(x["kind"]=="sym" for x in paths.values()),"selected-role-roster")
    guard();tick(d);need(stock_rejoin() is True and st9(out.lstat())==actual[0]["physicalIdentity"]["stat9"],"selected-role-stock-rejoin")
    need(not any(os.path.lexists(under(out,p)) for p in OMIT),"selected-role-canonical-source-collision")
    tick(d);guard();final=st9(out.lstat());need(final==actual[0]["physicalIdentity"]["stat9"],"selected-role-root-rejoin");tick(d)
    return {"actualCompleteSelectedFinalPhysicalRows":actual,"actualExplicitCrossRoleAliasRows":aliases,
            "actualFinalRoleRootStat9":final,"actualRetainedLogicalBytes":logical,
            "actualRequiredLedgerReserveInsideExistingAggregate":RESERVE,"actualSealedStockRoleRejoinedBeforeAfter":True,
            "actualNoCanonicalSourceGeneratedOutputCollision":True,"actualGenericLedgerWriterStillRequired":True,
            "actualContinuousQuotaOrFullFitClaim":False,"actualFullTargetMaterialAdmission":False}
