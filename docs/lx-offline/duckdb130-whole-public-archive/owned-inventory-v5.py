#!/usr/bin/env python3
"""Bounded descriptor-anchored generated-output accounting, no file bodies."""
import os, stat, time
from pathlib import Path

CODES=frozenset(("inventory-root","inventory-directory","inventory-name","inventory-entry",
                 "inventory-unknown-disappearance","inventory-fixed-change","inventory-unstable",
                 "inventory-cap","inventory-deadline","inventory-type","inventory-close"))
class InventoryHold(Exception):pass
def need(ok,code):
    if not ok:raise InventoryHold(code if code in CODES else "inventory-entry")
def ident(s):return (s.st_dev,s.st_ino,stat.S_IFMT(s.st_mode))
def stat9(s):
    return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def directory_id(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid)
def generation(s):return (directory_id(s),s.st_mtime_ns,s.st_ctime_ns,s.st_nlink)
def safe_name(n):
    need(type(n) is str and 0<len(n.encode("utf8"))<=255 and n not in (".","..") and
         "/" not in n and "\\" not in n and "\0" not in n,"inventory-name")
    return n
def starts(path,prefix):
    return len(path)>=len(prefix) and path[:len(prefix)]==prefix
def volatile_path(path):
    # Fixed marker, logs, control receipts and directories can never vanish.
    return (len(path)>=2 and ("out" in path[:-1] or "tmp" in path[:-1]) and
            not path[-1].endswith((".started",".stdout",".stderr")))

