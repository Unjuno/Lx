#!/usr/bin/env python3
"""Large public target raw source ledger, distinct from stock host V2.

This source is inactive. It is for a separately selected one-run target
material acquisition only: authenticated tar stream + exact raw directory
roster, checked file bytes, retained hardlinks, symlink text and canonical
endpoint. Disk-backed unique rows instead of a 400k-entry Python dictionary.
No target build, subprocess, network operation here, fake repo, cache reuse
or claim of measured allocation/AS fit. Caller retains old acquisition guard.
"""
import hashlib,json,os,re,sqlite3,stat,time
from pathlib import Path
import same_run_material_acquisition as A
M=A.M;G=A.G
DB_CAP=256*M;MANIFEST_CAP=256*M;PAGE=4096;BATCH=256
ROW_CAP=8192;DIR_NAME_BYTES=4*M;DIR_ENTRIES=20000
ENTRY_SELECT="SELECT path,parent,name,kind,explicit,sz,sha,raw,target,st FROM entries"
GET_SQL=ENTRY_SELECT+' WHERE path=?'
LINK_SQL=ENTRY_SELECT+" WHERE path>? AND kind IN ('sym','hard') ORDER BY path LIMIT 1"
CHILD_SQL=ENTRY_SELECT+' WHERE parent=? AND name>? ORDER BY name COLLATE BINARY LIMIT 1'
ALL_SQL=ENTRY_SELECT+' ORDER BY path'
CHILD_COUNT_SQL="SELECT COUNT(*) FROM entries WHERE parent=? AND path<>''"
def need(c,code):A.need(c,code)
def tick(d):A.tick(d)
def pin_bytes(b):return [len(b),hashlib.sha256(b).hexdigest()]
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def key(rel):
    need(type(rel) is tuple and len(rel)<=64 and (not rel or A.safe_rel("/".join(rel),None)==rel),"material-ledger-path")
    return "/".join(rel)
def path_pin(path,cap,d,guard):
    need(path.is_absolute() and path.resolve(strict=True)==path,"material-ledger-path")
    a=path.lstat();need(stat.S_ISREG(a.st_mode) and 0<=a.st_size<=cap,"material-ledger-file")
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC);h=hashlib.sha256();n=0
    with os.fdopen(fd,"rb") as f:
        need(A.identity(a)==A.identity(os.fstat(f.fileno())),"material-ledger-rejoin")
        while True:
            tick(d);b=f.read(M)
            if not b:break
            n+=len(b);need(n<=a.st_size,"material-ledger-cap");h.update(b);guard()
        need(n==a.st_size and A.identity(a)==A.identity(os.fstat(f.fileno()))==A.identity(path.lstat()),"material-ledger-rejoin")
    return [n,h.hexdigest()],A.identity(a)
def fsync_sealed_file(path,cap,d):
    tick(d);a=path.lstat();need(path.resolve(strict=True)==path and stat.S_ISREG(a.st_mode) and a.st_nlink==1 and
         not a.st_mode&0o222 and 0<=a.st_size<=cap and a.st_blocks*512<=cap,"material-ledger-cap")
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        need(A.identity(a)==A.identity(os.fstat(fd)),"material-ledger-rejoin");os.fsync(fd)
        b=os.fstat(fd);need(A.identity(a)==A.identity(b)==A.identity(path.lstat()) and a.st_blocks==b.st_blocks,"material-ledger-rejoin")
    finally:os.close(fd)
    tick(d);return a.st_blocks*512
