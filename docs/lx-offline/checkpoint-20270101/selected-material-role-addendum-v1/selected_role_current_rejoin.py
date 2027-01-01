#!/usr/bin/env python3
"""Exact same-run current role receipt bridge for preowned source/derived trees.

The actual controller supplies authenticated acquisition and actual derived
role-writer receipts, same-run role roots, and preselected role adjacency.
This confirms current complete tree identities against the sealed DB without
graph artifact paths, following symlinks, acquiring, or producing any source.
Earlier authenticated body hashes remain the source-byte witness; later
stat/roster rejoin is not a new full content hash or continuous writer proof.
"""
import hashlib,json,os,stat,time
from pathlib import Path
import aquery_inspector as A
from aquery_logical_point_lookup import SealedDB,decode_row,role_name,role_policies,canonical,tick,need,SOURCE_SQL
import same_run_material_acquisition as M0
from target_raw_material_ledger import path_pin,DB_CAP,MANIFEST_CAP,DIR_ENTRIES,DIR_NAME_BYTES,CHILD_COUNT_SQL
import sealed_material_role_writer as DERIVED
MAX_ROLE_DEPTH=64;M=1024*1024
MAX_ACTIVE_LISTING_NAMES=2*DIR_ENTRIES;MAX_ACTIVE_LISTING_NAME_BYTES=2*DIR_NAME_BYTES
def sig(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def stat9(v):need(type(v)is list and len(v)==9 and all(type(x)is int for x in v),"role-current-stat");return v
def rel(p,root=False):
    if root and p=="":return ()
    try:r=M0.safe_rel(p,None)
    except M0.Hold:raise A.Hold("role-current-path") from None
    need(r and "/".join(r)==p,"role-current-path");return r
def proof_pin(x):
    b=canonical(x);need(0<len(b)<=16*M,"role-current-proof");return [len(b),hashlib.sha256(b).hexdigest()]
def raw_role(owned,material_root,role,receipt,allowed,guard,d):
    # Receipt is one exact row from the actual acquire_full_selected result,
    # kept under the same-run top receipt; no new material can be invented here.
    role_name(role);lock=[x for x in M0.LOCKS if x["role"]==role]
    need(len(lock)==1 and role in M0.TARGET_ROLES+M0.OPTIONAL and receipt["role"]==role and
         receipt.get("actualSourceArchiveTreeNotFinalOverlay") is True and
         receipt.get("actualCompleteRawArchiveSourceTreeVerified") is True and
         receipt.get("actualScratchNoJournalRetained") is True,"role-current-raw-proof")
    l=lock[0];p=A.pin(receipt["pin"])
    need(receipt["actualSealedRawTreeRows"]==receipt["actualRawSourceTreeRowsIncludingRoot"],"role-current-raw-proof")
    need(p==receipt["actualSameRunOfficialArchivePin"] and p[1]==l["sha"] and 0<p[0]<=l["cap"] and
         (l["exact"] is None or p[0]==l["exact"]),"role-current-raw-proof")
    root=material_root/role;mp=owned/(role+".raw-tree.jsonl")
    out={"actualLedgerPath":str(owned/(role+".sqlite")),"actualLedgerPin":A.pin(receipt["actualScratchLedgerPin"]),
            "actualLedgerStat9":stat9(receipt["actualScratchLedgerStat9"]),
            "actualRoleLedgerKind":"raw","actualCompleteCurrentRoleVerified":False,
            "actualRoleRoot":str(root),"actualRoleRootStat9":stat9(receipt["actualRawRootStat9"]),
            "actualRoleTreeRows":receipt["actualSealedRawTreeRows"],
            "actualRoleRowsManifest":{"path":str(mp),"pin":A.pin(receipt["actualSealedRawTreeManifestPin"]),
                "stat9":stat9(receipt["actualSealedRawTreeManifestStat9"])},
            "actualRolePriorReceiptPin":proof_pin(receipt),"actualSameRunOfficialArchivePin":p,
            "actualArtifactLeafKind":"source","actualStockSdkProvider":role=="sdk34",
            "actualAllowedAliasEndpointRoles":allowed}
    verify=rejoin_role(owned,role,out,guard,d)
    need(verify["actualCompleteCurrentRoleVerified"] is True,"role-current-proof")
    return {**out,"actualCompleteCurrentRoleVerified":True}
def derived_role(owned,role,authority,receipt,allowed,kind,guard,d):
    # Exact generic-role writer receipt and its same actual row authority.
    role_name(role);need(kind in ("source","generated") and receipt.get("actualNoGraphPathOrNewProvider") is True and
         receipt["actualRoleRowsAuthorityPin"]==proof_pin(authority) and
         receipt["actualPriorCurrentRootRejoinBefore"].get("actualCompleteCurrentRoleVerified") is True and
         receipt["actualPriorCurrentRootRejoinAfter"].get("actualCompleteCurrentRoleVerified") is True and
         receipt["actualPriorCurrentRootRejoinBefore"]["actualRoleRowsAuthorityPin"]==proof_pin(authority) and
         receipt["actualPriorCurrentRootRejoinAfter"]["actualRoleRowsAuthorityPin"]==proof_pin(authority),"role-current-derived-proof")
    v=receipt["actualRoleLedger"];m=receipt["actualDerivedRoleRowsManifest"];a=receipt["actualExplicitAliasManifest"]
    need(v["actualRoleLedgerKind"]=="derived" and v["actualCompleteCurrentRoleVerified"] is True and
         Path(v["actualLedgerPath"])==owned/(role+".sqlite") and Path(m["path"])==owned/(role+".raw-tree.jsonl") and
         Path(a["actualAliasManifestPath"])==owned/(role+".aliases.jsonl") and
         m["pin"]==authority["actualCompleteRowsJSONLPin"] and a["actualAliasManifestPin"]==authority["actualCompleteAliasesJSONLPin"] and
         a["actualAliasManifestRows"]==authority["actualCompleteAliases"] and
         type(a["actualAliasManifestRows"]) is int and 0<=a["actualAliasManifestRows"]<=DERIVED.MAX_ROWS and
         0<=A.pin(a["actualAliasManifestPin"])[0]<=DERIVED.ALIASCAP,"role-current-derived-proof")
    out={**v,"actualCompleteCurrentRoleVerified":False,"actualRoleRoot":authority["actualRoot"],"actualRoleRootStat9":stat9(authority["actualRootStat9"]),
             "actualRoleTreeRows":authority["actualCompleteRows"],"actualRoleRowsManifest":m,
             "actualRolePriorReceiptPin":proof_pin(receipt),"actualArtifactLeafKind":kind,
             "actualStockSdkProvider":False,"actualAllowedAliasEndpointRoles":allowed}
    verify=rejoin_role(owned,role,out,guard,d)
    need(verify["actualCompleteCurrentRoleVerified"] is True,"role-current-proof")
    return ({**out,"actualCompleteCurrentRoleVerified":True},a)
def role_caps(role,row):
    if row["actualRoleLedgerKind"]=="raw":
        need(role in M0.TARGET_ROLES+M0.OPTIONAL,"role-current-proof")
        return M0.ROLE_ENTRY_CAP.get(role,DIR_ENTRIES)+1,DB_CAP,MANIFEST_CAP
    need(row["actualRoleLedgerKind"]=="derived","role-current-proof")
    return DERIVED.MAX_ROWS,DERIVED.DBCAP,DERIVED.JSONCAP
def rejoin_role(owned,role,row,guard,d):
    role_name(role);tick(d);rt=Path(row["actualRoleRoot"]);rootst=stat9(row["actualRoleRootStat9"])
    maxrows,dbcap,manifestcap=role_caps(role,row)
    n=row["actualRoleTreeRows"];dbpath=Path(row["actualLedgerPath"]);dbpin=A.pin(row["actualLedgerPin"]);dbst=stat9(row["actualLedgerStat9"])
    need(type(n)is int and 1<=n<=maxrows and owned.is_absolute() and owned.resolve(strict=True)==owned and
        rt.is_absolute() and rt.resolve(strict=True)==rt and stat.S_ISDIR(rootst[2]) and not rootst[2]&0o222 and
        dbpath==owned/(role+".sqlite") and 0<dbpin[0]==dbst[6]<=dbcap,"role-current-root")
    dbfs=dbpath.lstat();need(sig(dbfs)==dbst and dbfs.st_blocks*512<=dbcap,"role-current-root")
    m=row["actualRoleRowsManifest"];mp=Path(m["path"])
    mst=stat9(m["stat9"]);mpin=A.pin(m["pin"])
    need(mp==owned/(role+".raw-tree.jsonl") and stat.S_ISREG(mst[2]) and mst[3]==1 and not mst[2]&0o222 and
         0<mpin[0]==mst[6]<=manifestcap,"role-current-proof")
    mfs=mp.lstat();need(sig(mfs)==mst and mfs.st_blocks*512<=manifestcap,"role-current-proof")
    pp,ms=path_pin(mp,manifestcap,d,guard)
    need(pp==m["pin"] and ms==m["stat9"],"role-current-proof")
    db=SealedDB(row,d,guard,True);rfd=None;count=0;files=dirs=links=0
    active_names=active_name_bytes=0
    try:
        need(db.c.execute("SELECT COUNT(*) FROM entries").fetchone()==(n,),"role-current-count")
        qp=db.c.execute("EXPLAIN QUERY PLAN "+CHILD_COUNT_SQL,("",))
        try:
            plan=qp.fetchmany(2);need(len(plan)==1 and len(plan[0])==4 and
                plan[0][3]=="SEARCH entries USING COVERING INDEX entries_children (parent=?)","role-current-count")
        finally:qp.close()
        rfd=os.open(rt,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
        need(sig(os.fstat(rfd))==rootst==sig(rt.lstat()),"role-current-root")
        def take(path):
            tick(d)
            r=decode_row(db.c.execute(SOURCE_SQL,(path,)).fetchone(),path)
            need(r is not None,"role-current-entry");return r
        def mark(k):
            nonlocal count,files,dirs,links
            count+=1;need(count<=n,"role-current-count")
            if k=="dir":dirs+=1
            elif k=="sym":links+=1
            else:files+=1
            if count%128==0:guard()
        def walk(fd,path,depth):
            nonlocal active_names,active_name_bytes
            need(depth<=MAX_ROLE_DEPTH,"role-current-depth")
            r=take(path);st=r["physical"]["stat9"]
            need(r["kind"]=="dir" and stat.S_ISDIR(st[2]) and not st[2]&0o222 and sig(os.fstat(fd))==st,"role-current-entry")
            mark("dir");children=name_bytes=0;seen=set()
            expected=db.c.execute(CHILD_COUNT_SQL,(path,)).fetchone()[0]
            need(type(expected)is int and 0<=expected<=DIR_ENTRIES,"role-current-count")
            try:
                with os.scandir(fd) as it:
                    for e in it:
                        tick(d);nm=e.name;need(len(rel(nm))==1 and nm not in seen,"role-current-count")
                        nb=len(nm.encode("utf8"))
                        need(children+1<=expected and name_bytes+nb<=DIR_NAME_BYTES and
                             active_names+1<=MAX_ACTIVE_LISTING_NAMES and active_name_bytes+nb<=MAX_ACTIVE_LISTING_NAME_BYTES,
                             "role-current-count")
                        seen.add(nm);children+=1;name_bytes+=nb;active_names+=1;active_name_bytes+=nb
                        sub=(path+"/"+nm).lstrip("/");rel(sub);v=take(sub);k=v["kind"];st2=v["physical"]["stat9"]
                        a=os.stat(nm,dir_fd=fd,follow_symlinks=False)
                        need(sig(a)==st2,"role-current-entry")
                        if k=="dir":
                            cf=os.open(nm,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=fd)
                            try:
                                need(sig(os.fstat(cf))==st2,"role-current-entry");walk(cf,sub,depth+1)
                                need(sig(os.fstat(cf))==st2==sig(os.stat(nm,dir_fd=fd,follow_symlinks=False)),"role-current-entry")
                            finally:os.close(cf)
                        else:
                            cf=os.open(nm,os.O_PATH|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=fd)
                            try:
                                need(sig(os.fstat(cf))==st2,"role-current-entry")
                                if k=="sym":
                                    need(stat.S_ISLNK(st2[2]) and os.readlink("",dir_fd=cf)==v["raw"],"role-current-link")
                                else:
                                    need(k in ("file","hard") and stat.S_ISREG(st2[2]) and not st2[2]&0o222 and
                                         v["pin"][0]==st2[6],"role-current-entry")
                                need(sig(os.fstat(cf))==st2==sig(os.stat(nm,dir_fd=fd,follow_symlinks=False)),"role-current-entry")
                            finally:os.close(cf)
                            mark(k)
                need(children==expected==len(seen) and sig(os.fstat(fd))==st,"role-current-entry")
            finally:
                active_names-=len(seen);active_name_bytes-=name_bytes
        walk(rfd,"",0)
        need(active_names==active_name_bytes==0 and count==n and count==dirs+files+links and sig(os.fstat(rfd))==rootst==sig(rt.lstat()) and rt.resolve(strict=True)==rt,
             "role-current-count")
        db.check(d);guard();tick(d)
        return {"actualCompleteCurrentRoleVerified":True,"actualRoleRootStat9":rootst,
                "actualCurrentLedgerPin":row["actualLedgerPin"],"actualCurrentRoleRowsManifestPin":pp,
                "actualCurrentRosterRows":count,"actualCurrentDirectoryRows":dirs,"actualCurrentFileOrHardlinkRows":files,
                "actualCurrentSymlinkRows":links,"actualSymlinkBodyTraversal":False,"actualNewMemberBytesHash":False}
    finally:
        if rfd is not None:os.close(rfd)
        db.close()
def rejoin_all(owned,rows,derived_manifests,guard,d,*,stock_install_context=None):
    # Same exact role/derived alias table that build_alias_ledger binds.
    role_policies(rows)
    need(("bazel-install" in rows)==(stock_install_context is not None),"role-current-stock-install-proof")
    if stock_install_context is not None:
        need(type(stock_install_context)is dict and set(stock_install_context)=={"job","plan","receipt","receipt_pin","terminal","authority","writer_receipt"},"role-current-stock-install-proof")
    need(owned.is_absolute() and owned.resolve(strict=True)==owned and owned.is_dir() and
         type(derived_manifests)is dict and set(derived_manifests)=={r for r,v in rows.items() if v["actualRoleLedgerKind"]=="derived"},
         "role-current-proof")
    binding=canonical({"roles":rows,"derivedManifests":derived_manifests})
    need(0<len(binding)<=M,"role-current-proof");p=[len(binding),hashlib.sha256(binding).hexdigest()]
    out={}
    for role,row in sorted(rows.items()):
        tick(d);guard()
        if role=="bazel-install":
            # Sole explicitly selected stock provider preserves launcher-owned mode/timestamps.
            # Other source and generated roles still use original readonly proof.
            from stock_install_provider_role import verify
            q=stock_install_context
            out[role]=verify(owned,row,q["job"],q["plan"],q["receipt"],q["receipt_pin"],q["terminal"],q["authority"],q["writer_receipt"],guard,d)
        else:out[role]=rejoin_role(owned,role,row,guard,d)
        if role in derived_manifests:
            a=derived_manifests[role];ap=Path(a["actualAliasManifestPath"])
            ast=stat9(a["actualAliasManifestStat9"]);apin=A.pin(a["actualAliasManifestPin"])
            need(ap==owned/(role+".aliases.jsonl") and stat.S_ISREG(ast[2]) and ast[3]==1 and not ast[2]&0o222 and
                 type(a["actualAliasManifestRows"]) is int and 0<=a["actualAliasManifestRows"]<=DERIVED.MAX_ROWS and
                 0<=apin[0]==ast[6]<=DERIVED.ALIASCAP,"role-current-proof")
            afs=ap.lstat();need(sig(afs)==ast and afs.st_blocks*512<=DERIVED.ALIASCAP,"role-current-proof")
            z,st=path_pin(ap,DERIVED.ALIASCAP,d,guard)
            need(z==a["actualAliasManifestPin"] and st==a["actualAliasManifestStat9"],"role-current-proof")
    need(canonical({"roles":rows,"derivedManifests":derived_manifests})==binding,"role-current-proof")
    guard();tick(d)
    return {"actualCompleteCurrentSealedRoleMaterialRejoin":True,"actualSealedRoleMaterialReceiptPin":p,
            "actualCurrentRoleProjection":out,"actualNoGraphPathOrNewProvider":True,
            "actualCompleteCurrentObservedRosterAndStatRejoin":True,"actualContinuousMutationOrMeasuredFitClaim":False}