class OwnedInventory:
    """One owned generated tree. Persistent handles only for selected mutable role."""
    def __init__(self,root,groups,controls,ignored,cap,maxfiles,tracked_prefixes=(),
                 file_cap=None,log_cap=None,role_limits=False):
        need(hasattr(os,"O_PATH") and isinstance(root,Path) and root.is_absolute() and
             type(cap) is int and cap>0 and type(maxfiles) is int and maxfiles>0,"inventory-root")
        self.root=root;self.groups=dict(groups);self.controls=set(controls);self.ignored=set(ignored)
        need(not (set(groups)&self.controls or set(groups)&self.ignored or self.controls&self.ignored),
             "inventory-root")
        self.cap=cap;self.maxfiles=maxfiles;self.file_cap=file_cap;self.log_cap=log_cap
        self.role_limits=role_limits;self.maxdirs=128 if role_limits else 4096
        self.tracked_prefixes=tuple(tuple(p) for p in tracked_prefixes)
        self.handles={};self.fixed={};self.dirs={};self.immutable_baseline=None
        self.pending={};self.snapshots=0;self.rejoined=0;self.closed=False
        self.max_accounted=0;self.max_handles=0;self.cap_breached=False
        self.rootfd=os.open(root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
        try:
            st=os.fstat(self.rootfd);self.root_id=directory_id(st);self.dev=st.st_dev
            self.check_root()
        except Exception:
            os.close(self.rootfd);raise
    def tracked(self,path):
        return any(starts(path,p) for p in self.tracked_prefixes)
    def volatile(self,path):return self.tracked(path) and volatile_path(path)
    def check_root(self):
        need(not self.closed,"inventory-root")
        try:s=os.stat(self.root,follow_symlinks=False)
        except FileNotFoundError:raise InventoryHold("inventory-root")
        need(directory_id(s)==self.root_id==directory_id(os.fstat(self.rootfd)) and stat.S_ISDIR(s.st_mode),
             "inventory-root")
    def close(self):
        if self.closed:return
        self.closed=True;err=False
        for h in self.handles.values():
            try:os.close(h["fd"])
            except OSError:err=True
        self.handles.clear()
        try:os.close(self.rootfd)
        except OSError:err=True
        need(not err,"inventory-close")
    def __enter__(self):return self
    def __exit__(self,t,e,tb):
        try:self.close()
        except InventoryHold:
            if e is None:raise
        return False
    def tick(self,deadline):
        need(type(deadline) is int and time.monotonic_ns()<=deadline,"inventory-deadline")
    def listing(self,fd,deadline):
        self.tick(deadline)
        names={}
        with os.scandir(fd) as rows:
            for entry in rows:
                n=safe_name(entry.name);ino=entry.inode()
                need(type(ino) is int and ino>0 and n not in names and len(names)<self.maxfiles+self.maxdirs,
                     "inventory-entry")
                names[n]=ino
        self.tick(deadline)
        return names
    def size_check(self,h,s):
        need(ident(s)==h["id"] and stat.S_ISREG(s.st_mode) and s.st_size>=0,"inventory-entry")
        limit=self.file_cap
        if h["log"] and self.log_cap is not None:
            limit=self.log_cap if limit is None else min(limit,self.log_cap)
        need(limit is None or s.st_size<=limit,"inventory-cap")
        h["max"]=max(h["max"],s.st_size)
    def known(self,ino,path,cur,unstable=True):
        key=(self.dev,ino,stat.S_IFREG)
        need(self.volatile(path),"inventory-fixed-change")
        need(key in self.handles,"inventory-unknown-disappearance")
        h=self.handles[key];self.size_check(h,os.fstat(h["fd"]))
        h["categories"].add(path[0])
        cur["observed"].add((path,key));cur["unstable"]=cur["unstable"] or unstable
        return key
    def add_file(self,path,fd,s,cur):
        key=ident(s)
        need(stat.S_ISREG(s.st_mode) and s.st_dev==self.dev and s.st_size>=0 and s.st_nlink>=1,
             "inventory-type")
        log=path[-1].endswith((".stdout",".stderr"))
        if self.tracked(path):
            if not self.volatile(path):
                need(self.fixed.get(path,key)==key,"inventory-fixed-change")
                self.fixed[path]=key
            h=self.handles.get(key);retain=h is None
            if retain:
                need(len(self.handles)<min(self.maxfiles,256),"inventory-cap")
                h={"fd":fd,"id":key,"max":0,"aliases":0,"categories":set(),"log":log}
            else:h["log"]=h["log"] or log
            h["categories"].add(path[0])
            self.size_check(h,s)
            if retain:
                self.handles[key]=h
                self.max_handles=max(self.max_handles,len(self.handles))
            try:
                cur["observed"].add((path,key));cur["seen_fixed"].add(path)
            except Exception:
                if retain:del self.handles[key]
                raise
            return retain
        need(path not in cur["immutable"],"inventory-entry")
        if self.file_cap is not None:need(s.st_size<=self.file_cap,"inventory-cap")
        cur["immutable"][path]=stat9(s)
        return False
    def check_dir_path(self,parent,name,expected):
        try:s=os.stat(name,dir_fd=parent,follow_symlinks=False)
        except FileNotFoundError:raise InventoryHold("inventory-directory")
        need(directory_id(s)==expected and stat.S_ISDIR(s.st_mode),"inventory-directory")
    def classify_changes(self,path,before,after,old_gen,new_gen,cur):
        if before==after and old_gen==new_gen:return
        # A change with identical observed names may conceal unseen data.
        need(before!=after,"inventory-unstable")
        for n,ino in before.items():
            if after.get(n)!=ino:self.known(ino,path+(n,),cur)
        for n,ino in after.items():
            if before.get(n)!=ino:
                p=path+(n,)
                # A newly observed fixed control may be created only within
                # the selected tracked group; a root/group change is H.
                need(self.tracked(p) and (self.volatile(p) or
                     (len(p)==1 and p[0] in self.controls) or
                     p[-1].endswith((".started",".stdout",".stderr")) or
                     p[-1] in ("argv.json","metadata.json","native.json","typed.json","metadata-H.json","native-H.json","archive.json")),
                     "inventory-fixed-change")
                cur["pending"][(p,ino)]=True
        cur["unstable"]=True
    def scan_dir(self,fd,path,cur,deadline,flat=False,root=False):
        self.tick(deadline)
        need(len(path)<=16,"inventory-directory")
        st=os.fstat(fd);di=directory_id(st)
        need(stat.S_ISDIR(st.st_mode) and st.st_dev==self.dev and
             self.dirs.get(path,di)==di,"inventory-directory")
        self.dirs[path]=di;cur["dirs"].add(path);before=self.listing(fd,deadline)
        if self.role_limits and path==("out",):need(len(before)<=16,"inventory-cap")
        # The stable snapshot interval starts after the initial enumeration;
        # every listed entry must then be pinned and the second listing/generation agree.
        captured=os.fstat(fd);need(directory_id(captured)==di,"inventory-directory")
        need(len(self.dirs)<=self.maxdirs+1,"inventory-cap")
        for n,ino in before.items():
            self.tick(deadline);p=path+(n,)
            cur["seen_hints"].add((p,ino))
            cur["entries"]+=1;need(cur["entries"]<=self.maxfiles+self.maxdirs,"inventory-cap")
            if root:need(n in self.groups or n in self.controls or n in self.ignored,"inventory-root")
            try:f=os.open(n,os.O_PATH|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=fd)
            except FileNotFoundError:
                self.known(ino,p,cur);continue
            try:
                fs=os.fstat(f)
                need(fs.st_dev==self.dev,"inventory-type")
                if fs.st_ino!=ino:
                    self.known(ino,p,cur)
                    cur["seen_hints"].add((p,fs.st_ino))
                if stat.S_ISDIR(fs.st_mode):
                    need(not flat and (not root or n in self.groups or n in self.ignored) and fs.st_ino==ino,
                         "inventory-directory")
                    if root and n in self.ignored:
                        self.check_dir_path(fd,n,directory_id(fs));continue
                    try:c=os.open(n,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=fd)
                    except FileNotFoundError:raise InventoryHold("inventory-directory")
                    try:
                        need(directory_id(os.fstat(c))==directory_id(fs),"inventory-directory")
                        self.scan_dir(c,p,cur,deadline,flat=(root and self.groups.get(n)=="flat"))
                        self.check_dir_path(fd,n,directory_id(fs))
                    finally:os.close(c)
                else:
                    need(not root or n in self.controls,"inventory-type")
                    # Transfer ownership only after successful insertion.
                    if self.add_file(p,f,fs,cur):f=None
            finally:
                if f is not None:os.close(f)
        after=self.listing(fd,deadline)
        if self.role_limits and path==("out",):need(len(after)<=16,"inventory-cap")
        end=os.fstat(fd)
        need(directory_id(end)==di,"inventory-directory")
        self.classify_changes(path,before,after,generation(captured),generation(end),cur)
    def charge(self,cur):
        aliases={}
        for _,key in cur["observed"]:aliases[key]=aliases.get(key,0)+1
        for key,h in self.handles.items():
            self.size_check(h,os.fstat(h["fd"]))
            h["aliases"]=max(h["aliases"],aliases.get(key,0))
        total=sum(h["max"]*h["aliases"] for h in self.handles.values())
        logical=sum(h["aliases"] for h in self.handles.values())
        total+=sum(s[6] for s in cur["immutable"].values());logical+=len(cur["immutable"])
        if self.role_limits:
            out=sum(h["aliases"] for h in self.handles.values() if "out" in h["categories"])
            tmp=sum(h["aliases"] for h in self.handles.values() if "tmp" in h["categories"] or "archive.json" in h["categories"])
            need(out<=16 and tmp<=128,"inventory-cap")
        self.max_accounted=max(self.max_accounted,total)
        need(total<=self.cap and logical<=self.maxfiles,"inventory-cap")
        return total
    def metrics(self):
        return {"completeSnapshots":self.snapshots,"boundedReenumerations":self.rejoined,
                "maxRetainedRegularFDs":self.max_handles,"maxAccountedBytes":self.max_accounted,
                "retainedFDLimit":min(self.maxfiles,256),"snapshotPassLimit":2,
                "observedCapBreachSticky":self.cap_breached,"continuousKernelQuotaClaim":False}
    def snapshot(self,deadline):
        need(not self.cap_breached,"inventory-cap")
        try:return self._snapshot(deadline)
        except InventoryHold as e:
            if e.args==("inventory-cap",):self.cap_breached=True
            raise
    def _snapshot(self,deadline):
        self.tick(deadline);self.check_root()
        for attempt in range(2):
            cur={"observed":set(),"seen_fixed":set(),"immutable":{},"seen_hints":set(),
                 "dirs":set(),"pending":{},"entries":0,"unstable":False}
            self.scan_dir(self.rootfd,(),cur,deadline,root=True)
            # Previously observed but not yet pinned new entries cannot be
            # silently dropped. Already held O_PATH exact identity may ghost.
            for p,ino in self.pending:
                if (p,ino) not in cur["seen_hints"]:self.known(ino,p,cur,unstable=False)
            self.pending=cur["pending"]
            need(set(self.fixed)<=cur["seen_fixed"],"inventory-fixed-change")
            need(set(self.dirs)<=cur["dirs"],"inventory-directory")
            if self.immutable_baseline is not None:
                need(cur["immutable"]==self.immutable_baseline,"inventory-fixed-change")
            total=self.charge(cur);self.tick(deadline);self.check_root();self.tick(deadline)
            if not cur["unstable"] and not self.pending:
                if self.immutable_baseline is None:self.immutable_baseline=cur["immutable"]
                self.snapshots+=1
                return total
            need(attempt==0,"inventory-unstable")
            self.rejoined+=1
        raise InventoryHold("inventory-unstable")

def selftest():
    import tempfile
    from unittest.mock import patch
    positives=negatives=0
    def ok(v):
        nonlocal positives
        need(v,"inventory-entry");positives+=1
    def bad(fn,code):
        nonlocal negatives
        try:fn()
        except InventoryHold as e:need(e.args==(code,),"inventory-entry");negatives+=1
        else:raise InventoryHold("inventory-entry")
    # Combined root-membership and directory-identity violation: either
    # exact rejection is legitimate, but unknown codes and any GO are not.
    def directory_fixture_rejected(fn,expected=None):
        allowed=("inventory-root","inventory-directory")
        if expected is not None and expected not in allowed:return False
        try:fn()
        except InventoryHold as e:
            return e.args in tuple((c,) for c in (allowed if expected is None else (expected,)))
        return False
    def directory_bad(fn,expected=None):
        nonlocal negatives
        need(directory_fixture_rejected(fn,expected),"inventory-entry");negatives+=1
    def synthetic_directory_hold(code):
        raise InventoryHold(code)
    def deadline():return time.monotonic_ns()+100000000
    def role(root,cap=100):
        root.mkdir();(root/"out").mkdir();(root/"tmp").mkdir()
        return OwnedInventory(root,{"out":"flat","tmp":"tree"},
            ("argv.json","metadata.json","native.json","archive.json"),(),cap,152,
            ((),),file_cap=100,log_cap=100,role_limits=True)
    raw_open=os.open
    with tempfile.TemporaryDirectory(prefix="public-inventory-synthetic-") as d:
        top=Path(d)
        def path(n):return top/n
        with role(path("rename")) as inv:
            (inv.root/"out"/"temp.o").write_bytes(b"12345")
            ok(inv.snapshot(deadline())==5)
            called=[]
            def rename(n,flags,*a,**kw):
                if n=="temp.o" and flags&os.O_PATH and not called:
                    called.append(n)
                    os.rename("temp.o","final.o",src_dir_fd=kw["dir_fd"],dst_dir_fd=kw["dir_fd"])
                return raw_open(n,flags,*a,**kw)
            with patch("os.open",side_effect=rename):
                ok(inv.snapshot(deadline())==5 and inv.rejoined==1 and len(inv.handles)==1)
            os.link(inv.root/"out"/"final.o",inv.root/"out"/"alias.o")
            ok(inv.snapshot(deadline())==10 and len(inv.handles)==1)
            (inv.root/"out"/"alias.o").unlink()
            ok(inv.snapshot(deadline())==10)
            held=[h["fd"] for h in inv.handles.values()]+[inv.rootfd]
        for fd in held:
            try:os.fstat(fd)
            except OSError:positives+=1
            else:raise InventoryHold("inventory-entry")
        # Independent V5 counterexample: a first out listing of 17 known
        # regular files is overcap even if all would disappear during open.
        with role(path("cross-category-list"),cap=500) as inv:
            for i in range(17):(inv.root/"tmp"/f"x{i:02}").write_bytes(b"x")
            ok(inv.snapshot(deadline())==17)
            for i in range(17):os.rename(inv.root/"tmp"/f"x{i:02}",inv.root/"out"/f"x{i:02}")
            moved=[]
            def cross_back(n,flags,*a,**kw):
                if n.startswith("x") and flags&os.O_PATH:
                    moved.append(n);os.rename(n,inv.root/"tmp"/n,src_dir_fd=kw["dir_fd"])
                return raw_open(n,flags,*a,**kw)
            with patch("os.open",side_effect=cross_back):
                bad(lambda:inv.snapshot(deadline()),"inventory-cap")
            ok(not moved and inv.cap_breached)
            for i in range(17):os.rename(inv.root/"out"/f"x{i:02}",inv.root/"tmp"/f"x{i:02}")
            bad(lambda:inv.snapshot(deadline()),"inventory-cap")
        # Independently exercise category union, not just list length:
        # every visible out listing is at most 16, but the formerly tmp
        # identity is observed there as a pinned ghost. The old 16 out
        # identities retain their conservative category charge.
        with role(path("cross-category-union"),cap=500) as inv:
            for i in range(16):(inv.root/"out"/f"x{i:02}").write_bytes(b"x")
            (inv.root/"tmp"/"new").write_bytes(b"x")
            ok(inv.snapshot(deadline())==17)
            new_id=ident((inv.root/"tmp"/"new").stat())
            os.rename(inv.root/"out"/"x00",inv.root/"tmp"/"x00")
            os.rename(inv.root/"tmp"/"new",inv.root/"out"/"new")
            moved=[]
            def known_back(n,flags,*a,**kw):
                if n=="new" and flags&os.O_PATH and not moved:
                    moved.append(n);os.rename(n,inv.root/"tmp"/n,src_dir_fd=kw["dir_fd"])
                return raw_open(n,flags,*a,**kw)
            with patch("os.open",side_effect=known_back):
                bad(lambda:inv.snapshot(deadline()),"inventory-cap")
            ok(moved==["new"] and inv.handles[new_id]["categories"]=={"out","tmp"} and inv.cap_breached)
        # The second listing has the same exact count ceiling, before a
        # changed generation or new entry could trigger re-enumeration.
        with role(path("second-list-overcap"),cap=500) as inv:
            for i in range(16):(inv.root/"out"/f"x{i:02}").write_bytes(b"x")
            ok(inv.snapshot(deadline())==16)
            raw_listing=inv.listing;out_id=directory_id((inv.root/"out").stat());seen=[]
            def late_list(fd,due):
                if directory_id(os.fstat(fd))==out_id:
                    seen.append(1)
                    if len(seen)==2:(inv.root/"out"/"extra").write_bytes(b"x")
                return raw_listing(fd,due)
            with patch.object(inv,"listing",side_effect=late_list):
                bad(lambda:inv.snapshot(deadline()),"inventory-cap")
            ok(len(seen)==2 and inv.cap_breached)
            (inv.root/"out"/"extra").unlink()
            bad(lambda:inv.snapshot(deadline()),"inventory-cap")
        # Last root rejoin must complete at or before the same deadline.
        for suffix,end in (("exact",100),("late-one-ns",101)):
            with role(path("final-tick-"+suffix)) as inv:
                clock=[10];checks=[];raw_check=inv.check_root
                def timed_root():
                    raw_check();checks.append(1)
                    if len(checks)==2:clock[0]=end
                with patch.object(inv,"check_root",side_effect=timed_root),patch("time.monotonic_ns",side_effect=lambda:clock[0]):
                    if end==100:ok(inv.snapshot(100)==0 and inv.snapshots==1)
                    else:
                        bad(lambda:inv.snapshot(100),"inventory-deadline")
                        ok(inv.snapshots==0)
                ok(len(checks)==2)
        with role(path("unknown")) as inv:
            ok(inv.snapshot(deadline())==0)
            (inv.root/"out"/"unseen.o").write_bytes(b"ab")
            called=[]
            def vanish(n,flags,*a,**kw):
                if n=="unseen.o" and flags&os.O_PATH and not called:
                    called.append(n);os.unlink(n,dir_fd=kw["dir_fd"])
                return raw_open(n,flags,*a,**kw)
            with patch("os.open",side_effect=vanish):
                bad(lambda:inv.snapshot(deadline()),"inventory-unknown-disappearance")
        with role(path("fixed")) as inv:
            (inv.root/"argv.json").write_text("fixed")
            ok(inv.snapshot(deadline())==5)
            (inv.root/"argv.json").unlink()
            bad(lambda:inv.snapshot(deadline()),"inventory-fixed-change")
        with role(path("ghost"),cap=12) as inv:
            f=inv.root/"out"/"held.o";f.write_bytes(b"123456")
            ok(inv.snapshot(deadline())==6)
            fd=raw_open(f,os.O_WRONLY|os.O_APPEND)
            try:
                f.unlink();os.write(fd,b"abcdefg")
                bad(lambda:inv.snapshot(deadline()),"inventory-cap")
                bad(lambda:inv.snapshot(deadline()),"inventory-cap")
            finally:os.close(fd)
        with role(path("repeat")) as inv:
            (inv.root/"out"/"a.o").write_bytes(b"ab")
            ok(inv.snapshot(deadline())==2)
            changed=[]
            def twice(n,flags,*a,**kw):
                if n in ("a.o","b.o") and flags&os.O_PATH:
                    dest="b.o" if n=="a.o" else "c.o"
                    changed.append(n);os.rename(n,dest,src_dir_fd=kw["dir_fd"],dst_dir_fd=kw["dir_fd"])
                return raw_open(n,flags,*a,**kw)
            with patch("os.open",side_effect=twice):
                bad(lambda:inv.snapshot(deadline()),"inventory-unstable")
            ok(changed==["a.o","b.o"])
        inv=role(path("replace"));ok(inv.snapshot(deadline())==0)
        os.rename(inv.root,path("old"));inv.root.mkdir()
        try:bad(lambda:inv.snapshot(deadline()),"inventory-root")
        finally:inv.close()
        with role(path("symlink")) as inv:
            (top/"target").write_bytes(b"not-output")
            (inv.root/"out"/"bad").symlink_to(top/"target")
            bad(lambda:inv.snapshot(deadline()),"inventory-type")
        # Both violations are simultaneous. Enumeration order is not a
        # production contract. Natural ordering must produce one known H.
        with role(path("directory")) as inv:
            ok(inv.snapshot(deadline())==0)
            os.rename(inv.root/"tmp",inv.root/"oldtmp");(inv.root/"tmp").mkdir()
            directory_bad(lambda:inv.snapshot(deadline()))
        # Independently force both legitimate first failing predicates.
        # The actual production snapshot implementation is unchanged.
        for first,expected in (("oldtmp","inventory-root"),("tmp","inventory-directory")):
            with role(path("directory-order-"+first)) as inv:
                ok(inv.snapshot(deadline())==0)
                os.rename(inv.root/"tmp",inv.root/"oldtmp");(inv.root/"tmp").mkdir()
                raw_listing=inv.listing;seen=[]
                def ordered_listing(fd,due):
                    names=raw_listing(fd,due)
                    if fd==inv.rootfd:
                        need(first in names and "oldtmp" in names and "tmp" in names,"inventory-entry")
                        seen.append(first)
                        return {first:names[first],**{n:i for n,i in names.items() if n!=first}}
                    return names
                with patch.object(inv,"listing",side_effect=ordered_listing):
                    directory_bad(lambda:inv.snapshot(deadline()),expected)
                ok(seen==[first])
        # Exact combined-test predicate does not treat a successful snapshot,
        # unrelated HOLD, unexpected code or wrong single expected code as H.
        ok(not directory_fixture_rejected(lambda:None))
        for wrong in ("inventory-entry","inventory-cap","unrecognized-synthetic"):
            ok(not directory_fixture_rejected(lambda wrong=wrong:synthetic_directory_hold(wrong)))
        ok(not directory_fixture_rejected(lambda:synthetic_directory_hold("inventory-root"),"inventory-directory"))
        ok(not directory_fixture_rejected(lambda:synthetic_directory_hold("inventory-directory"),"inventory-root"))
        with role(path("directory-identity")) as inv:
            ok(inv.snapshot(deadline())==0)
            other=top/"tmp-moved";os.rename(inv.root/"tmp",other);(inv.root/"tmp").mkdir()
            bad(lambda:inv.snapshot(deadline()),"inventory-directory")
        with role(path("short")) as inv:
            bad(lambda:inv.snapshot(time.monotonic_ns()-1),"inventory-deadline")
        with role(path("filecap"),cap=500) as inv:
            (inv.root/"out"/"large.o").write_bytes(b"x"*101)
            bad(lambda:inv.snapshot(deadline()),"inventory-cap")
        root=path("global");root.mkdir();(root/"units").mkdir();(root/"control").mkdir()
        (root/"units"/"0000").mkdir();(root/"units"/"0001").mkdir()
        prior=root/"units"/"0000"/"prior.o";prior.write_bytes(b"prior")
        with OwnedInventory(root,{"units":"tree","control":"flat"},(),(),100,12000,
              (("units","0001"),("control","selected.stdout"))) as inv:
            ok(inv.snapshot(deadline())==5 and not inv.handles)
            (root/"units"/"0001"/"now.o").write_bytes(b"now")
            ok(inv.snapshot(deadline())==8 and len(inv.handles)==1)
            prior.write_bytes(b"changed")
            bad(lambda:inv.snapshot(deadline()),"inventory-fixed-change")
    return {"positive":positives,"negative":negatives,"actualActorStarts":0,
            "syntheticDescriptorIdentityAndBoundedRejoin":True,
            "continuousKernelQuotaClaim":False}
