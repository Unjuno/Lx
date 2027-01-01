#!/usr/bin/env python3
"""Before-analysis exact aggregate sparse alias SQLite material index.

Only complete same-run authenticated source/derived role ledgers and actual
canonical alias manifests. No graph-derived paths, no new providers, no
compiler or source acquisition. Existing total disk envelope must charge the
single active reserve below. Partial output never consumable.
"""
import hashlib,json,os,re,sqlite3,stat,time
from pathlib import Path
from aquery_logical_point_lookup import (SealedDB,decode_row,rel,role_name,stat9,canonical,tick,need,
    role_policies,role_policy_pin,alias_endpoint,indexed_plan,SOURCE_SQL,SYMS_SQL,ALIAS_SQL)
import aquery_inspector as A
from target_raw_material_ledger import path_pin,fsync_sealed_file
M=1024*1024
CAP=128*M;RESERVE=2*CAP+M;ROWS=500000;ROW_CAP=16384
SCHEMA="CREATE TABLE aliases(source_role TEXT NOT NULL,path TEXT NOT NULL,target_role TEXT NOT NULL,target_path TEXT NOT NULL,raw TEXT NOT NULL,relative_target TEXT NOT NULL,source_stat TEXT NOT NULL,target_stat TEXT NOT NULL,target_kind TEXT NOT NULL,explicit INTEGER NOT NULL,PRIMARY KEY(source_role,path)) WITHOUT ROWID"
def read_alias_rows(info,role,d):
    path=Path(info["actualAliasManifestPath"]);p=A.pin(info["actualAliasManifestPin"]);ss=stat9(info["actualAliasManifestStat9"])
    need(path.is_absolute() and path.resolve(strict=True)==path and stat.S_ISREG(ss[2]) and ss[3]==1 and not ss[2]&0o222 and
         0<=p[0]<=32*M and p[0]==ss[6] and list(os_stat9(path.lstat()))==ss,"logical-material-alias-manifest")
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC);h=hashlib.sha256();size=count=0;prev=None
    with os.fdopen(fd,"rb") as f:
        need(list(os_stat9(os.fstat(f.fileno())))==ss,"logical-material-alias-manifest")
        while True:
            tick(d);b=f.readline(ROW_CAP+1)
            if not b:break
            size+=len(b);count+=1;need(size<=p[0] and len(b)<=ROW_CAP and b.endswith(b"\n") and count<=ROWS,"logical-material-alias-manifest")
            r=json.loads(b[:-1].decode("ascii"),object_pairs_hook=A.unique_obj)
            need(type(r) is dict and set(r)=={"logicalRole","logicalRelative","physicalRole","physicalRelative","aliasKind","rawLink","actualAliasStat9","actualResolvedStat9"} and
                 canonical(r)+b"\n"==b and r["logicalRole"]==role,"logical-material-alias-manifest")
            q=rel(r["logicalRelative"]);need(prev is None or q>prev,"logical-material-alias-order");prev=q;h.update(b)
            yield r
        need([size,h.hexdigest()]==p and count==info["actualAliasManifestRows"] and
             list(os_stat9(os.fstat(f.fileno())))==ss==list(os_stat9(path.lstat())),"logical-material-alias-manifest")
