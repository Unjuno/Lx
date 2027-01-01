"""Inactive derived LLVM sparse patched raw stage, exact source-ledger aliases.
No actor or filesystem mutation on import. Future selected same-run controller
must authenticate source receipts, reserve derived envelope inside current caps,
and guard each actual operation. Only derived llvm-raw-patched material; no
stock final overlay, target configure or graph admission.
"""
import hashlib,json,os,re,sqlite3,stat,time,urllib.parse
from pathlib import Path,PurePosixPath
M=1<<20
DB_CAP=32*M
JSON_CAP=32*M
RESERVE=128*M
ENTRY_CAP=20000
DIR_CAP=2048
PATCH_CAP=16*M
ALIAS_LOGICAL_CAP=16*M
PLAN_MEMORY_PROJECTION_CAP=8*M
ROW_MEMORY_PROJECTION_CAP=16*M
OVERLAY="utils/bazel/llvm-project-overlay"
STOCK_BOUNDARY=frozenset(("REPO.bazel","WORKSPACE","WORKSPACE.bazel","MODULE.bazel"))
STOCK_EMPTY=frozenset(("REPO.bazel","WORKSPACE"))
STOCK_XLA_LINKS={"BUILD.bazel":("third_party/llvm/llvm.BUILD",(0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855")),
                 "mlir/run_lit.sh":("third_party/llvm/run_lit.sh",(894,"51610db1812ef109524abd7de0dd44f4946d8de4a66633484431504e25528991"))}
SCHEMA="CREATE TABLE entries(path TEXT PRIMARY KEY COLLATE BINARY,parent TEXT NOT NULL,name TEXT NOT NULL,kind TEXT NOT NULL,explicit INTEGER NOT NULL,sz INTEGER,sha TEXT,raw TEXT,target TEXT,st TEXT) WITHOUT ROWID"
class Hold(Exception):pass
def need(x,c):
    if not x:raise Hold(c)
def tick(d):need(type(d) is int and time.monotonic_ns()<=d,"derived-deadline")
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def st9(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def pin(raw):return [len(raw),hashlib.sha256(raw).hexdigest()]
def rel(s,empty=False):
    need(type(s) is str and (s=="" and empty or re.fullmatch(r"[A-Za-z0-9_.+@~-]+(?:/[A-Za-z0-9_.+@~-]+)*",s))
         and len(s.encode("utf8"))<=4096,"derived-path")
    p=PurePosixPath(s)
    need((empty and s=="") or str(p)==s and all(x not in (".","..") for x in p.parts),"derived-path")
    return tuple() if s=="" else p.parts
def abs_path(s):
    need(type(s) is str and s.startswith("/"),"derived-root");rel(s[1:]);return Path(s)
def named(root,s):return root.joinpath(*rel(s,True))
def no_sidecars(q):
    need(all(not os.path.lexists(Path(str(q)+v)) for v in ("-journal","-wal","-shm")),"derived-ledger-sidecar")
def stream_pin(q,cap,d,guard,empty=False):
    tick(d);need(q.resolve(strict=True)==q,"derived-file-path");a=q.lstat()
    need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and a.st_uid==os.getuid() and
         a.st_gid==os.getgid() and int(not empty)<=a.st_size<=cap,"derived-file-cap")
    h=hashlib.sha256();n=0;fd=os.open(q,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    with os.fdopen(fd,"rb") as f:
        need(st9(a)==st9(os.fstat(f.fileno())),"derived-file-stat")
        while True:
            tick(d);b=f.read(M)
            if not b:break
            n+=len(b);need(n<=cap,"derived-file-cap");h.update(b);guard()
        need(n==a.st_size and st9(a)==st9(os.fstat(f.fileno()))==st9(q.lstat()) and
             q.resolve(strict=True)==q,"derived-file-rejoin")
    tick(d);return [n,h.hexdigest()],st9(a)
def descriptor_bytes(q,want,d,guard):
    need(type(want) is list and len(want)==2 and 0<want[0]<=4*M,"derived-patch-input")
    tick(d);a=q.lstat()
    need(q.resolve(strict=True)==q and stat.S_ISREG(a.st_mode) and a.st_uid==os.getuid() and
         a.st_gid==os.getgid() and a.st_size==want[0] and not a.st_mode&0o222,"derived-patch-input")
    fd=os.open(q,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    with os.fdopen(fd,"rb") as f:
        need(st9(a)==st9(os.fstat(f.fileno())),"derived-patch-input")
        b=f.read(want[0]+1)
        need(pin(b)==want and st9(a)==st9(os.fstat(f.fileno()))==st9(q.lstat()) and
             q.resolve(strict=True)==q,"derived-patch-input")
    guard();tick(d);return b

class RawRead:
    """Existing same-run sealed SQLite + manifest. Exact fixed queries only."""
    def __init__(self,raw,controls,receipt,guard,d):
        self.root=raw;self.guard=guard;self.d=d;self.receipt=receipt;self.db=None
        self.dbpath=controls/"llvm-raw.sqlite";self.mp=controls/"llvm-raw.raw-tree.jsonl"
        need(raw.resolve(strict=True)==raw and controls.resolve(strict=True)==controls and
             receipt["actualCompleteRawArchiveSourceTreeVerified"] is True and receipt["actualScratchNoJournalRetained"] is True and
             type(receipt["actualSameRunOfficialArchivePin"]) is list and 0<receipt["actualSameRunOfficialArchivePin"][0]<=1024*M and
             receipt["actualSameRunOfficialArchivePin"][1]=="abd6f774f8580a9694dc847bd9ce624a4f3e8784543331a6255e2cc6967a6e41" and
             st9(raw.lstat())==receipt["actualRawRootStat9"],"derived-raw-receipt")
        for q,p,s in ((self.dbpath,receipt["actualScratchLedgerPin"],receipt["actualScratchLedgerStat9"]),
                      (self.mp,receipt["actualSealedRawTreeManifestPin"],receipt["actualSealedRawTreeManifestStat9"])):
            pp,ss=stream_pin(q,256*M,d,guard);need(pp==p and ss==s and not ss[2]&0o222,"derived-raw-ledger")
        no_sidecars(self.dbpath)
        uri="file:"+urllib.parse.quote(str(self.dbpath),safe="/")+"?mode=ro"
        self.db=sqlite3.connect(uri,uri=True,timeout=0.0,isolation_level=None)
        try:
            for q in ("PRAGMA query_only=ON","PRAGMA trusted_schema=OFF","PRAGMA cache_size=-4096","PRAGMA mmap_size=0","PRAGMA temp_store=MEMORY"):
                self.db.execute(q)
            need(self.db.execute("PRAGMA query_only").fetchone()==(1,) and self.db.execute("PRAGMA mmap_size").fetchone()==(0,),"derived-raw-ledger")
            need(self.db.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='entries'").fetchall()==[(SCHEMA,)],"derived-raw-ledger")
            need(self.db.execute("SELECT COUNT(*) FROM entries").fetchone()==(receipt["actualSealedRawTreeRows"],),"derived-raw-ledger")
            self.verify("")
        except BaseException:self.db.close();self.db=None;raise
    def get(self,p):
        rel(p,True);tick(self.d)
        q=self.db.execute("SELECT path,parent,name,kind,explicit,sz,sha,raw,target,st FROM entries WHERE path=?",(p,)).fetchone()
        if q is None:return None
        need(q[0]==p and q[3] in ("dir","file","hard","sym") and q[4] in (0,1) and type(q[9]) is str and len(q[9])<=4096,"derived-raw-row")
        s=json.loads(q[9]);need(type(s) is dict and set(s)=={"stat9","actualResolvedRelative","actualResolvedStat9"} and
                             type(s["stat9"]) is list and len(s["stat9"])==9 and all(type(x) is int for x in s["stat9"]),"derived-raw-row")
        return {"path":p,"parent":q[1],"name":q[2],"kind":q[3],"explicit":bool(q[4]),"pin":None if q[6] is None else [q[5],q[6]],
                "rawLink":q[7],"relativeTarget":q[8],"physicalIdentity":s}
    def verify(self,p):
        row=self.get(p);need(row is not None,"derived-raw-row")
        q=named(self.root,p);a=q.lstat();s=row["physicalIdentity"];k=row["kind"]
        need(st9(a)==s["stat9"],"derived-raw-stat")
        if k=="sym":
            need(stat.S_ISLNK(a.st_mode) and os.readlink(q)==row["rawLink"] and type(s["actualResolvedRelative"]) is str,"derived-raw-link")
            end=named(self.root,s["actualResolvedRelative"]);e=end.lstat()
            need(q.resolve(strict=True)==end and end.resolve(strict=True)==end and st9(e)==s["actualResolvedStat9"] and
                 st9(q.lstat())==s["stat9"],"derived-raw-link")
            rr=self.get(s["actualResolvedRelative"])
            need(rr is not None and rr["kind"] in ("dir","file","hard") and rr["physicalIdentity"]["stat9"]==st9(e),"derived-raw-link")
        else:
            need(q.resolve(strict=True)==q and not a.st_mode&0o222 and
                 (stat.S_ISDIR(a.st_mode) if k=="dir" else stat.S_ISREG(a.st_mode)),"derived-raw-type")
            end=q;rr=row
        tick(self.d);return row,end,rr
    def read_patch_input(self,p):
        row=self.get(p);q=named(self.root,p)
        if row is None:
            parent=str(PurePosixPath(p).parent);self.verify("" if parent=="." else parent)
            need(not os.path.lexists(q),"derived-patch-absence");return None
        row,end,rr=self.verify(p)
        need(row["kind"] in ("file","hard") and end==q and rr["pin"] is not None,"derived-patch-input")
        data=descriptor_bytes(q,rr["pin"],self.d,self.guard);self.verify(p);return data
    def children(self,p):
        row,_,_=self.verify(p);need(row["kind"]=="dir","derived-raw-type")
        names=[];base=named(self.root,p)
        for name,path in self.db.execute("SELECT name,path FROM entries WHERE parent=? AND path<>'' ORDER BY name COLLATE BINARY",(p,)):
            tick(self.d);need(len(rel(name))==1 and path==((p+"/") if p else "")+name,"derived-raw-row")
            self.verify(path);names.append(name);need(len(names)<=ENTRY_CAP,"derived-entry-cap")
        actual=[]
        with os.scandir(base) as it:
            for x in it:actual.append(x.name);need(len(actual)<=ENTRY_CAP,"derived-entry-cap");tick(self.d)
        need(sorted(actual)==names,"derived-raw-roster");self.verify(p);return names
    def overlay_dirs(self):
        out=[];lo=OVERLAY+"/";hi=OVERLAY+"0"
        for path,kind in self.db.execute("SELECT path,kind FROM entries WHERE path>=? AND path<? ORDER BY path",(lo,hi)):
            tick(self.d)
            if kind=="dir":self.verify(path);out.append(tuple(rel(path)));need(len(out)<=DIR_CAP,"derived-dir-cap")
            elif kind=="sym":
                _,_,rr=self.verify(path);need(rr["kind"]!="dir","derived-overlay-dir-symlink")
        self.verify(OVERLAY);out.append(tuple(rel(OVERLAY)));return out
    def close(self):
        if self.db is not None:self.db.close();self.db=None
        no_sidecars(self.dbpath)
        need(st9(self.dbpath.lstat())==self.receipt["actualScratchLedgerStat9"] and
             st9(self.mp.lstat())==self.receipt["actualSealedRawTreeManifestStat9"] and
             st9(self.root.lstat())==self.receipt["actualRawRootStat9"],"derived-raw-ledger-rejoin")
        self.guard();tick(self.d)

class HeldRawRead:
    """Adapt the already fully rejoined Six raw role; no second SQLite open,
    no raw ledger/manifest body rehash, and no close of caller-held reader.
    The caller finishes its shared reader once after all dependent consumers.
    """
    def __init__(self,held,raw,controls,receipt,guard,d):
        self.held=held;self.root=raw;self.guard=guard;self.d=d;self.receipt=receipt
        self.dbpath=controls/"llvm-raw.sqlite";self.mp=controls/"llvm-raw.raw-tree.jsonl"
        r=held.row;m=r["actualRoleRowsManifest"];before=held.before
        need(held.role=="llvm-raw" and held.owned==controls and held.root==raw and held.db is not None and
             r.get("actualRoleLedgerKind")=="raw" and r.get("actualCompleteCurrentRoleVerified") is True and
             r.get("actualArtifactLeafKind")=="source" and r.get("actualRolePriorReceiptPin")==pin(canon(receipt)) and
             before.get("actualCompleteCurrentRoleVerified") is True and
             before.get("actualCurrentRosterRows")==receipt["actualSealedRawTreeRows"] and
             receipt.get("actualCompleteRawArchiveSourceTreeVerified") is True and receipt.get("actualScratchNoJournalRetained") is True and
             type(receipt["actualSameRunOfficialArchivePin"]) is list and 0<receipt["actualSameRunOfficialArchivePin"][0]<=1024*M and
             receipt["actualSameRunOfficialArchivePin"][1]=="abd6f774f8580a9694dc847bd9ce624a4f3e8784543331a6255e2cc6967a6e41" and
             r["actualSameRunOfficialArchivePin"]==receipt["actualSameRunOfficialArchivePin"] and
             r["actualRoleRootStat9"]==receipt["actualRawRootStat9"] and r["actualRoleTreeRows"]==receipt["actualSealedRawTreeRows"] and
             r["actualLedgerPath"]==str(self.dbpath) and r["actualLedgerPin"]==receipt["actualScratchLedgerPin"] and
             r["actualLedgerStat9"]==receipt["actualScratchLedgerStat9"] and
             m["path"]==str(self.mp) and m["pin"]==receipt["actualSealedRawTreeManifestPin"] and
             m["stat9"]==receipt["actualSealedRawTreeManifestStat9"],"derived-raw-receipt")
        self.current()
    def current(self):
        tick(self.d);need(self.held.db is not None and self.root.resolve(strict=True)==self.root and
             st9(self.root.lstat())==self.receipt["actualRawRootStat9"] and
             st9(self.dbpath.lstat())==self.receipt["actualScratchLedgerStat9"] and
             st9(self.mp.lstat())==self.receipt["actualSealedRawTreeManifestStat9"],"derived-raw-ledger-rejoin")
        no_sidecars(self.dbpath);self.held.db.check(self.d)
        with self.held.held("") as (_,r):
            need(r["kind"]=="dir" and r["physicalIdentity"]["stat9"]==self.receipt["actualRawRootStat9"],"derived-raw-stat")
        self.guard();tick(self.d);return True
    def get(self,p):
        rel(p,True);tick(self.d);return self.held.entry(p)
    def verify(self,p):
        row=self.get(p);need(row is not None,"derived-raw-row")
        e=self.held.endpoint(p);need(e["physicalRole"]=="llvm-raw" and e["physicalKind"] in ("dir","file","hard"),"derived-raw-link")
        target=e["physicalRelative"];r=self.held.entry(target);end=named(self.root,target)
        need(r is not None and r["kind"]==e["physicalKind"] and r["physicalIdentity"]["stat9"]==e["actualResolvedStat9"] and
             self.held.endpoint_rejoin(e) is True and self.get(p)==row,"derived-raw-link")
        if row["kind"]=="sym":need(self.held.endpoint(p)==e,"derived-raw-link")
        else:need(target==p and r==row,"derived-raw-stat")
        return row,end,r
    def read_patch_input(self,p):
        row=self.get(p)
        if row is None:
            parts=rel(p);parent="/".join(parts[:-1])
            with self.held.held(parent) as (fd,r):
                need(r["kind"]=="dir" and self.get(p) is None,"derived-patch-absence")
                try:os.stat(parts[-1],dir_fd=fd,follow_symlinks=False)
                except FileNotFoundError:pass
                else:raise Hold("derived-patch-absence")
                need(self.get(p) is None,"derived-patch-absence")
            return None
        need(row["kind"] in ("file","hard"),"derived-patch-input")
        raw=self.held.read(p,row);need(type(raw) is bytes and pin(raw)==row["pin"] and self.get(p)==row,"derived-patch-input")
        return raw
    def children(self,p):
        row,end,r=self.verify(p);need(row["kind"]=="dir" and end==named(self.root,p),"derived-raw-type")
        names=self.held.children(p);need(len(names)<=ENTRY_CAP and names==sorted(set(names)),"derived-raw-roster")
        with self.held.held(p) as (heldfd,actual):
            need(actual==row,"derived-raw-stat")
            fd=os.open(".",os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=heldfd)
            try:
                need(st9(os.fstat(fd))==row["physicalIdentity"]["stat9"],"derived-raw-stat");found=[]
                with os.scandir(fd) as it:
                    for x in it:
                        tick(self.d);found.append(x.name);need(len(found)<=len(names),"derived-raw-roster")
                need(sorted(found)==names and st9(os.fstat(fd))==row["physicalIdentity"]["stat9"],"derived-raw-roster")
            finally:os.close(fd)
        for name in names:self.verify((p+"/"+name).lstrip("/"))
        self.verify(p);return names
    def overlay_dirs(self):
        # Same bounded source subtree selector as the prior exact RawRead,
        # executed on the already held authenticated SQLite handle.
        out=[];lo=OVERLAY+"/";hi=OVERLAY+"0";self.current()
        q=self.held.db.c.execute("SELECT path,kind FROM entries WHERE path>=? AND path<? ORDER BY path",(lo,hi))
        try:
            for path,kind in q:
                tick(self.d)
                if kind=="dir":self.verify(path);out.append(tuple(rel(path)));need(len(out)<=DIR_CAP,"derived-dir-cap")
                elif kind=="sym":
                    _,_,r=self.verify(path);need(r["kind"]!="dir","derived-overlay-dir-symlink")
        finally:q.close()
        self.verify(OVERLAY);out.append(tuple(rel(OVERLAY)));self.current();return out
    def close(self):
        self.current() # shared actual reader remains held for dependent roles

def forest_plan(replacements,reader):
    """All stock overlay dirs real: overlay_directories.py os.walk never
    follows directory symlinks. Other unmodified subtrees exact raw aliases."""
    desired={tuple(rel(x)) for x in replacements};need(len(desired)==24,"derived-patch-roster")
    dirs={p[:i] for p in desired for i in range(len(p))}
    for p in reader.overlay_dirs():dirs.update(p[:i] for i in range(len(p)+1))
    need(len(dirs)<=DIR_CAP and not(dirs&desired),"derived-dir-cap");rows=[];plan_bytes=alias_bytes=0
    need(sum(len(x) for x in replacements.values())<=PATCH_CAP,"derived-patch-cap")
    for d in sorted(dirs,key=lambda x:(len(x),x)):
        actual=set(reader.children("/".join(d)))
        direct={p[len(d)] for p in dirs|desired if len(p)==len(d)+1 and p[:-1]==d}
        need(all("/".join(d+(n,)) in replacements and reader.get("/".join(d+(n,))) is None
                 for n in direct-actual),"derived-forest-missing")
        for n in sorted(actual|direct):
            p=d+(n,);kind="dir" if p in dirs else ("file" if p in desired else "sym")
            row={"path":"/".join(p),"kind":kind};plan_bytes+=len(canon(row))
            if kind=="sym":alias_bytes+=len(str(named(reader.root,row["path"])).encode("utf8"))
            rows.append(row);need(len(rows)<=ENTRY_CAP and plan_bytes<=PLAN_MEMORY_PROJECTION_CAP and alias_bytes<=ALIAS_LOGICAL_CAP,"derived-entry-cap")
    need({x["path"] for x in rows if x["kind"]=="file"}==set(replacements) and
         {tuple(rel(x["path"])) for x in rows if x["kind"]=="dir"}==dirs-{()},"derived-forest-rejoin")
    return rows

def stock_boundary_augment(replacements,rows,reader,enable_workspace):
    """Exact stock XLA link_files and Bazel missing-boundary derivation.
    No raw deletion or replacement; current authenticated absence required.
    This is a source-derived local_repository preparation, not an actual
    StarlarkRepositoryFunction execution or arbitrary WORKSPACE synthesis."""
    need(enable_workspace is True and len(replacements)==24 and not set(replacements)&(STOCK_BOUNDARY|set(STOCK_XLA_LINKS)),"derived-stock-boundary")
    need(type(rows) is list and all(type(r) is dict and set(r)=={"path","kind"} for r in rows),"derived-stock-boundary")
    paths={r["path"]:r["kind"] for r in rows}
    need(len(paths)==len(rows) and paths.get("mlir")=="dir" and not set(paths)&(STOCK_BOUNDARY|set(STOCK_XLA_LINKS)|{"BUILD"}),"derived-stock-boundary")
    reader.verify("");reader.verify("mlir")
    # Both XLA link destinations and all four Bazel boundary candidates,
    # plus BUILD, must be absent from the current raw ledger and filesystem.
    for p in sorted(STOCK_BOUNDARY|set(STOCK_XLA_LINKS)|{"BUILD"}):
        need(reader.get(p) is None and not os.path.lexists(named(reader.root,p)),"derived-stock-boundary")
    reader.verify("");reader.verify("mlir")
    repl={**replacements,**{p:b"" for p in STOCK_EMPTY}}
    out=rows+[{"path":p,"kind":"file"} for p in sorted(STOCK_EMPTY)]+[{"path":p,"kind":"sym"} for p in sorted(STOCK_XLA_LINKS)]
    need(len(out)==len(rows)+4<=ENTRY_CAP and len(repl)==26 and
         sum(len(v) for v in repl.values())<=PATCH_CAP and
         sum(len(canon(r)) for r in out)<=PLAN_MEMORY_PROJECTION_CAP,"derived-stock-boundary-cap")
    return repl,out

def verify_stock_xla_link(xla,p,xla_leaf_row,d,guard,expected=None):
    """Only two exact named current raw XLA leaf rows. Callback is the sealed
    same-run raw role lookup, never a query-derived path. Hash each tiny leaf
    once at preparation, then rejoin exact immutable stat and ledger row."""
    need(p in STOCK_XLA_LINKS,"derived-stock-xla-link")
    src,want=STOCK_XLA_LINKS[p];row=xla_leaf_row("xla",src)
    need(type(row) is dict and row.get("path")==src and row.get("kind")=="file" and
         row.get("pin")==list(want) and type(row.get("physicalIdentity")) is dict,"derived-stock-xla-link")
    s=row["physicalIdentity"].get("stat9")
    need(type(s) is list and len(s)==9 and all(type(v) is int for v in s) and
         stat.S_ISREG(s[2]) and s[3]==1 and not s[2]&0o222 and s[6]==want[0],"derived-stock-xla-link")
    q=named(xla,src);tick(d);need(xla.resolve(strict=True)==xla and q.resolve(strict=True)==q and st9(q.lstat())==s,"derived-stock-xla-link")
    e={"physicalRole":"xla","physicalRelative":src,"physicalKind":"file","actualResolvedStat9":s}
    if expected is None:
        pp,ss=stream_pin(q,max(1,want[0]),d,guard,empty=want[0]==0)
        need(pp==list(want) and ss==s,"derived-stock-xla-link-pin")
    else:need(expected==e,"derived-stock-xla-link-rejoin")
    guard();tick(d);need(st9(q.lstat())==s and q.resolve(strict=True)==q,"derived-stock-xla-link-rejoin")
    return q,e

def write_new(q,raw,mode,d,guard):
    tick(d);need(q.parent.resolve(strict=True)==q.parent and not os.path.lexists(q),"derived-output-path")
    fd=os.open(q,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
    with os.fdopen(fd,"wb") as f:
        need(f.write(raw)==len(raw),"derived-write");f.flush();os.fchmod(f.fileno(),mode);os.fsync(f.fileno())
        need(st9(os.fstat(f.fileno()))==st9(q.lstat()),"derived-write-stat")
    guard();tick(d)

def materialize_and_rows(root,reader,replacements,rows,d,guard,xla,xla_leaf_row,xla_links):
    need(type(xla_links) is dict and set(xla_links)==set(STOCK_XLA_LINKS) and
         set(STOCK_EMPTY)<=set(replacements) and all(replacements[p]==b"" for p in STOCK_EMPTY),"derived-stock-boundary")
    need(sum(len(str(named(xla,STOCK_XLA_LINKS[p][0])).encode("utf8")) if p in xla_links else
             len(str(named(reader.root,p)).encode("utf8")) for p in [r["path"] for r in rows if r["kind"]=="sym"])<=ALIAS_LOGICAL_CAP,
         "derived-stock-boundary-cap")
    need(root.parent.resolve(strict=True)==root.parent and not os.path.lexists(root),"derived-root")
    root.mkdir(mode=0o700);paths={x["path"]:x["kind"] for x in rows}
    need(len(paths)==len(rows),"derived-forest-roster")
    for p,k in sorted(paths.items(),key=lambda x:(len(rel(x[0])),x[0])):
        tick(d);q=named(root,p)
        need(q.parent.resolve(strict=True)==q.parent and not os.path.lexists(q),"derived-output-path")
        if k=="dir":q.mkdir(mode=0o700)
        elif k=="file":
            old=reader.get(p);mode=0o500 if old is not None and old["physicalIdentity"]["stat9"][2]&0o111 else 0o400
            write_new(q,replacements[p],mode,d,guard)
        else:
            need(k=="sym","derived-entry-type")
            if p in xla_links:
                end,_=verify_stock_xla_link(xla,p,xla_leaf_row,d,guard,xla_links[p]);os.symlink(str(end),q)
            else:
                reader.verify(p);os.symlink(str(named(reader.root,p)),q)
        guard()
    for p in sorted([k for k,v in paths.items() if v=="dir"],key=lambda x:(-len(rel(x)),x))+[""]:
        q=named(root,p);a=q.lstat();fd=os.open(q,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
        try:
            need(st9(a)==st9(os.fstat(fd)),"derived-dir-rejoin");os.fchmod(fd,0o500)
            need(st9(os.fstat(fd))==st9(q.lstat()),"derived-dir-rejoin");os.fsync(fd)
        finally:os.close(fd)
        guard();tick(d)
    actual=[];aliases=[];byparent={};projection_bytes=alias_logical=patch_logical=0
    for p in paths:byparent.setdefault("/".join(rel(p)[:-1]),set()).add(rel(p)[-1])
    for p,k in sorted({"":"dir",**paths}.items()):
        tick(d);q=named(root,p);a=q.lstat();sig={"stat9":st9(a),"actualResolvedRelative":None,"actualResolvedStat9":None}
        rawlink=target=fp=None
        if k=="dir":
            need(stat.S_ISDIR(a.st_mode) and q.resolve(strict=True)==q and not a.st_mode&0o222,"derived-dir-type")
            got=set()
            with os.scandir(q) as it:
                for e in it:got.add(e.name);need(len(got)<=ENTRY_CAP,"derived-entry-cap")
            need(got==byparent.get(p,set()) and st9(a)==st9(q.lstat()),"derived-forest-roster")
        elif k=="file":
            fp,ss=stream_pin(q,4*M,d,guard,empty=p in STOCK_EMPTY);need(fp==pin(replacements[p]) and ss==st9(a) and not a.st_mode&0o222,"derived-patch-rejoin")
            patch_logical+=a.st_size;need(patch_logical<=PATCH_CAP,"derived-patch-cap")
        else:
            if p in xla_links:
                end,e=verify_stock_xla_link(xla,p,xla_leaf_row,d,guard,xla_links[p])
                rawlink=str(end);target=e["physicalRelative"];resolved_stat=e["actualResolvedStat9"];role="xla";physical_kind="file"
            else:
                row,end,rr=reader.verify(p);rawlink=str(named(reader.root,p));target=end.relative_to(reader.root).as_posix()
                resolved_stat=rr["physicalIdentity"]["stat9"];role="llvm-raw";physical_kind=rr["kind"]
            need(stat.S_ISLNK(a.st_mode) and os.readlink(q)==rawlink and q.resolve(strict=True)==end and
                 st9(q.lstat())==st9(a) and st9(end.lstat())==resolved_stat,"derived-alias-rejoin")
            sig.update(actualResolvedRelative=target,actualResolvedStat9=resolved_stat)
            alias={"logicalRole":"llvm-raw-patched","logicalRelative":p,"physicalRole":role,
                "physicalRelative":target,"aliasKind":"directory-prefix" if physical_kind=="dir" else "regular-leaf",
                "rawLink":rawlink,"actualAliasStat9":st9(a),"actualResolvedStat9":resolved_stat}
            alias_logical+=a.st_size;need(alias_logical<=ALIAS_LOGICAL_CAP,"derived-alias-cap")
            projection_bytes+=len(canon(alias));aliases.append(alias)
        item={"path":p,"kind":k,"explicit":True,"pin":fp,"rawLink":rawlink,"relativeTarget":target,"physicalIdentity":sig}
        projection_bytes+=len(canon(item));actual.append(item)
        need(len(actual)<=ENTRY_CAP+1 and len(aliases)<=ENTRY_CAP and projection_bytes<=ROW_MEMORY_PROJECTION_CAP,"derived-entry-cap");guard()
    need(len(actual)==len(paths)+1 and len(aliases)==sum(k=="sym" for k in paths.values()),"derived-forest-rejoin")
    return actual,aliases,patch_logical+alias_logical

def create_derived_ledger(controls,rows,aliases,d,guard):
    """Complete physical sparse rows plus explicit cross-role alias map."""
    dbpath=controls/"llvm-raw-patched.sqlite";mp=controls/"llvm-raw-patched.raw-tree.jsonl";ap=controls/"llvm-raw-patched.aliases.jsonl"
    need(controls.resolve(strict=True)==controls and all(not os.path.lexists(q) for q in (dbpath,mp,ap)),"derived-ledger-root")
    no_sidecars(dbpath);fd=os.open(dbpath,os.O_RDWR|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
    try:
        identity=os.fstat(fd);db=sqlite3.connect(str(dbpath),timeout=0.0,isolation_level=None)
        try:
            need((dbpath.lstat().st_dev,dbpath.lstat().st_ino)==(identity.st_dev,identity.st_ino),"derived-ledger-root")
            for q in ("PRAGMA page_size=4096","PRAGMA cache_size=-4096","PRAGMA mmap_size=0","PRAGMA temp_store=MEMORY","PRAGMA trusted_schema=OFF","PRAGMA synchronous=FULL"):db.execute(q)
            need(db.execute("PRAGMA journal_mode=DELETE").fetchone()==("delete",) and
                 db.execute("PRAGMA max_page_count="+str(DB_CAP//4096)).fetchone()==(DB_CAP//4096,),"derived-ledger-profile")
            db.execute(SCHEMA);db.execute("CREATE INDEX entries_children ON entries(parent COLLATE BINARY,name COLLATE BINARY)")
            db.execute("BEGIN IMMEDIATE")
            for i,r in enumerate(rows):
                tick(d);p=r["path"];parts=rel(p,True);fp=r["pin"]
                db.execute("INSERT INTO entries VALUES(?,?,?,?,?,?,?,?,?,?)",(p,"/".join(parts[:-1]),parts[-1] if parts else "",r["kind"],1,
                            None if fp is None else fp[0],None if fp is None else fp[1],r["rawLink"],r["relativeTarget"],canon(r["physicalIdentity"]).decode("ascii")))
                if (i+1)%128==0:db.execute("COMMIT");guard();db.execute("BEGIN IMMEDIATE")
                need(dbpath.lstat().st_size<=DB_CAP,"derived-ledger-cap")
                journal=Path(str(dbpath)+"-journal")
                if os.path.lexists(journal):need(journal.lstat().st_size<=DB_CAP+M,"derived-ledger-cap")
                guard()
            db.execute("COMMIT")
            need(db.execute("SELECT COUNT(*) FROM entries").fetchone()==(len(rows),),"derived-ledger-roster")
        finally:db.close()
    finally:os.close(fd)
    no_sidecars(dbpath);dbpath.chmod(0o400)
    def jsonl(q,values):
        fd=os.open(q,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600);n=0;h=hashlib.sha256()
        with os.fdopen(fd,"wb") as f:
            for row in values:
                tick(d);b=canon(row)+b"\n";n+=len(b)
                need(len(b)<=16384 and n<=JSON_CAP,"derived-ledger-cap")
                need(f.write(b)==len(b),"derived-ledger-write");h.update(b);guard()
            f.flush();os.fchmod(f.fileno(),0o400);os.fsync(f.fileno())
        p,s=stream_pin(q,JSON_CAP,d,guard,True);need(p==[n,h.hexdigest()],"derived-ledger-rejoin");return p,s
    mpin,ms=jsonl(mp,rows);apin,ast=jsonl(ap,aliases);dp,ds=stream_pin(dbpath,DB_CAP,d,guard)
    fd=os.open(controls,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        a=st9(os.fstat(fd));need(a==st9(controls.lstat()),"derived-ledger-rejoin");os.fsync(fd)
        need(a==st9(os.fstat(fd))==st9(controls.lstat()),"derived-ledger-rejoin")
    finally:os.close(fd)
    tick(d);guard()
    return {"actualSealedDerivedTreeManifestPin":mpin,"actualSealedDerivedTreeManifestStat9":ms,
            "actualDerivedLedgerPin":dp,"actualDerivedLedgerStat9":ds,"actualExplicitAliasMapPin":apin,
            "actualExplicitAliasMapStat9":ast,"actualDerivedPhysicalRows":len(rows),"actualExplicitAliasRows":len(aliases),
            "actualNoJournalRetained":True}

def derive_selected_patched_raw(job,run_id,raw_controls,derived_controls,raw_receipt,patch_bytes,
                              exact_formatter,guard,d,selected,reserved_bytes,enable_workspace,xla_leaf_row,xla_rejoin,generic_writer,current_adapter,held_raw_reader):
    """Future separate root-selected source-materialization stage only.
    Guard must charge the reserve inside existing aggregate, not extra allowance."""
    need(selected is True and reserved_bytes==RESERVE,"derived-scope")
    j=abs_path(job);need(j.name=="lx-bazel741-host-"+run_id and re.fullmatch(r"[0-9]{1,20}",run_id),"derived-run")
    root=j/"material/target-derived/llvm-raw-patched";raw=j/"material/llvm-raw";rc=abs_path(raw_controls);dc=abs_path(derived_controls)
    need(rc==dc==j/"control/raw-material-controls" and rc.resolve(strict=True)==rc and
         generic_writer.RESERVE==128*M and root.parent.resolve(strict=True)==root.parent and
         not os.path.lexists(root),"derived-root")
    xla=j/"material/xla";need(enable_workspace is True and xla_rejoin() is True,"derived-stock-xla-role")
    guard();reader=HeldRawRead(held_raw_reader,raw,rc,raw_receipt,guard,d)
    try:
        replacements,patch_report=exact_formatter["replay_patches"](patch_bytes,reader.read_patch_input)
        plan=forest_plan(replacements,reader)
        replacements,plan=stock_boundary_augment(replacements,plan,reader,enable_workspace)
        xla_links={p:verify_stock_xla_link(xla,p,xla_leaf_row,d,guard)[1] for p in sorted(STOCK_XLA_LINKS)}
        rows,aliases,tree_logical=materialize_and_rows(root,reader,replacements,plan,d,guard,xla,xla_leaf_row,xla_links)
        need({a["logicalRelative"] for a in aliases if a["physicalRole"]=="xla"}==set(STOCK_XLA_LINKS),"derived-stock-xla-role")
        # Use the one current generic writer, not a second raw-derived DB.
        # Only its fixed exclusive llvm-raw-patched filenames in the exact
        # shared owned controls; no old role overwrite or broad path change.
        origin={"actualDerivedTreeLogicalBytes":tree_logical,"actualRawRoleReceiptPin":pin(canon(raw_receipt)),
                "actualExactFivePatchReports":patch_report,"actualStockMissingBoundaryDerivedEmptyPaths":sorted(STOCK_EMPTY),
                "actualStockBoundaryAlgorithmDerivedNotActualRepositoryActor":True,"actualStockXlaNamedLinkEndpoints":xla_links,
                "actualHeldExistingRawRoleReaderUsed":True,"actualNoSecondRawLedgerOrManifestBodyRead":True,
                "actualCallerMustFinishSharedRawReaderAfterDependents":True,
                "actualStockOverlayStillPending":True,"actualGenuineTargetConfigurationStillPending":True,
                "actualFullTargetAdmission":False}
        auth=current_adapter.authority(j,"llvm-raw-patched",rows,aliases,pin(canon(origin)))
        def prior_current():
            reader.verify("")
            no_sidecars(reader.dbpath)
            need(st9(reader.dbpath.lstat())==raw_receipt["actualScratchLedgerStat9"] and
                 st9(reader.mp.lstat())==raw_receipt["actualSealedRawTreeManifestStat9"] and
                 st9(raw.lstat())==raw_receipt["actualRawRootStat9"] and xla_rejoin() is True,"derived-current-raw")
            return True
        wr=generic_writer.write_role(dc,"llvm-raw-patched",root,rows,aliases,auth,
            lambda dd:current_adapter.verify_current(j,"llvm-raw-patched",rows,aliases,auth,prior_current,guard,dd),guard,d,128*M)
        retained=tree_logical+wr["actualRetainedChargedBytes"];need(retained<=RESERVE,"derived-aggregate-cap")
        need(prior_current() is True and auth["actualRootStat9"]==st9(root.lstat()),"derived-current-raw")
        proof={"actualRoleRowsAuthority":auth,"actualCurrentGenericWriterReceipt":wr,"actualMaterializerOrigin":origin,
               "actualDerivedRetainedLogicalAndChargedBytes":retained,
               "actualContinuousQuotaOrMeasuredFitClaim":False,"actualRawRoleReceiptRejoined":True,
               "actualXlaRawRoleRejoinedBeforeAfter":True,"actualFullTargetAdmission":False}
    finally:reader.close()
    guard();tick(d);return proof