class Ledger:
    """Fresh private-to-run bounded SQLite scratch, no persistent cache."""
    def __init__(self,path,role,guard,d):
        need(role in A.TARGET_ROLES+A.OPTIONAL and
             path.is_absolute() and path.parent.resolve(strict=True)==path.parent and not os.path.lexists(path) and
             not os.path.lexists(Path(str(path)+"-journal")) and not os.path.lexists(Path(str(path)+"-wal")) and
             not os.path.lexists(Path(str(path)+"-shm")),"material-ledger-root")
        self.path=path;self.role=role;self.guard=guard;self.d=d;self.count=0;self.pending=0;self.db=None
        self.cap=A.ROLE_ENTRY_CAP.get(role,DIR_ENTRIES);self.filecap=512*M if role=='sdk34' else A.FILE_CAP
        fd=os.open(path,os.O_RDWR|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
        try:
            st=os.fstat(fd);self.id=(st.st_dev,st.st_ino)
            self.db=sqlite3.connect(str(path),timeout=0.0,isolation_level=None)
            self.check_disk()
            for q in ("PRAGMA page_size=4096","PRAGMA cache_size=-4096","PRAGMA mmap_size=0","PRAGMA temp_store=MEMORY",
                      "PRAGMA trusted_schema=OFF","PRAGMA synchronous=FULL"):
                self.db.execute(q)
            need(self.db.execute("PRAGMA journal_mode=DELETE").fetchone()==("delete",),"material-ledger-profile")
            need(self.db.execute("PRAGMA max_page_count="+str(DB_CAP//PAGE)).fetchone()==(DB_CAP//PAGE,),"material-ledger-cap")
            need(self.db.execute("PRAGMA page_size").fetchone()==(PAGE,) and self.db.execute("PRAGMA mmap_size").fetchone()==(0,),
                 "material-ledger-profile")
            self.db.execute("CREATE TABLE entries(path TEXT PRIMARY KEY COLLATE BINARY,parent TEXT NOT NULL,name TEXT NOT NULL,kind TEXT NOT NULL,explicit INTEGER NOT NULL,sz INTEGER,sha TEXT,raw TEXT,target TEXT,st TEXT) WITHOUT ROWID")
            self.db.execute("CREATE INDEX entries_children ON entries(parent COLLATE BINARY,name COLLATE BINARY)")
            self.db.execute("INSERT INTO entries VALUES('', '', '', 'dir',1,NULL,NULL,NULL,NULL,NULL)")
            for q,args in ((GET_SQL,("",)),(LINK_SQL,("",)),(CHILD_SQL,("","")),(ALL_SQL,()),(CHILD_COUNT_SQL,("",))):
                rows=self.db.execute("EXPLAIN QUERY PLAN "+q,args).fetchall()
                need(1<=len(rows)<=16 and all("TEMP B-TREE" not in str(x).upper() for x in rows),"material-ledger-profile")
            self.db.execute("BEGIN IMMEDIATE")
        except BaseException:
            if self.db is not None:self.db.close()
            raise
        finally:os.close(fd)
    def check_disk(self):
        tick(self.d);a=self.path.lstat()
        need(self.path.resolve(strict=True)==self.path and stat.S_ISREG(a.st_mode) and a.st_nlink==1 and a.st_uid==os.getuid() and
             (a.st_dev,a.st_ino)==self.id and 0<=a.st_size<=DB_CAP,"material-ledger-cap")
        j=Path(str(self.path)+"-journal")
        if os.path.lexists(j):
            s=j.lstat()
            need(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_uid==os.getuid() and s.st_size<=DB_CAP+M and
                 (s.st_blocks+a.st_blocks)*512<=2*DB_CAP+M,"material-ledger-cap")
        else:need(a.st_blocks*512<=DB_CAP,"material-ledger-cap")
        need(not os.path.lexists(Path(str(self.path)+"-wal")) and not os.path.lexists(Path(str(self.path)+"-shm")),"material-ledger-profile")
        self.guard()
    def touch(self):
        self.pending+=1;self.check_disk()
        if self.pending>=BATCH:
            self.db.execute("COMMIT");self.check_disk()
            self.db.execute("BEGIN IMMEDIATE");self.pending=0
    def get(self,p):
        return self.db.execute(GET_SQL,(p,)).fetchone()
    def parent_dirs(self,rel):
        for n in range(1,len(rel)):
            p=key(rel[:n]);row=self.get(p)
            if row is None:
                self.count+=1;need(self.count<=self.cap,"material-ledger-cap")
                self.db.execute("INSERT INTO entries VALUES(?,?,?,?,?,?,?,?,?,NULL)",(p,key(rel[:n-1]),rel[n-1],"dir",0,None,None,None,None));self.touch()
            else:need(row[3]=="dir","material-ledger-path")
    def insert(self,rel,kind,explicit=True,raw=None,target=None):
        p=key(rel);need(p and kind in ("dir","file","sym","hard"),"material-ledger-path")
        self.parent_dirs(rel);row=self.get(p)
        if row is not None:
            need(kind==row[3]=="dir" and explicit and row[4]==0,"material-ledger-duplicate")
            self.db.execute("UPDATE entries SET explicit=1 WHERE path=?",(p,))
        else:
            self.count+=1;need(self.count<=self.cap,"material-ledger-cap")
            self.db.execute("INSERT INTO entries VALUES(?,?,?,?,?,?,?,?,?,NULL)",
                (p,key(rel[:-1]),rel[-1],kind,int(explicit),None,None,raw,target))
        self.touch()
    def file_pin(self,rel,pin):
        p=key(rel);row=self.get(p)
        need(row is not None and row[3] in ("file","hard") and row[5] is None and
             type(pin) is list and len(pin)==2 and type(pin[0]) is int and 0<=pin[0]<=self.filecap and
             re.fullmatch(r"[0-9a-f]{64}",pin[1]),"material-ledger-file")
        self.db.execute("UPDATE entries SET sz=?,sha=? WHERE path=?",(pin[0],pin[1],p));self.touch()
    def links(self):
        last=""
        while True:
            tick(self.d)
            row=self.db.execute(LINK_SQL,(last,)).fetchone()
            if row is None:break
            last=row[0];yield row
    def child_rows(self,p):
        # Keyset iteration avoids an active SELECT cursor during recursive
        # updates and bounded commits. Parent/name index, no temp sort.
        name=""
        while True:
            row=self.db.execute(CHILD_SQL,(p,name)).fetchone()
            if row is None:break
            name=row[2];yield row
    def record_stat(self,p,v):
        self.db.execute("UPDATE entries SET st=? WHERE path=?",(canon(v).decode("ascii"),p));self.touch()
    def flush(self):
        self.db.execute("COMMIT");self.check_disk();self.pending=0
    def close(self):
        if self.db is not None:self.db.close();self.db=None
    def finalize(self,manifest,d):
        self.flush()
        need(manifest.parent.resolve(strict=True)==manifest.parent and not os.path.lexists(manifest),"material-ledger-root")
        h=hashlib.sha256();size=0;count=0
        fd=os.open(manifest,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
        with os.fdopen(fd,"wb") as out:
            initial=os.fstat(out.fileno());mid=(initial.st_dev,initial.st_ino)
            def manifest_sample():
                out.flush();v=os.fstat(out.fileno());cur=manifest.lstat()
                need((v.st_dev,v.st_ino)==mid and A.identity(v)==A.identity(cur) and v.st_size==size and
                     v.st_blocks*512<=MANIFEST_CAP and stat.S_ISREG(v.st_mode) and v.st_nlink==1,
                     "material-ledger-cap")
                self.check_disk();return v.st_blocks*512
            for row in self.db.execute(ALL_SQL):
                tick(d);need(row[9] is not None,"material-ledger-unsealed")
                p,_,_,kind,explicit,sz,sha,raw,target,s=row;sig=json.loads(s)
                b=canon({"path":p,"kind":kind,"explicit":bool(explicit),"pin":None if sha is None else [sz,sha],
                         "rawLink":raw,"relativeTarget":target,"physicalIdentity":sig})+b"\n"
                size+=len(b);count+=1;need(len(b)<=ROW_CAP and size<=MANIFEST_CAP and count<=self.cap+1,"material-ledger-cap")
                need(out.write(b)==len(b),"material-ledger-write");h.update(b)
                if count%BATCH==0:manifest_sample()
            manifest_blocks=manifest_sample();os.fsync(out.fileno());need(manifest_sample()==manifest_blocks,"material-ledger-rejoin")
        need(count==self.count+1,"material-ledger-roster")
        manifest.chmod(0o400);manifest_blocks=fsync_sealed_file(manifest,MANIFEST_CAP,d);mp,ms=path_pin(manifest,MANIFEST_CAP,d,self.guard)
        need(mp==[size,h.hexdigest()],"material-ledger-rejoin")
        self.close();self.path.chmod(0o400);db_blocks=fsync_sealed_file(self.path,DB_CAP,d);dbpin,dbstat=path_pin(self.path,DB_CAP,d,self.guard)
        need(not os.path.lexists(Path(str(self.path)+"-journal")) and not os.path.lexists(Path(str(self.path)+"-wal")) and
             not os.path.lexists(Path(str(self.path)+"-shm")),"material-ledger-release")
        fd=os.open(self.path.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
        try:
            a=A.identity(os.fstat(fd));need(a==A.identity(self.path.parent.lstat()),"material-ledger-rejoin")
            os.fsync(fd);need(a==A.identity(os.fstat(fd))==A.identity(self.path.parent.lstat()),"material-ledger-rejoin")
        finally:os.close(fd)
        tick(d);self.guard()
        return {"actualSealedRawTreeManifestPin":mp,"actualSealedRawTreeManifestStat9":ms,
                "actualSealedRawTreeRows":count,"actualSealedRawTreeManifestAllocatedBytes":manifest_blocks,
                "actualScratchLedgerPin":dbpin,"actualScratchLedgerStat9":dbstat,"actualScratchLedgerAllocatedBytes":db_blocks,
                "actualScratchNoJournalRetained":True,"actualCompleteRawArchiveSourceTreeVerified":True,
                "actualContinuousQuotaOrMeasuredFitClaim":False}

def raw_route(root,L,p,physical):
    """Bounded semantic symlink route, never follow an unchecked component.

    The lexical archive link target remains preserved separately. Resolve
    actual symlink substitution and '..' component by component against the
    exact ledger; physical checks use descriptor-relative nofollow reads on
    the already resolved ordinary parent directories.
    """
    def current(parts,kind,raw=None):
        if not physical:return None
        fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
        try:
            a=os.fstat(fd);need(stat.S_ISDIR(a.st_mode) and A.identity(a)==A.identity(root.lstat()),"material-ledger-rejoin")
            for i,name in enumerate(parts):
                final=i==len(parts)-1
                mode=os.O_PATH if final else (os.O_RDONLY|os.O_DIRECTORY)
                q=os.open(name,mode|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=fd)
                try:
                    v=os.fstat(q);need(A.identity(v)==A.identity(os.stat(name,dir_fd=fd,follow_symlinks=False)),"material-ledger-rejoin")
                    if not final:need(stat.S_ISDIR(v.st_mode),"material-ledger-link")
                    elif kind=="sym":
                        need(stat.S_ISLNK(v.st_mode) and os.readlink("",dir_fd=q)==raw,"material-ledger-link")
                    elif kind=="dir":need(stat.S_ISDIR(v.st_mode),"material-ledger-link")
                    else:need(stat.S_ISREG(v.st_mode),"material-ledger-link")
                    need(A.identity(v)==A.identity(os.fstat(q))==A.identity(os.stat(name,dir_fd=fd,follow_symlinks=False)),"material-ledger-rejoin")
                except BaseException:
                    os.close(q);raise
                os.close(fd);fd=q
            return A.identity(os.fstat(fd))
        finally:os.close(fd)
    row=L.get(p);need(row is not None and row[3]=="sym" and row[4]==1 and type(row[7]) is str and row[7] and not row[7].startswith("/") and len(row[7].encode("utf8"))<4096,"material-ledger-link")
    first=tuple(p.split("/"));need(key(A.link_target(first,row[7]))==row[8],"material-ledger-link");current(first,"sym",row[7])
    resolved=list(first[:-1]);pending=row[7].split("/");seen=set();links=1;steps=0
    for n in range(1,len(first)):
        r=L.get(key(first[:n]));need(r is not None and r[3]=="dir","material-ledger-link");current(first[:n],"dir")
    while pending:
        tick(L.d);steps+=1;need(steps<=512 and len(pending)<=512 and len(resolved)<=64,"material-ledger-link")
        state=(tuple(resolved),tuple(pending));need(state not in seen,"material-ledger-link-cycle");seen.add(state)
        v=pending.pop(0)
        if v in ("","."):continue
        if v=="..":need(bool(resolved),"material-ledger-link-escape");resolved.pop();continue
        need(A.safe_rel(v,None)==(v,),"material-ledger-link")
        parts=tuple(resolved+[v]);q=key(parts);r=L.get(q);need(r is not None,"material-ledger-link")
        k=r[3];current(parts,k,r[7] if k=="sym" else None)
        if k=="sym":
            links+=1;need(links<=16 and r[4]==1 and type(r[7]) is str and r[7] and not r[7].startswith("/") and
                         len(r[7].encode("utf8"))<4096 and key(A.link_target(parts,r[7]))==r[8],"material-ledger-link")
            pending=r[7].split("/")+pending;continue
        need(k=="dir" or (k in ("file","hard") and not pending),"material-ledger-link")
        resolved.append(v)
    final=key(tuple(resolved));r=L.get(final)
    need(r is not None and r[3] in ("dir","file","hard"),"material-ledger-link")
    return final,current(tuple(resolved),r[3])

def stream_tar_members(tf):
    """Exact CPython 3.12 stream cache release after each completed member.

    Use TarInfo object extractfile for regular files only. No by-name or
    all-members lookup, all links independently handled by the ledger.
    """
    while True:
        need(type(tf.members) is list and len(tf.members)<=1,"material-tar-cache")
        m=tf.next()
        if m is None:
            need(not tf.members and tf.firstmember is None,"material-tar-cache");break
        need(len(tf.members)==1 and tf.members[0] is m and tf.firstmember is None,"material-tar-cache")
        yield m
        need(len(tf.members)==1 and tf.members[0] is m,"material-tar-cache")
        tf.members.clear();need(not tf.members,"material-tar-cache")

def bounded_tarinfo(tarfile,entry_cap):
    """Cap GNU/PAX extension parsing before stock private parser allocation.

    Exact pinned Python3.12.16 methods; unsupported sparse formats H.
    These are additional fail-closed parser bounds, not measured peak fit.
    """
    class Bounded(tarfile.TarInfo):
        def _pax_bound(self,tf):
            g=tf.pax_headers
            need(type(g) is dict and len(g)<=128 and
                 all(type(k) is str and type(v) is str for k,v in g.items()) and
                 sum(len(k.encode("utf8"))+len(v.encode("utf8")) for k,v in g.items())<=65536,"material-tar-extension")
        def _extension(self,tf,limit,fn):
            depth=getattr(tf,"_lx_extension_depth",0);n=getattr(tf,"_lx_extension_count",0);total=getattr(tf,"_lx_extension_bytes",0)
            need(type(self.size) is int and 0<=self.size<=limit and depth<8 and n<2*entry_cap and total+self.size<=64*M,"material-tar-extension")
            self._pax_bound(tf);tf._lx_extension_depth=depth+1;tf._lx_extension_count=n+1;tf._lx_extension_bytes=total+self.size
            try:
                r=fn(tf);self._pax_bound(tf);return r
            finally:tf._lx_extension_depth=depth
        def _proc_gnulong(self,tf):return self._extension(tf,4096,super()._proc_gnulong)
        def _proc_pax(self,tf):return self._extension(tf,65536,super()._proc_pax)
        def _proc_sparse(self,tf):raise A.Hold("material-tar-sparse")
        def _proc_gnusparse_01(self,next,pax_headers):raise A.Hold("material-tar-sparse")
        def _proc_gnusparse_00(self,next,raw_headers):raise A.Hold("material-tar-sparse")
        def _proc_gnusparse_10(self,next,pax_headers,tf):raise A.Hold("material-tar-sparse")
    return Bounded

def finish_links(root,L,usage,d,guard):
    for p,_,_,kind,_,sz,sha,raw,target,_ in L.links():
        tick(d);rel=tuple(p.split("/"));q=A.ensure_real_parents(root,rel,usage)
        need(not os.path.lexists(q),"material-ledger-link")
        row=L.get(target);need(row is not None,"material-ledger-link")
        if kind=="sym":
            raw_route(root,L,p,False);q.symlink_to(raw)
        else:
            need(row[3] in ("file","hard") and type(row[5]) is int and row[6] is not None,"material-ledger-link")
            src=root.joinpath(*target.split("/"));a=src.lstat()
            need(src.resolve(strict=True)==src and stat.S_ISREG(a.st_mode) and a.st_size==row[5],"material-ledger-link")
            usage["expanded"]+=a.st_size;A.bounded_counts(usage);guard()
            os.link(src,q,follow_symlinks=False);b=q.lstat();c=src.lstat()
            need((a.st_dev,a.st_ino,a.st_size)==(b.st_dev,b.st_ino,b.st_size)==(c.st_dev,c.st_ino,c.st_size) and
                 b.st_nlink==c.st_nlink==a.st_nlink+1,"material-ledger-link")
            L.file_pin(rel,[row[5],row[6]])
    for p,_,_,kind,_,_,_,raw,target,_ in L.links():
        if kind=="sym":
            raw_route(root,L,p,True)
    tick(d);guard()

def scan_tree(root,L,seal,d,guard):
    # Physical full roster, no graph-derived path traversal. Per-directory
    # enumeration streams and the unique SQLite parent index proves count.
    # Every accepted raw tree final row carries exact current stat and
    # authenticated content. Symlinks are inspected, never read for bodies.
    need(root.resolve(strict=True)==root and root.is_dir(),"material-ledger-root")
    total=0;count=0
    def walk(path,p):
        nonlocal total,count
        tick(d);row=L.get(p);a=path.lstat()
        need(row is not None and row[3]=="dir" and stat.S_ISDIR(a.st_mode) and path.resolve(strict=True)==path,
             "material-ledger-roster")
        expected=L.db.execute(CHILD_COUNT_SQL,(p,)).fetchone()[0]
        need(0<=expected<=DIR_ENTRIES,"material-ledger-cap")
        n=bcount=0
        with os.scandir(path) as it:
            for e in it:
                tick(d);n+=1;bcount+=len(e.name.encode("utf8"))
                need(n<=expected and bcount<=DIR_NAME_BYTES and e.name not in ("",".",".."),"material-ledger-roster")
                rel=(p+"/"+e.name).lstrip("/");rr=L.get(rel);q=path/e.name
                need(rr is not None and rr[1]==p and rr[2]==e.name,"material-ledger-roster")
                k=rr[3];s=q.lstat()
                if k=="dir":walk(q,rel);continue
                count+=1;need(count<=L.cap,"material-ledger-cap")
                if k=="sym":
                    need(stat.S_ISLNK(s.st_mode) and os.readlink(q)==rr[7],"material-ledger-link")
                    end,es=raw_route(root,L,rel,True)
                    need(A.identity(s)==A.identity(q.lstat()),"material-ledger-link")
                    if not seal:L.record_stat(rel,{"stat9":A.identity(s),"actualResolvedRelative":end,
                                                  "actualResolvedStat9":es})
                else:
                    need(k in ("file","hard") and stat.S_ISREG(s.st_mode) and q.resolve(strict=True)==q and
                         isinstance(rr[5],int) and rr[5]==s.st_size and 0<=s.st_size<=L.filecap,"material-ledger-file")
                    total+=s.st_size;need(total<=A.ROLE_EXPANDED_CAP[L.role] and total<=A.EXPANDED_CAP,"material-ledger-cap")
                    if k=="hard":
                        target=root.joinpath(*rr[8].split("/"));t=target.lstat()
                        need(target.resolve(strict=True)==target and stat.S_ISREG(t.st_mode) and
                             (s.st_dev,s.st_ino,s.st_size)==(t.st_dev,t.st_ino,t.st_size),"material-ledger-link")
                    if seal:
                        fd=os.open(q,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
                        try:
                            need(A.identity(s)==A.identity(os.fstat(fd)),"material-ledger-rejoin")
                            os.fchmod(fd,0o500 if s.st_mode&0o111 else 0o400)
                            need(A.identity(os.fstat(fd))==A.identity(q.lstat()),"material-ledger-rejoin")
                        finally:os.close(fd)
                    else:
                        need(not s.st_mode&0o222,"material-ledger-unsealed")
                        pp,st=path_pin(q,L.filecap,d,guard)
                        need(pp==[rr[5],rr[6]] and st==A.identity(s),"material-ledger-file")
                        L.record_stat(rel,{"stat9":st,"actualResolvedRelative":None,"actualResolvedStat9":None})
        need(n==expected and A.identity(a)==A.identity(path.lstat()) and path.resolve(strict=True)==path,"material-ledger-rejoin")
        count+=1;need(count<=L.cap+1,"material-ledger-cap")
        if seal:
            fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
            try:
                need(A.identity(a)==A.identity(os.fstat(fd)),"material-ledger-rejoin")
                os.fchmod(fd,0o500);need(A.identity(os.fstat(fd))==A.identity(path.lstat()),"material-ledger-rejoin")
            finally:os.close(fd)
        else:
            need(not a.st_mode&0o222,"material-ledger-unsealed")
            L.record_stat(p,{"stat9":A.identity(a),"actualResolvedRelative":None,"actualResolvedStat9":None})
        guard()
    walk(root,"")
    need(count==L.count+1,"material-ledger-roster");tick(d)
    return {"actualRawSourceLogicalBytes":total,"actualRawSourceTreeRowsIncludingRoot":count,
            "actualRawRootStat9":A.identity(root.lstat())}

def tar_into_ledger(row,archive,root,L,usage,guard,precharge,d,archive_stat):
    import gzip,tarfile
    root_seen=False
    fd=os.open(archive,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    with os.fdopen(fd,"rb") as raw,gzip.GzipFile(fileobj=raw) as gz:
        need(A.identity(os.fstat(raw.fileno()))==A.identity(archive.lstat())==archive_stat,"material-archive-pin")
        stream=A.ExpandedStream(gz,usage,d)
        with tarfile.open(fileobj=stream,mode="r|",bufsize=10240,tarinfo=bounded_tarinfo(tarfile,L.cap)) as tf:
            for m in stream_tar_members(tf):
                tick(d);rel=A.safe_rel(m.name,row["strip"])
                if not rel:
                    need(m.isdir() and not root_seen,"material-prefix");root_seen=True;continue
                need(not getattr(m,"sparse",None) and not(m.mode&0o7000) and 0<=m.size<=L.filecap,"material-member")
                usage["entries"]+=1;A.bounded_counts(usage);guard()
                if m.isdir():
                    L.insert(rel,"dir");p=A.ensure_real_parents(root,rel,usage)
                    if not os.path.lexists(p):p.mkdir(mode=0o700)
                    need(p.resolve(strict=True)==p and p.is_dir(),"material-path")
                elif m.isreg():
                    precharge(m.size);L.insert(rel,"file");f=tf.extractfile(m);need(f is not None,"material-member")
                    with f:L.file_pin(rel,A.write_regular(root,rel,f,m.size,m.mode,usage,guard,d,L.filecap))
                elif m.issym() or m.islnk():
                    need(m.size==0 and len(m.linkname.encode("utf8"))<4096,"material-link")
                    L.insert(rel,"sym" if m.issym() else "hard",raw=m.linkname,
                             target=key(A.link_target(rel,m.linkname,m.islnk(),row["strip"])))
                else:raise A.Hold("material-member-kind")
        while True:
            b=stream.read(M)
            if not b:break
            need(not any(b),"material-stream-trailing")
        need(A.identity(os.fstat(raw.fileno()))==A.identity(archive.lstat())==archive_stat,"material-archive-pin")

def zip_into_ledger(row,archive,root,L,usage,guard,precharge,d,archive_stat):
    import struct,zipfile
    fd=os.open(archive,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    with os.fdopen(fd,"rb") as f:
        need(A.identity(os.fstat(f.fileno()))==A.identity(archive.lstat())==archive_stat,"material-archive-pin")
        size=archive_stat[6];n=min(size,65557);f.seek(size-n);tail=f.read(n);p=tail.rfind(b"PK\x05\x06")
        need(p>=0 and p+22<=len(tail),"material-zip")
        _,a,b,c,e,cd,off,comment=struct.unpack_from("<4s4H2LH",tail,p)
        need(a==b==0 and c==e and 0<e<=L.cap and cd<=16*M and off+cd<=size-n+p and p+22+comment==len(tail),"material-zip")
        with zipfile.ZipFile(f) as z:
            infos=z.infolist();need(len(infos)==e,"material-zip");root_seen=False
            for m in infos:
                tick(d);rel=A.safe_rel(m.filename,row["strip"])
                if not rel:need(m.is_dir() and not root_seen,"material-prefix");root_seen=True;continue
                mode=m.external_attr>>16;kind=stat.S_IFMT(mode)
                need(not(mode&0o7000) and not m.flag_bits&1 and m.compress_type in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED) and
                     0<=m.file_size<=L.filecap,"material-zip")
                usage["entries"]+=1;A.bounded_counts(usage);guard()
                if m.is_dir():
                    need(kind in (0,stat.S_IFDIR),"material-zip");L.insert(rel,"dir");q=A.ensure_real_parents(root,rel,usage)
                    if not os.path.lexists(q):q.mkdir(mode=0o700)
                    need(q.resolve(strict=True)==q and q.is_dir(),"material-path")
                elif kind==stat.S_IFLNK:
                    need(m.file_size<4096,"material-link")
                    with z.open(m) as r:raw=r.read(4097)
                    need(len(raw)==m.file_size,"material-link");v=raw.decode("utf-8","strict")
                    L.insert(rel,"sym",raw=v,target=key(A.link_target(rel,v)))
                else:
                    need(kind in (0,stat.S_IFREG),"material-zip");precharge(m.file_size);L.insert(rel,"file")
                    with z.open(m) as inp:L.file_pin(rel,A.write_regular(root,rel,inp,m.file_size,mode,usage,guard,d,L.filecap))
        need(A.identity(os.fstat(f.fileno()))==A.identity(archive.lstat())==archive_stat,"material-archive-pin")

def extract_target(row,archive,proof,root,controls,usage,guard,d):
    need(row in A.LOCKS and row["role"] in A.TARGET_ROLES+A.OPTIONAL and row["kind"] in ("tar.gz","zip") and
         proof["role"]==row["role"] and proof["pin"][1]==row["sha"] and
         0<proof["pin"][0]<=row["cap"] and proof["pin"][0]==proof["stat9"][6] and (row["exact"] is None or proof["pin"][0]==row["exact"]) and
         usage["roleExpandedCap"]==A.ROLE_EXPANDED_CAP[row["role"]] and usage["roleEntryCap"]==A.ROLE_ENTRY_CAP.get(row["role"],DIR_ENTRIES) and
         A.identity(archive.lstat())==proof["stat9"] and
         root.parent.resolve(strict=True)==root.parent and not os.path.lexists(root) and controls.resolve(strict=True)==controls,
         "material-ledger-authority")
    # Metadata scratch reservation charged *within* the existing expanded
    # envelope, not additional free capacity. One active DB+journal+manifest
    # maximum; all completed metadata actual bytes remain charged.
    previous=usage.get("actualRetainedLedgerChargedBytes",0);logical_previous=usage.get("actualRetainedLedgerLogicalBytes",0);reserve=2*DB_CAP+M+MANIFEST_CAP
    need(type(previous) is int and type(logical_previous) is int and 0<=logical_previous<=previous<=A.EXPANDED_CAP,"material-ledger-aggregate")
    def bounded():
        tick(d);A.bounded_counts(usage)
        need(usage["expanded"]+previous+reserve<=A.EXPANDED_CAP,"material-ledger-aggregate")
        guard()
    def precharge(n):
        bounded();need(type(n) is int and 0<=n<=A.EXPANDED_CAP and usage["expanded"]+n+previous+reserve<=A.EXPANDED_CAP and
                       usage["expanded"]+n-usage["roleExpandedStart"]<=usage["roleExpandedCap"],"material-ledger-aggregate")
    bounded();root.mkdir(mode=0o700)
    L=Ledger(controls/(row["role"]+".sqlite"),row["role"],bounded,d)
    try:
        method=tar_into_ledger if row["kind"]=="tar.gz" else zip_into_ledger
        method(row,archive,root,L,usage,bounded,precharge,d,proof["stat9"])
        finish_links(root,L,usage,d,bounded)
        scan_tree(root,L,True,d,bounded)
        tree=scan_tree(root,L,False,d,bounded)
        result=L.finalize(controls/(row["role"]+".raw-tree.jsonl"),d)
        need(A.identity(archive.lstat())==proof["stat9"],"material-archive-pin")
        retained=result["actualScratchLedgerPin"][0]+result["actualSealedRawTreeManifestPin"][0]
        charge=max(result["actualScratchLedgerPin"][0],result["actualScratchLedgerAllocatedBytes"])+max(result["actualSealedRawTreeManifestPin"][0],result["actualSealedRawTreeManifestAllocatedBytes"])
        need(retained<=charge<=reserve and usage["expanded"]+previous+charge<=A.EXPANDED_CAP,"material-ledger-aggregate")
        usage["actualRetainedLedgerLogicalBytes"]=logical_previous+retained;usage["actualRetainedLedgerChargedBytes"]=previous+charge
        return {**result,**tree,"actualSameRunOfficialArchivePin":proof["pin"],"actualSourceArchiveTreeNotFinalOverlay":True}
    finally:L.close()

def acquire_full_selected(root,controls,optional,guard,d):
    """Future separately-selected FULL route, exactly one acquisition per role.

    This deliberately does not replace the V2 host-only controller path.
    The complete actual selected target closure and profile are separate.
    """
    need(type(optional) is tuple and set(optional)<=set(A.OPTIONAL) and len(set(optional))==len(optional) and
         root.is_absolute() and controls.is_absolute() and root.parent.resolve(strict=True)==root.parent and
         controls.parent.resolve(strict=True)==controls.parent and root!=controls and root not in controls.parents and controls not in root.parents and
         not os.path.lexists(root) and not os.path.lexists(controls),"material-roster")
    roles=A.HOST_ROLES+A.TARGET_ROLES+optional
    root.mkdir(mode=0o700);controls.mkdir(mode=0o700)
    usage={"wire":0,"expanded":0,"entries":0,"implicitDirs":0,"stream":0,"actualRetainedLedgerLogicalBytes":0,"actualRetainedLedgerChargedBytes":0}
    records={}
    def base_guard():
        tick(d);need(usage["expanded"]+usage["actualRetainedLedgerChargedBytes"]<=A.EXPANDED_CAP,"material-ledger-aggregate");guard()
    for role in roles:
        tick(d);row=next(x for x in A.LOCKS if x["role"]==role);path=root/(role+".archive")
        proof=A.download_one(row,path,usage,base_guard,d)
        if row["kind"]!="executable":
            usage["roleExpandedStart"]=usage["expanded"];usage["roleExpandedCap"]=A.ROLE_EXPANDED_CAP[role]
            usage["roleEntryStart"]=usage["entries"]+usage["implicitDirs"];usage["roleEntryCap"]=A.ROLE_ENTRY_CAP.get(role,DIR_ENTRIES)
            dst=root/role
            if role in A.HOST_ROLES:
                method=A.extract_tar if row["kind"]=="tar.gz" else A.extract_zip
                proof.update(method(row,path,dst,usage,base_guard,d))
            else:
                proof.update(extract_target(row,path,proof,dst,controls,usage,base_guard,d))
            need(A.identity(path.lstat())==proof["stat9"],"material-archive-pin")
        records[role]=proof
    base_guard()
    return {"actualOneAcquisitionPerRole":True,"actualArchiveRoles":records,
            "actualWireBytes":usage["wire"],"actualExpandedFileBytes":usage["expanded"],
            "actualRetainedLedgerLogicalBytes":usage["actualRetainedLedgerLogicalBytes"],
            "actualRetainedLedgerChargedBytes":usage["actualRetainedLedgerChargedBytes"],
            "actualAggregateExpandedAndLedgers":usage["expanded"]+usage["actualRetainedLedgerChargedBytes"],
            "actualExpandedTarStreamBytes":usage["stream"],"actualArchiveEntryCount":usage["entries"],
            "actualImplicitDirectoryCount":usage["implicitDirs"],
            "actualFullTargetOverlayAndGeneratedConfigSeparateH":True,
            "actualNoCompilerOrRepositoryFetchOrTargetGuestByAcquisition":True}