def os_stat9(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def alias_value(role,row,derived,lookup,policy):
    need(row["kind"]=="sym" and row["explicit"]==1,"logical-material-alias")
    ph=row["physical"];tr=role;tp=rel(ph["actualResolvedRelative"],True)
    if derived is not None:
        d=derived;tr=role_name(d["physicalRole"])
        need(d["logicalRole"]==role and d["logicalRelative"]==row["path"] and d["physicalRelative"]==tp and
             d["rawLink"]==row["raw"] and stat9(d["actualAliasStat9"])==ph["stat9"] and
             stat9(d["actualResolvedStat9"])==ph["actualResolvedStat9"],"logical-material-alias-manifest")
    alias_endpoint(policy,role,tr);target=lookup(tr,tp)
    need(target is not None and target["kind"] in ("dir","file","hard") and target["physical"]["stat9"]==ph["actualResolvedStat9"],
         "logical-material-alias")
    if derived is not None:need(derived["aliasKind"]==("directory-prefix" if target["kind"]=="dir" else "regular-leaf"),"logical-material-alias-manifest")
    return (role,row["path"],tr,tp,row["raw"],row["target"],canonical(ph["stat9"]).decode("ascii"),
            canonical(target["physical"]["stat9"]).decode("ascii"),target["kind"],1)
def build_alias_ledger(owned,roles,derived_manifests,selected_scope,current_material_rejoin,guard,d,reserved_bytes):
    need(selected_scope is True and reserved_bytes==RESERVE and owned.is_absolute() and owned.resolve(strict=True)==owned and owned.is_dir() and
         type(roles) is dict and 1<=len(roles)<=64 and type(derived_manifests) is dict and set(derived_manifests)<=set(roles),
         "logical-material-authority")
    policy=role_policies(roles);policy_pin=role_policy_pin(policy)
    binding=canonical({"roles":roles,"derivedManifests":derived_manifests})
    need(0<len(binding)<=M,"logical-material-authority");mp=[len(binding),hashlib.sha256(binding).hexdigest()]
    before=current_material_rejoin(d)
    need(type(before) is dict and before.get("actualCompleteCurrentSealedRoleMaterialRejoin") is True and
         before.get("actualSealedRoleMaterialReceiptPin")==mp,"logical-material-authority")
    path=owned/"authorized-sparse-aliases.sqlite"
    def no_sidecar():
        need(all(not os.path.lexists(Path(str(path)+x)) for x in ("-wal","-shm")),"logical-material-alias-ledger")
    need(not os.path.lexists(path) and not os.path.lexists(Path(str(path)+"-journal")),"logical-material-alias-ledger");no_sidecar()
    tables={};db=None;held=None;N=0
    def charge():
        tick(d);no_sidecar();a=path.lstat()
        need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and a.st_uid==os.getuid() and
             (a.st_dev,a.st_ino)==held and a.st_size<=CAP and a.st_blocks*512<=CAP,"logical-material-alias-cap")
        j=Path(str(path)+"-journal")
        if os.path.lexists(j):
            x=j.lstat();need(stat.S_ISREG(x.st_mode) and x.st_nlink==1 and x.st_size<=CAP+M and
                             (x.st_blocks+a.st_blocks)*512<=RESERVE,"logical-material-alias-cap")
        guard()
    try:
        seen=set()
        for role,r in sorted(roles.items()):
            role_name(role);q=Path(r["actualLedgerPath"]);need(q not in seen,"logical-material-authority");seen.add(q)
            need(q.is_relative_to(owned) and q!=owned and r["actualCompleteCurrentRoleVerified"] is True and
                 (r["actualRoleLedgerKind"]=="derived")== (role in derived_manifests) and
                 r["actualRoleLedgerKind"] in ("raw","derived"),"logical-material-authority")
            tables[role]=SealedDB(r,d,guard,True)
            indexed_plan(tables[role].c,SYMS_SQL,("",))
        def lookup(role,p):
            need(role in tables,"logical-material-role");tick(d)
            return decode_row(tables[role].c.execute(SOURCE_SQL,(p,)).fetchone(),p)
        f=os.open(path,os.O_RDWR|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
        try:
            z=os.fstat(f);held=(z.st_dev,z.st_ino);db=sqlite3.connect(str(path),timeout=0.0,isolation_level=None);charge()
        finally:os.close(f)
        for q in ("PRAGMA page_size=4096","PRAGMA cache_size=-4096","PRAGMA mmap_size=0","PRAGMA temp_store=MEMORY","PRAGMA trusted_schema=OFF","PRAGMA synchronous=FULL"):db.execute(q)
        need(db.execute("PRAGMA journal_mode=DELETE").fetchone()==("delete",) and db.execute("PRAGMA max_page_count="+str(CAP//4096)).fetchone()==(CAP//4096,),"logical-material-alias-profile")
        db.execute(SCHEMA)
        indexed_plan(db,ALIAS_SQL,("",""))
        db.execute("BEGIN IMMEDIATE")
        for role,tab in sorted(tables.items()):
            last="";it=None
            if role in derived_manifests:
                info=derived_manifests[role];q=Path(info["actualAliasManifestPath"])
                need(q.is_relative_to(owned) and q!=owned and type(info["actualAliasManifestRows"]) is int and 0<=info["actualAliasManifestRows"]<=ROWS,
                     "logical-material-authority")
                it=read_alias_rows(info,role,d)
            try:
                while True:
                    tick(d);v=tab.c.execute(SYMS_SQL,(last,)).fetchone()
                    if v is None:break
                    last=v[0];row=decode_row(v,last)
                    x=None if it is None else next(it,None)
                    need(it is None or x is not None,"logical-material-alias-manifest")
                    val=alias_value(role,row,x,lookup,policy);N+=1;need(N<=ROWS,"logical-material-alias-cap")
                    db.execute("INSERT INTO aliases VALUES(?,?,?,?,?,?,?,?,?,?)",val);charge()
                    if N%256==0:db.execute("COMMIT");charge();db.execute("BEGIN IMMEDIATE")
                if it is not None:need(next(it,None) is None,"logical-material-alias-manifest")
            finally:
                if it is not None:it.close()
            tab.check(d)
        db.execute("COMMIT");charge();need(db.execute("SELECT COUNT(*) FROM aliases").fetchone()==(N,),"logical-material-alias-roster")
        db.close();db=None;need(not os.path.lexists(Path(str(path)+"-journal")),"logical-material-alias-ledger");no_sidecar()
        path.chmod(0o400);blocks=fsync_sealed_file(path,CAP,d);p,ss=path_pin(path,CAP,d,guard)
        after=current_material_rejoin(d);need(type(after) is dict and after.get("actualCompleteCurrentSealedRoleMaterialRejoin") is True and
         after.get("actualSealedRoleMaterialReceiptPin")==mp,"logical-material-authority")
        tick(d);guard()
        return {"actualAuthorizedSparseAliasLedger":{"actualLedgerPath":str(path),"actualLedgerPin":p,"actualLedgerStat9":ss},
                "actualCompleteAuthorizedSparseAliasMapVerified":True,"actualBoundAliasRolePolicyPin":policy_pin,
                "actualAliasLedgerRows":N,"actualAliasLedgerAllocatedBytes":blocks,
                "actualAliasLedgerChargedBytes":max(p[0],blocks),"actualBoundSealedRoleMaterialReceiptPin":mp,"actualPriorMaterialRejoinBefore":before,"actualPriorMaterialRejoinAfter":after,
                "actualNoGraphPathOrNewProvider":True,"actualContinuousQuotaOrMeasuredFitClaim":False}
    finally:
        if db is not None:db.close()
        for q in tables.values():q.close()
