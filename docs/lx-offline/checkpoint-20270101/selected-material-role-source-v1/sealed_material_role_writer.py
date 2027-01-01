#!/usr/bin/env python3
"""Small derived role ledger from *already complete actual* physical rows.

For selected stock overlay and verified preowned host/installed source subsets.
Never read a graph artifact path; never create or infer source bytes/aliases.
The separately selected material controller supplies the authenticated complete
rows and actual current root rejoin with identical canonical row/alias pins.
"""
import hashlib,json,os,sqlite3,stat,time
from pathlib import Path
import aquery_inspector as A
import same_run_material_acquisition as M0
from target_raw_material_ledger import path_pin,fsync_sealed_file
M=1024*1024;DBCAP=32*M;JSONCAP=32*M;ALIASCAP=16*M;RESERVE=128*M
MAX_ROWS=20000;ROW_CAP=16384
SCHEMA="CREATE TABLE entries(path TEXT PRIMARY KEY COLLATE BINARY,parent TEXT NOT NULL,name TEXT NOT NULL,kind TEXT NOT NULL,explicit INTEGER NOT NULL,sz INTEGER,sha TEXT,raw TEXT,target TEXT,st TEXT) WITHOUT ROWID"
def need(c,code):A.need(c,code)
def canonical(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def tick(d):need(type(d) is int and time.monotonic_ns()<=d,"role-ledger-deadline")
def stat9(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def sig(s):need(type(s) is list and len(s)==9 and all(type(x)is int for x in s),"role-ledger-row");return s
def rel(p,root=False):
    if root and p=="":return ()
    try:parts=M0.safe_rel(p,None)
    except M0.Hold:raise A.Hold("role-ledger-path") from None
    need(parts and "/".join(parts)==p,"role-ledger-path");return parts
def role_name(v):need(type(v)is str and __import__("re").fullmatch(r"[A-Za-z0-9_.-]{1,80}",v),"role-ledger-name");return v
def link_text(v):
    need(type(v)is str and "\0" not in v and 0<len(v.encode("utf8"))<4096,"role-ledger-alias")
    return v
def validate_row(r):
    need(type(r)is dict and set(r)=={"path","kind","explicit","pin","rawLink","relativeTarget","physicalIdentity"} and type(r["explicit"])is bool,
         "role-ledger-row")
    p=rel(r["path"],True);k=r["kind"];q=r["physicalIdentity"]
    need(type(q)is dict and set(q)=={"stat9","actualResolvedRelative","actualResolvedStat9"},"role-ledger-row")
    st=sig(q["stat9"])
    if k in ("file","hard"):
        z=A.pin(r["pin"]);need(p and stat.S_ISREG(st[2]) and z[0]==st[6] and
             q["actualResolvedRelative"] is None and q["actualResolvedStat9"] is None,"role-ledger-row")
        if k=="hard":
            need(r["explicit"] and st[3]>=2 and rel(r["relativeTarget"])!=p,"role-ledger-row")
            link_text(r["rawLink"])
        else:need(r["rawLink"] is None and r["relativeTarget"] is None,"role-ledger-row")
    elif k=="dir":
        need(stat.S_ISDIR(st[2]) and r["pin"] is None and r["rawLink"] is None and r["relativeTarget"] is None and
             q["actualResolvedRelative"] is None and q["actualResolvedStat9"] is None,"role-ledger-row")
    elif k=="sym":
        need(p and r["explicit"] and stat.S_ISLNK(st[2]) and r["pin"] is None and
             type(r["relativeTarget"])is str and type(q["actualResolvedRelative"])is str and
             r["relativeTarget"]==q["actualResolvedRelative"],"role-ledger-row")
        need(len(link_text(r["rawLink"]).encode("utf8"))==st[6],"role-ledger-alias")
        rel(q["actualResolvedRelative"],True)
        dst=sig(q["actualResolvedStat9"]);need(stat.S_ISDIR(dst[2]) or stat.S_ISREG(dst[2]),"role-ledger-alias")
    else:raise A.Hold("role-ledger-row")
    return p,k,st
def check_alias(row,r,role):
    need(type(r)is dict and set(r)=={"logicalRole","logicalRelative","physicalRole","physicalRelative","aliasKind","rawLink","actualAliasStat9","actualResolvedStat9"} and
         r["logicalRole"]==role and r["logicalRelative"]==row["path"] and r["rawLink"]==row["rawLink"] and
         r["physicalRelative"]==row["physicalIdentity"]["actualResolvedRelative"] and
         sig(r["actualAliasStat9"])==row["physicalIdentity"]["stat9"] and sig(r["actualResolvedStat9"])==row["physicalIdentity"]["actualResolvedStat9"],
         "role-ledger-alias")
    role_name(r["physicalRole"]);rel(r["physicalRelative"],True);mode=r["actualResolvedStat9"][2]
    need((r["aliasKind"]=="directory-prefix" and stat.S_ISDIR(mode)) or
         (r["aliasKind"]=="regular-leaf" and stat.S_ISREG(mode)),"role-ledger-alias")
def write_role(owned,role,root,rows,aliases,authority,rejoin,guard,d,reserved_bytes):
    need(reserved_bytes==RESERVE and owned.is_absolute() and owned.resolve(strict=True)==owned and owned.is_dir() and
         root.is_absolute() and root.resolve(strict=True)==root and root.is_dir(),"role-ledger-scope")
    role_name(role);rootstat=sig(authority["actualRootStat9"]);rowpin=A.pin(authority["actualCompleteRowsJSONLPin"]);aliaspin=A.pin(authority["actualCompleteAliasesJSONLPin"])
    need(authority["actualRoot"]==str(root) and type(authority["actualCompleteRows"]) is int and 1<=authority["actualCompleteRows"]<=MAX_ROWS and
         type(authority["actualCompleteAliases"]) is int and 0<=authority["actualCompleteAliases"]<=MAX_ROWS and
         0<rowpin[0]<=JSONCAP and 0<=aliaspin[0]<=ALIASCAP and stat9(root.lstat())==rootstat,
         "role-ledger-authority")
    ab=canonical(authority);need(0<len(ab)<=M,"role-ledger-authority");apin=[len(ab),hashlib.sha256(ab).hexdigest()]
    def current():
        tick(d);v=rejoin(d);need(type(v)is dict and v.get("actualCompleteCurrentRoleVerified") is True and
             v.get("actualRoleRowsAuthorityPin")==apin and root.resolve(strict=True)==root and stat9(root.lstat())==rootstat,"role-ledger-rejoin");return v
    before=current();dbpath=owned/(role+".sqlite");mp=owned/(role+".raw-tree.jsonl");al=owned/(role+".aliases.jsonl")
    need(all(not os.path.lexists(p) for p in (dbpath,mp,al,Path(str(dbpath)+"-journal"),Path(str(dbpath)+"-wal"),Path(str(dbpath)+"-shm"))),"role-ledger-fresh")
    f=os.open(dbpath,os.O_RDWR|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600);db=None
    try:
        st=os.fstat(f);di=(st.st_dev,st.st_ino);db=sqlite3.connect(str(dbpath),timeout=0.0,isolation_level=None)
    finally:os.close(f)
    def dbguard():
        tick(d);a=dbpath.lstat();need(dbpath.resolve(strict=True)==dbpath and (a.st_dev,a.st_ino)==di and stat.S_ISREG(a.st_mode) and a.st_nlink==1 and a.st_uid==os.getuid() and a.st_size<=DBCAP and
             a.st_blocks*512<=DBCAP and all(not os.path.lexists(Path(str(dbpath)+x)) for x in ("-wal","-shm")),"role-ledger-cap")
        j=Path(str(dbpath)+"-journal")
        if os.path.lexists(j):
            q=j.lstat();need(stat.S_ISREG(q.st_mode) and q.st_nlink==1 and q.st_uid==os.getuid() and q.st_size<=DBCAP+M and (a.st_blocks+q.st_blocks)*512<=2*DBCAP+M,"role-ledger-cap")
        guard()
    rr=aa=0;rn=an=0;rh=hashlib.sha256();ah=hashlib.sha256();prev=None;it=iter(aliases);end_aliases=object()
    try:
        dbguard()
        for q in ("PRAGMA page_size=4096","PRAGMA cache_size=-2048","PRAGMA mmap_size=0","PRAGMA temp_store=MEMORY","PRAGMA trusted_schema=OFF","PRAGMA synchronous=FULL"):db.execute(q)
        need(db.execute("PRAGMA journal_mode=DELETE").fetchone()==("delete",) and
             db.execute("PRAGMA max_page_count="+str(DBCAP//4096)).fetchone()==(DBCAP//4096,),"role-ledger-profile")
        db.execute(SCHEMA);db.execute("CREATE INDEX entries_children ON entries(parent COLLATE BINARY,name COLLATE BINARY)")
        for sql,args in (("SELECT kind FROM entries WHERE path=?",("",)),("SELECT COUNT(*) FROM entries",())):
            plan=db.execute("EXPLAIN QUERY PLAN "+sql,args).fetchall()
            need(plan and all("TEMP B-TREE" not in str(x).upper() for x in plan),"role-ledger-profile")
        db.execute("BEGIN IMMEDIATE")
        mf=os.open(mp,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
        try:af=os.open(al,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
        except BaseException:os.close(mf);raise
        with os.fdopen(mf,"wb") as fo,os.fdopen(af,"wb") as fa:
            def sample():
                fo.flush();fa.flush()
                for f,p,n,cap in ((fo,mp,rn,JSONCAP),(fa,al,an,ALIASCAP)):
                    a=os.fstat(f.fileno());need(stat9(a)==stat9(p.lstat()) and a.st_nlink==1 and a.st_size==n and a.st_blocks*512<=cap,"role-ledger-cap")
                dbguard()
            for r in rows:
                tick(d);parts,k,st=validate_row(r);path=r["path"];need((prev is None and path=="" and k=="dir" and st==rootstat) or
                      (prev is not None and path>prev and parts),"role-ledger-order");prev=path
                if parts:
                    parent="/".join(parts[:-1]);need(db.execute("SELECT kind FROM entries WHERE path=?",(parent,)).fetchone()==("dir",),"role-ledger-parent")
                z=r["pin"];b=canonical(r)+b"\n";rn+=len(b);rr+=1
                need(rr<=authority["actualCompleteRows"] and rn<=rowpin[0] and len(b)<=ROW_CAP,"role-ledger-cap")
                need(fo.write(b)==len(b),"role-ledger-write");rh.update(b)
                db.execute("INSERT INTO entries VALUES(?,?,?,?,?,?,?,?,?,?)",(path,"/".join(parts[:-1]),parts[-1] if parts else "",k,int(r["explicit"]),None if z is None else z[0],None if z is None else z[1],r["rawLink"],r["relativeTarget"],canonical(r["physicalIdentity"]).decode("ascii")))
                if k=="sym":
                    a=next(it,end_aliases);need(a is not end_aliases,"role-ledger-roster");check_alias(r,a,role);b=canonical(a)+b"\n";an+=len(b);aa+=1
                    need(aa<=authority["actualCompleteAliases"] and an<=aliaspin[0] and len(b)<=ROW_CAP,"role-ledger-cap")
                    need(fa.write(b)==len(b),"role-ledger-write");ah.update(b)
                dbguard()
                if rr%128==0:sample();db.execute("COMMIT");dbguard();db.execute("BEGIN IMMEDIATE")
            need(next(it,end_aliases) is end_aliases and rr==authority["actualCompleteRows"] and aa==authority["actualCompleteAliases"] and
                 [rn,rh.hexdigest()]==rowpin and [an,ah.hexdigest()]==aliaspin,"role-ledger-roster")
            sample();os.fsync(fo.fileno());os.fsync(fa.fileno());sample()
        db.execute("COMMIT");dbguard();need(db.execute("SELECT COUNT(*) FROM entries").fetchone()==(rr,),"role-ledger-roster")
    finally:
        if db is not None:db.close()
    outs=[]
    for q,cap,expect in ((dbpath,DBCAP,None),(mp,JSONCAP,rowpin),(al,ALIASCAP,aliaspin)):
        q.chmod(0o400);alloc=fsync_sealed_file(q,cap,d);p,st=path_pin(q,cap,d,guard)
        need(expect is None or p==expect,"role-ledger-rejoin");outs.append((p,st,alloc))
    need(not any(os.path.lexists(Path(str(dbpath)+x)) for x in ("-journal","-wal","-shm")) and sum(max(p[0],a) for p,st,a in outs)<=RESERVE,"role-ledger-cap")
    fd=os.open(owned,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        a=stat9(os.fstat(fd));need(a==stat9(owned.lstat()),"role-ledger-rejoin");os.fsync(fd)
        need(a==stat9(os.fstat(fd))==stat9(owned.lstat()),"role-ledger-rejoin")
    finally:os.close(fd)
    after=current();guard();tick(d)
    return {"actualRoleLedger":{"actualLedgerPath":str(dbpath),"actualLedgerPin":outs[0][0],"actualLedgerStat9":outs[0][1],
                                "actualRoleLedgerKind":"derived","actualCompleteCurrentRoleVerified":True},
            "actualDerivedRoleRowsManifest":{"path":str(mp),"pin":outs[1][0],"stat9":outs[1][1]},
            "actualExplicitAliasManifest":{"actualAliasManifestPath":str(al),"actualAliasManifestPin":outs[2][0],"actualAliasManifestStat9":outs[2][1],"actualAliasManifestRows":aa},
            "actualRoleRowsAuthorityPin":apin,"actualPriorCurrentRootRejoinBefore":before,"actualPriorCurrentRootRejoinAfter":after,
            "actualRetainedLogicalBytes":sum(p[0] for p,st,a in outs),"actualRetainedChargedBytes":sum(max(p[0],a) for p,st,a in outs),
            "actualNoGraphPathOrNewProvider":True,"actualContinuousQuotaOrMeasuredFitClaim":False}
