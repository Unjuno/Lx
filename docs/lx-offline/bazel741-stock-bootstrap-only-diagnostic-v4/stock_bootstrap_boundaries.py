#!/usr/bin/env python3
"""Source-only authenticated stock Bazel installation bootstrap boundaries.

One separate stock batch version actor, no repository or target analysis.
The caller must supply the exact same-owned official binary, the independently
streamed ZIP prefix proof, the selected whole-job guard, and actual launch
release. No extraction, subprocess or network occurs in these helpers.
"""
import hashlib, json, os, re, stat, time
from pathlib import Path
from contextlib import ExitStack

M=1024*1024
BAZEL=[59580428,"c97f02133adce63f0c28678ac1f21d65fa8255c80429b588aeeba8a1fac6202b"]
MAX_INSTALL=768*M
MAX_MEMBER=256*M
MAX_FILES=20000
MAX_DIRS=4096
MAX_DEPTH=32
CAP=1024*M
LOG_CAP=16*M
FD_LIMIT=256
CHUNK=M
JAVA="embedded_tools/jdk/bin/java"
KEY="install_base_key"
HEX=re.compile(r"[0-9a-f]{64}\Z")
TEMP=re.compile(r"install\.tmp\.[A-Za-z0-9]{6}\Z")
CODES=frozenset(("family-inventory-root","family-inventory-directory","family-inventory-name",
 "family-inventory-entry","family-inventory-fixed-change","family-inventory-unstable",
 "family-inventory-cap","family-inventory-deadline","family-inventory-type",
 "family-inventory-close"))
class Hold(Exception):pass
def need(ok,code):
    if not ok:raise Hold(code)
def tick(d):
    need(type(d) is int and time.monotonic_ns()<=d,"family-inventory-deadline")
def st9(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def did(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid)
def ino(s):return (s.st_dev,s.st_ino,stat.S_IFMT(s.st_mode))
def path_abs(p):
    need(type(p) is str and p.startswith("/") and not any(x in p for x in ("\0","\n","\r",":")) and
         all(x not in ("",".","..") for x in p[1:].split("/")) and len(os.fsencode(p))<4096,
         "family-inventory-root")
    return Path(p)
def parts(n):
    need(type(n) is str and 0<len(n)<4096 and all(32<=ord(x)<=126 for x in n) and
         "\\" not in n and ":" not in n and len(n.split("/"))<=MAX_DEPTH and
         all(x not in ("",".","..") and len(x)<=255 for x in n.split("/")),
         "family-inventory-name")
    return tuple(n.split("/"))
def pin(x,cap):
    need(type(x) is list and len(x)==2 and type(x[0]) is int and 0<=x[0]<=cap and
         type(x[1]) is str and HEX.fullmatch(x[1]),"family-inventory-entry")
    return x
def manifest_rows(z):
    need(type(z) is dict and set(z)=={"status","archiveCentralEntries","archiveSelfExtractPrefixBytes",
         "actualSelectedInstallFiles","actualSelectedLogicalDirectoryCount","actualSelectedLogicalBytes",
         "actualIgnoredSuffixEntries","actualDirectoryEntriesSkippedInPrefix","actualInstallMemberRows",
         "actualAllSelectedDeclaredAndStreamedSizesAndCRCExact","actualNoSymlinkOrTraversalOrOverlap",
         "actualNoExtractionOrContinuousDiskQuotaClaim","actualOfficialBazelPin"} and
         z.get("status")=="GO-exact-streamed-install-prefix-only" and
         z.get("actualOfficialBazelPin")==BAZEL and
         z.get("actualAllSelectedDeclaredAndStreamedSizesAndCRCExact") is True and
         z.get("actualNoSymlinkOrTraversalOrOverlap") is True and
         z.get("actualNoExtractionOrContinuousDiskQuotaClaim") is True and
         all(type(z[k]) is int and 0<=z[k]<=MAX_FILES for k in
             ("archiveCentralEntries","actualIgnoredSuffixEntries","actualDirectoryEntriesSkippedInPrefix")) and
         type(z["archiveSelfExtractPrefixBytes"]) is int and 0<=z["archiveSelfExtractPrefixBytes"]<=BAZEL[0] and
         all(type(z[k]) is int and z[k]>=0 for k in ("actualSelectedInstallFiles","actualSelectedLogicalDirectoryCount","actualSelectedLogicalBytes")),
         "family-inventory-entry")
    x=z["actualInstallMemberRows"];need(type(x) is list and 1<=len(x)<=MAX_FILES,"family-inventory-cap")
    fs={};ds=set();n=0;path_bytes=0
    for r in x:
        need(type(r) is dict and set(r)=={"path","bytes","sha256"},"family-inventory-entry")
        p=parts(r["path"]);v=pin([r["bytes"],r["sha256"]],MAX_MEMBER)
        need(p not in fs,"family-inventory-entry")
        fs[p]=v;n+=v[0];path_bytes+=len(r["path"])
        need(n<=MAX_INSTALL and path_bytes<=8*M,"family-inventory-cap")
        ds.update(p[:i] for i in range(1,len(p)))
        need(len(ds)<=MAX_DIRS,"family-inventory-cap")
    need(len(fs)+len(ds)+1<=MAX_FILES and sum(len("/".join(p)) for p in ds)<=8*M,
         "family-inventory-cap")
    need(tuple([KEY])==next(reversed(fs)) and tuple(JAVA.split("/")) in fs and
         0<fs[(KEY,)][0]<=4096 and 0<fs[tuple(JAVA.split("/"))][0]<=LOG_CAP and
         not set(fs)&ds and z["actualSelectedInstallFiles"]==len(fs) and
         z["actualSelectedLogicalDirectoryCount"]==len(ds) and
         z["actualSelectedLogicalBytes"]==n and
         z["archiveCentralEntries"]==len(fs)+z["actualDirectoryEntriesSkippedInPrefix"]+z["actualIgnoredSuffixEntries"],
         "family-inventory-entry")
    # Java executable on first observation must fit the existing file-log
    # bound and same 100 ms sampling deadline. No unobserved tool exception.
    return fs,ds,n
def canonical_pin(x,cap):
    try:raw=json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
    except (ValueError,TypeError,UnicodeError):raise Hold("family-inventory-entry") from None
    need(0<len(raw)<=cap,"family-inventory-cap")
    return [len(raw),hashlib.sha256(raw).hexdigest()]
def manifest_pin(z):
    manifest_rows(z)
    return canonical_pin(z,16*M)
def plan_pin(plan):
    return canonical_pin(plan,M)
def root_fd(p):
    need(isinstance(p,Path) and p.is_absolute() and p.resolve(strict=True)==p,
         "family-inventory-root")
    a=p.lstat();fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        b=os.fstat(fd)
        need(stat.S_ISDIR(a.st_mode) and did(a)==did(b)==did(p.lstat()) and
             a.st_uid==os.getuid() and not (a.st_mode&0o022),"family-inventory-root")
        return fd
    except BaseException:os.close(fd);raise
def fd_dir(parent,name,dev):
    a=os.stat(name,dir_fd=parent,follow_symlinks=False)
    need(stat.S_ISDIR(a.st_mode) and a.st_uid==os.getuid() and
         a.st_dev==dev and not (a.st_mode&0o022),"family-inventory-directory")
    fd=os.open(name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=parent)
    try:
        need(did(a)==did(os.fstat(fd))==did(os.stat(name,dir_fd=parent,follow_symlinks=False)),
             "family-inventory-directory")
        return fd
    except BaseException:os.close(fd);raise
def names(fd,d,cap):
    out={}
    with os.scandir(fd) as it:
        for e in it:
            tick(d);p=parts(e.name);need(len(p)==1 and e.name not in out and
                 0<e.inode() and len(out)<cap,"family-inventory-cap")
            out[e.name]=e.inode()
    return out
def same_at(p,n,fd,expected):
    need(st9(os.fstat(fd))==expected==st9(os.stat(n,dir_fd=p,follow_symlinks=False)),
         "family-inventory-fixed-change")
def hash_file(parent,name,pin0,dev,d):
    a=os.stat(name,dir_fd=parent,follow_symlinks=False)
    need(stat.S_ISREG(a.st_mode) and a.st_uid==os.getuid() and a.st_dev==dev and a.st_nlink==1 and
         not (a.st_mode&0o7022) and a.st_mode&0o111==0o111 and a.st_size==pin0[0],
         "family-inventory-type")
    fd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=parent)
    try:
        q=st9(a);same_at(parent,name,fd,q)
        h=hashlib.sha256();total=0
        while True:
            tick(d);b=os.read(fd,CHUNK)
            if not b:break
            total+=len(b);need(total<=pin0[0],"family-inventory-cap");h.update(b)
        need([total,h.hexdigest()]==pin0,"family-inventory-fixed-change")
        same_at(parent,name,fd,q);tick(d)
        return q,a.st_blocks*512
    finally:os.close(fd)
def link_exact(parent,name,wanted,targetfd,targetid,d):
    tick(d);a=os.stat(name,dir_fd=parent,follow_symlinks=False)
    need(stat.S_ISLNK(a.st_mode) and a.st_uid==os.getuid() and a.st_nlink==1,
         "family-inventory-type")
    fd=os.open(name,os.O_PATH|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=parent)
    try:
        same_at(parent,name,fd,st9(a))
        # Linux readlinkat on the retained symlink descriptor, not traversal.
        q=os.readlink("",dir_fd=fd)
        need(q==str(wanted) and a.st_size==len(os.fsencode(q)) and
             did(os.fstat(targetfd))==targetid==did(wanted.lstat()),
             "family-inventory-fixed-change")
        same_at(parent,name,fd,st9(a));tick(d)
        return st9(a)
    finally:os.close(fd)
def verify_marker_fd(parent,name,fd,marker_pin,marker_stat,d):
    tick(d);expected=tuple(marker_stat)
    need(pin(marker_pin,4096)[0]>0 and type(marker_stat) is list and len(expected)==9 and
         all(type(x) is int and x>=0 for x in expected) and stat.S_ISREG(expected[2]) and expected[3]==1,
         "family-inventory-entry")
    same_at(parent,name,fd,expected)
    raw=os.pread(fd,4097,0)
    need([len(raw),hashlib.sha256(raw).hexdigest()]==marker_pin and len(raw)==expected[6],
         "family-inventory-fixed-change")
    same_at(parent,name,fd,expected);tick(d)
    return True
def verify_complete_tree(install,z,d):
    """Actual post-release complete authentic file/SHA tree, no live claim."""
    fs,ds,total=manifest_rows(z)
    seen={};dirs={};allocated=0;child_names={}
    for q in set(fs)|ds:child_names.setdefault(q[:-1],set()).add(q[-1])
    root=root_fd(install);base=os.fstat(root);dev=base.st_dev
    def walk(fd,path,hashing):
        nonlocal allocated
        tick(d);before=st9(os.fstat(fd));ls=names(fd,d,MAX_FILES+MAX_DIRS)
        required=child_names.get(path,set())
        need(set(ls)==required,"family-inventory-entry")
        if hashing:dirs[path]=before;allocated+=os.fstat(fd).st_blocks*512
        else:need(dirs[path]==before,"family-inventory-fixed-change")
        for name in sorted(ls):
            p=path+(name,);tick(d)
            s=os.stat(name,dir_fd=fd,follow_symlinks=False)
            need(s.st_ino==ls[name],"family-inventory-unstable")
            if p in ds:
                sub=fd_dir(fd,name,dev)
                try:walk(sub,p,hashing);need(st9(os.fstat(sub))==st9(os.stat(name,dir_fd=fd,follow_symlinks=False)),"family-inventory-fixed-change")
                finally:os.close(sub)
            elif hashing:
                q,n=hash_file(fd,name,fs[p],dev,d);seen[p]=q;allocated+=n
            else:need(st9(s)==seen[p],"family-inventory-fixed-change")
            need(allocated<=CAP,"family-inventory-cap")
        need(before==st9(os.fstat(fd)) and names(fd,d,MAX_FILES+MAX_DIRS)==ls,
             "family-inventory-unstable")
    try:
        walk(root,(),True);walk(root,(),False)
        need(set(seen)==set(fs) and set(dirs)==ds|{()} and st9(os.fstat(root))==st9(install.lstat()),
             "family-inventory-fixed-change")
        rows=[{"path":"/".join(p),"pin":fs[p],"stat9":list(seen[p])} for p in sorted(fs)]
        return {"actualCompleteInstallSHAAndStatTree":True,"actualInstallRootIdentity":list(did(base)),
                "actualInstallRootStat9":list(st9(os.fstat(root))),
                "actualInstallMemberRows":rows,"actualInstallDirectoryRows":[
                    {"path":"/".join(p),"stat9":list(dirs[p])} for p in sorted(dirs)],
                "actualInstallKeyPin":fs[(KEY,)],"actualEmbeddedJavaPin":fs[tuple(JAVA.split("/"))],
                "actualLogicalFileBytes":total,"actualMeasuredAllocated512ByteBlocksBytes":allocated,
                "actualNoContinuousQuotaOrUnobservedMutationClaim":True}
    finally:os.close(root)
def inspect_owned_bazel_and_identity(binary,inspect_official_bazel,d):
    """Call only the exact previously independently verified ZIP helper.
    The actual source controller must pin that function/module before use.
    No new executable or extraction; exact owned canonical generation.
    """
    tick(d);need(binary.resolve(strict=True)==binary,"family-inventory-entry")
    a=binary.lstat();need(stat.S_ISREG(a.st_mode) and a.st_uid==os.getuid() and
         a.st_nlink==1 and a.st_size==BAZEL[0],"family-inventory-entry")
    z=inspect_official_bazel(binary);tick(d);manifest_rows(z)
    need(st9(a)==st9(binary.lstat()),"family-inventory-fixed-change")
    return {"actualExactStreamedInstallManifest":z,"actualExactStreamedInstallManifestPin":manifest_pin(z),
            "actualOfficialBinaryStat9":list(st9(a)),
            "actualOfficialBinaryPin":BAZEL,"actualPublicMaterialAndOfficialBinarySameDescriptorVerified":True}

def prepare_bootstrap(p,z,d):
    """Only exact public same-run plan; caller owns actual flags, I/O, release."""
    fs,ds,n=manifest_rows(z);zpin=manifest_pin(z)
    need(z==p["actualExactStreamedInstallManifest"] and zpin==p["actualExactStreamedInstallManifestPin"] and
         p["actualPublicMaterialAndOfficialBinarySameDescriptorVerified"] is True and
         p["actualFiniteWholeJobProfileAndNetworkClosedQualified"] is True and
         p["actualOwnedFreshBootstrapRoot"] is True and p["actualNoPrivateData"] is True,
         "family-inventory-root")
    root=path_abs(p["actualOwnedBootstrapRootPath"]);public=path_abs(p["actualPublicMaterialRoot"])
    need(root!=public and root not in public.parents and public not in root.parents,
         "family-inventory-root")
    binary=path_abs(p["actualBazelExecutable"])
    need(public in binary.parents and binary.resolve(strict=True)==binary and
         st9(binary.lstat())==tuple(p["actualOfficialBinaryStat9"]) and
         p["actualOfficialBinaryPin"]==BAZEL and stat.S_ISREG(binary.lstat().st_mode),
         "family-inventory-entry")
    fds=[]
    try:
        for q in (root,root/"out",root/"out"/"workspace",root/"out"/"home",root/"tmp",root/"control"):
            fd=root_fd(q);fds.append(fd)
        need(set(names(fds[0],d,16))=={"out","tmp","control"} and
             set(names(fds[1],d,16))=={"workspace","home"} and
             not any(names(f,d,16) for f in fds[2:5]) and
             set(names(fds[5],d,16))=={"bootstrap-plan.pin"},"family-inventory-root")
        cwd=root/"out"/"workspace"
        need(len(cwd.parts)<=MAX_DEPTH and all(not os.path.lexists(a/k)
             for a in (cwd,*cwd.parents) for k in ("WORKSPACE","WORKSPACE.bazel","MODULE.bazel","REPO.bazel")),
             "family-inventory-root");tick(d)
        plan=os.stat("bootstrap-plan.pin",dir_fd=fds[5],follow_symlinks=False)
        need(stat.S_ISREG(plan.st_mode) and plan.st_uid==os.getuid() and plan.st_nlink==1 and
             0<plan.st_size<=4096,"family-inventory-entry")
        marker=pin(p["actualBootstrapPlanControlPin"],4096)
        fd=os.open("bootstrap-plan.pin",os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=fds[5])
        try:
            same_at(fds[5],"bootstrap-plan.pin",fd,st9(plan));raw=os.read(fd,4097)
            need([len(raw),hashlib.sha256(raw).hexdigest()]==marker and len(raw)==plan.st_size,
                 "family-inventory-fixed-change")
            same_at(fds[5],"bootstrap-plan.pin",fd,st9(plan));tick(d)
        finally:os.close(fd)
        dsize=os.fstatvfs(fds[0]).f_frsize
        need(type(dsize) is int and 512<=dsize<=65536 and dsize&(dsize-1)==0,
             "family-inventory-root")
        # Conservative admission for logical payload rounding and directory
        # blocks; actual physical allocation separate measurement, not quota.
        reservation=n+(len(fs)+len(ds)+1)*dsize
        need(reservation+plan.st_size<=CAP and len(fs)+len(ds)+1+12<=MAX_FILES,
             "family-inventory-cap")
        uid=p["actualObservedHostUserName"]
        need(type(uid) is str and re.fullmatch(r"[A-Za-z0-9_.-]{1,64}",uid),
             "family-inventory-root")
        bins=[path_abs(v) for v in p["actualVerifiedNativeHostBinDirectories"]]
        need(1<=len(bins)<=16 and len(set(bins))==len(bins),"family-inventory-root")
        for b in bins:
            need(b.resolve(strict=True)==b and b.is_dir(),"family-inventory-root")
        out=root/"out";install=out/"install"
        argv=[str(binary),"--batch","--ignore_all_rc_files","--noautodetect_server_javabase",
              "--install_base="+str(install),"--output_base="+str(out/"base"),
              "--output_user_root="+str(out/"user"),
              "--host_jvm_args=-Xms64m","--host_jvm_args=-Xmx512m",
              "--host_jvm_args=-Xss512k","--host_jvm_args=-XX:ReservedCodeCacheSize=96m",
              "--host_jvm_args=-XX:MaxMetaspaceSize=256m",
              "--host_jvm_args=-XX:CompressedClassSpaceSize=64m",
              "--host_jvm_args=-XX:ActiveProcessorCount=1","--host_jvm_args=-XX:+UseSerialGC",
              "version","--gnu_format"]
        env={"PATH":":".join(map(str,bins)),"HOME":str(out/"home"),"USER":uid,"LOGNAME":uid,
             "LANG":"C","LC_ALL":"C","TMPDIR":str(root/"tmp")}
        return {"argv":argv,"cwd":str(out/"workspace"),"exactCleanEnvironment":env,
                "actualExpectedStdout":"bazel 7.4.1\n","actualBootstrapInitialOwnedBytes":plan.st_size,
                "actualBootstrapPlanControlPin":marker,"actualBootstrapPlanControlStat9":list(st9(plan)),
                "actualExactStreamedInstallManifestPin":zpin,
                "actualBootstrapReservedLogicalAndBlockAdmissionBytes":reservation,
                "actualInstallPayloadLogicalBytes":n,"actualBootstrapInstallPath":str(install),
                "actualBootstrapJavaPath":str(install/JAVA),"actualBootstrapJavaPin":fs[tuple(JAVA.split("/"))],
                "actualExactBootstrapBinaryStat9":p["actualOfficialBinaryStat9"],
                "actualBootstrapNoRepositoryOrTargetRoot":True,"actualNoActorStarted":True}
    finally:
        for fd in reversed(fds):os.close(fd)

class BootstrapInventory:
    """Only one source-reserved install generation; all other observed paths
    are bounded sampled regular/dir or the sole stock install symlink. Unknown
    vanished/changed paths H, no arbitrary retarget/traversal or continuous
    physical quota assertion. Exact final install file hashes are separate.
    """
    def __init__(self,root,policy,cap,entries,filecap,logcap):
        need((cap,entries,filecap,logcap)==(CAP,MAX_FILES,MAX_MEMBER,LOG_CAP) and
             policy.get("actualExactSelectedStockBazelInventoryQualified") is True and
             policy.get("actualExactSelectedStockBazelBootstrapOnly") is True,
             "family-inventory-root")
        self.root=root;self.plan=policy["actualExactBootstrapPlan"];self.z=policy["actualExactStreamedInstallManifest"]
        self.fs,self.ds,self.logical=manifest_rows(self.z)
        self.manifest_pin=manifest_pin(self.z);self.plan_pin=plan_pin(self.plan)
        need(self.manifest_pin==self.plan["actualExactStreamedInstallManifestPin"],"family-inventory-fixed-change")
        self.reserved_entries=len(self.fs)+len(self.ds)+1
        self.reserve=self.plan["actualBootstrapReservedLogicalAndBlockAdmissionBytes"]
        self.rootfd=root_fd(root);self.rootid=did(os.fstat(self.rootfd));self.dev=self.rootid[0]
        self.outfd=None;self.installfd=None;self.installid=None;self.installname=None
        self.reg={};self.dirs={};self.link=None;self.closed=False;self.cap_breached=False
        self.max_amount=0;self.maxfd=0;self.snapshots=0;self.transitions=0
        self.final_other_allocated=0;self.max_allocated_observed_with_reserve=0
        self.java_pinned=None
        try:
            self.outfd=fd_dir(self.rootfd,"out",self.dev)
            self.outid=did(os.fstat(self.outfd))
            block=os.fstatvfs(self.rootfd).f_frsize
            need(type(block) is int and 512<=block<=65536 and block&(block-1)==0 and
                 self.reserve==self.logical+(len(self.fs)+len(self.ds)+1)*block and
                 self.reserve+self.plan["actualBootstrapInitialOwnedBytes"]<=CAP and
                 self.plan["actualBootstrapInstallPath"]==str(root/"out"/"install") and
                 self.plan["actualBootstrapJavaPin"]==self.fs[tuple(JAVA.split("/"))] and
                 self.plan["actualBootstrapJavaPath"]==str(root/"out"/"install"/JAVA),
                 "family-inventory-root")
            self.fd_bound()
        except BaseException:
            self.close();raise
    def fd_bound(self,transient=0):
        n=1+(self.outfd is not None)+(self.installfd is not None)+len(self.reg)+transient
        if n>FD_LIMIT:
            self.cap_breached=True;raise Hold("family-inventory-cap")
        self.maxfd=max(self.maxfd,n)
    def check_root(self,d):
        tick(d)
        need(not self.closed and did(os.fstat(self.rootfd))==self.rootid==did(self.root.lstat()) and
             did(os.fstat(self.outfd))==self.outid==did(os.stat("out",dir_fd=self.rootfd,follow_symlinks=False)),
             "family-inventory-root")
    def install_names(self,d,depth):
        self.fd_bound(depth+1);row=names(self.outfd,d,16)
        candidates=[k for k in row if k=="install" or TEMP.fullmatch(k)]
        need(len(candidates)<=1 and all(k in ("workspace","home","base","user","install") or TEMP.fullmatch(k) for k in row),
             "family-inventory-entry")
        return row,candidates
    def bind_install(self,d,required=False,depth=0):
        self.check_root(d);row,cands=self.install_names(d,depth)
        if not cands:
            need(self.installfd is None and not required,"family-inventory-fixed-change")
            return None
        name=cands[0];self.fd_bound(depth+1)
        fd=fd_dir(self.outfd,name,self.dev)
        try:
            x=did(os.fstat(fd));need(x[1]==row[name],"family-inventory-unstable")
            if self.installfd is None:
                self.installid=x;self.installname=name;self.installfd=fd;fd=None
            else:
                need(did(os.fstat(self.installfd))==x==self.installid,
                     "family-inventory-fixed-change")
                if name!=self.installname:
                    need(TEMP.fullmatch(self.installname) is not None and name=="install" and self.transitions==0,
                         "family-inventory-fixed-change")
                    self.installname=name;self.transitions=1
            need(not required or self.installname=="install","family-inventory-fixed-change")
            self.fd_bound(depth+(fd is not None));tick(d)
            return self.installid
        finally:
            if fd is not None:os.close(fd)
    def bind_java(self,exe,d):
        # Called only for the observed selected rooted process executable.
        # Exact final directory generation, exact archive member path/SHA,
        # no source-inferred stat. Only this one dynamic binding.
        need(exe==self.plan["actualBootstrapJavaPath"],"family-inventory-entry")
        self.bind_install(d,True)
        p=tuple(JAVA.split("/"))
        with ExitStack() as stack:
            fd=self.installfd
            for i,k in enumerate(p[:-1]):
                tick(d);self.fd_bound(i+1)
                nf=fd_dir(fd,k,self.dev);stack.callback(os.close,nf);fd=nf
            self.fd_bound(len(p));q,_=hash_file(fd,p[-1],self.fs[p],self.dev,d)
        self.bind_install(d,True)
        need(tuple(q)==st9(Path(exe).lstat()) and Path(exe).resolve(strict=True)==Path(exe),
             "family-inventory-fixed-change")
        if self.java_pinned is None:self.java_pinned=q
        else:need(self.java_pinned==q,"family-inventory-fixed-change")
        tick(d);return list(q)
    def add_regular(self,fd,name,path,s,depth,d):
        need(stat.S_ISREG(s.st_mode) and s.st_uid==os.getuid() and s.st_dev==self.dev and
             s.st_nlink==1 and not (s.st_mode&0o7022),"family-inventory-type")
        q=ino(s)
        if path not in self.reg:
            self.fd_bound(depth+1)
            mode=os.O_RDONLY if path==("control","bootstrap-plan.pin") else os.O_PATH
            h=os.open(name,mode|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=fd)
            try:
                a=os.fstat(h);need(ino(a)==q and a.st_nlink==1 and stat.S_ISREG(a.st_mode),
                     "family-inventory-unstable")
                need(not any(v[1]==q for v in self.reg.values()),"family-inventory-fixed-change")
                self.reg[path]=[h,q,0,0]
            except BaseException:os.close(h);raise
        h,old,_,_=self.reg[path]
        a=os.fstat(h);b=os.stat(name,dir_fd=fd,follow_symlinks=False)
        need(ino(a)==old==q==ino(b) and all(x.st_uid==os.getuid() and x.st_nlink==1 and
             stat.S_ISREG(x.st_mode) and not (x.st_mode&0o7022) for x in (a,b)),
             "family-inventory-fixed-change")
        if path==("control","bootstrap-plan.pin"):
            verify_marker_fd(fd,name,h,self.plan["actualBootstrapPlanControlPin"],
                             self.plan["actualBootstrapPlanControlStat9"],d)
        limit=LOG_CAP if path and path[0]=="control" else MAX_MEMBER
        largest=max(s.st_size,a.st_size,b.st_size,self.reg[path][2])
        if not 0<=largest<=limit:
            self.cap_breached=True;raise Hold("family-inventory-cap")
        self.reg[path][2]=largest
        self.reg[path][3]=max(self.reg[path][3],s.st_blocks*512,a.st_blocks*512,b.st_blocks*512)
        if self.reserve+sum(v[2] for v in self.reg.values())>CAP or self.reserve+sum(v[3] for v in self.reg.values())>CAP:
            self.cap_breached=True;raise Hold("family-inventory-cap")
        self.fd_bound(depth)
    def snapshot(self,d):
        self.check_root(d);self.bind_install(d);live=set();dirs=set();link_seen=False;dir_blocks=link_blocks=0
        def scan(fd,path,depth):
            nonlocal link_seen,dir_blocks,link_blocks
            tick(d);need(depth<=MAX_DEPTH,"family-inventory-cap")
            self.fd_bound(depth+1);a=did(os.fstat(fd));ls=names(fd,d,MAX_FILES+MAX_DIRS)
            if self.reserved_entries+len(live)+len(dirs)+1+link_seen>MAX_FILES:
                self.cap_breached=True;raise Hold("family-inventory-cap")
            if path in self.dirs:need(self.dirs[path]==a,"family-inventory-fixed-change")
            else:self.dirs[path]=a
            dirs.add(path);dir_blocks+=os.fstat(fd).st_blocks*512
            need(len(dirs)<=MAX_DIRS,"family-inventory-cap")
            if not path:need(set(ls)=={"out","tmp","control"},"family-inventory-root")
            if path==("out",):
                need({"home","workspace"}<=set(ls) and all(k in ("workspace","home","base","user","install") or TEMP.fullmatch(k) for k in ls),"family-inventory-entry")
            if path==("out","workspace"):need(not ls,"family-inventory-entry")
            if path==("control",):
                need(set(ls)<={"bootstrap-plan.pin","bootstrap.stdout","bootstrap.stderr"} and
                     "bootstrap-plan.pin" in ls,"family-inventory-entry")
            if path==("out","base"):
                need(not set(ls)&{"external","execroot","repository-cache","bazel-out"},
                     "family-inventory-entry")
            for name in sorted(ls):
                p=path+(name,);tick(d)
                if path==("out",) and (name=="install" or TEMP.fullmatch(name)):
                    # Source reservation covers exactly this whole generation.
                    # No traversal/claim of complete live inner inventory.
                    self.bind_install(d,depth=depth)
                    need(self.installname==name or (name!=self.installname and
                         TEMP.fullmatch(name) and self.installname=="install" and self.installid[1]==ls[name]),
                         "family-inventory-fixed-change")
                    continue
                x=os.stat(name,dir_fd=fd,follow_symlinks=False)
                need(x.st_ino==ls[name],"family-inventory-unstable")
                if p==("out","base","install"):need(stat.S_ISLNK(x.st_mode),"family-inventory-type")
                if len(p)==1 or path==("out",):need(stat.S_ISDIR(x.st_mode),"family-inventory-type")
                if path==("control",):need(stat.S_ISREG(x.st_mode),"family-inventory-type")
                if stat.S_ISLNK(x.st_mode):
                    need(p==("out","base","install"),"family-inventory-type")
                    self.bind_install(d,True,depth);self.fd_bound(depth+1)
                    q=link_exact(fd,name,self.root/"out"/"install",self.installfd,self.installid,d)
                    need(self.link is None or self.link==q,"family-inventory-fixed-change")
                    self.link=q;link_seen=True;link_blocks=x.st_blocks*512
                elif stat.S_ISDIR(x.st_mode):
                    self.fd_bound(depth+1);child=fd_dir(fd,name,self.dev)
                    try:scan(child,p,depth+1);need(did(os.fstat(child))==did(os.stat(name,dir_fd=fd,follow_symlinks=False)),
                         "family-inventory-fixed-change")
                    finally:os.close(child)
                else:
                    if self.reserved_entries+len(live)+len(dirs)+1+link_seen>MAX_FILES:
                        self.cap_breached=True;raise Hold("family-inventory-cap")
                    live.add(p);self.add_regular(fd,name,p,x,depth,d)
            self.fd_bound(depth+1);post=names(fd,d,MAX_FILES+MAX_DIRS)
            if post!=ls and path==("out",):
                # One directly rejoined, identical inode temp→final spelling
                # is the only accepted changed listing; all other changes H.
                old=[k for k in ls if TEMP.fullmatch(k)]
                need(len(old)==1 and "install" not in ls,"family-inventory-unstable")
                self.bind_install(d,True,depth)
                q=dict(ls);v=q.pop(old[0]);q["install"]=v
                need(post==q and self.installid[1]==v,"family-inventory-unstable")
            else:need(post==ls,"family-inventory-unstable")
            need(did(os.fstat(fd))==a,"family-inventory-fixed-change")
        try:
            scan(self.rootfd,(),0);self.check_root(d)
            need(live==set(self.reg) and dirs==set(self.dirs) and (self.link is None or link_seen),
                 "family-inventory-fixed-change")
            if self.reserved_entries+len(live)+len(dirs)+link_seen>MAX_FILES:
                self.cap_breached=True;raise Hold("family-inventory-cap")
            amount=self.reserve+sum(v[2] for v in self.reg.values())+(self.link[6] if self.link else 0)
            allocated=dir_blocks+link_blocks+sum(v[3] for v in self.reg.values())
            if amount>CAP or self.reserve+allocated>CAP:
                self.cap_breached=True;raise Hold("family-inventory-cap")
            self.final_other_allocated=allocated
            self.max_allocated_observed_with_reserve=max(self.max_allocated_observed_with_reserve,self.reserve+allocated)
            self.max_amount=max(self.max_amount,amount);self.snapshots+=1;tick(d)
            return amount
        except BaseException:raise
    def metrics(self):
        return {"completeSnapshots":self.snapshots,"boundedReenumerations":self.transitions,
                "maxRetainedRegularFDs":self.maxfd,"maxAccountedBytes":self.max_amount,
                "retainedFDLimit":FD_LIMIT,"snapshotPassLimit":2,
                "observedCapBreachSticky":self.cap_breached,"continuousKernelQuotaClaim":False,
                "sourceReservedInstallBytes":self.reserve,
                "sourceReservedInstallEntries":self.reserved_entries,
                "actualCompleteLiveInstallFileInventory":False,
                "actualObservedInstallRootIdentity":None if self.installid is None else list(self.installid),
                "actualObservedFinalInstallLink":self.link is not None,
                "actualEmbeddedJavaProvisionalBound":self.java_pinned is not None,
                "actualBootstrapPlanPin":self.plan_pin,"actualExactStreamedInstallManifestPin":self.manifest_pin,
                "actualObservedEmbeddedJavaStat9":None if self.java_pinned is None else list(self.java_pinned),
                "actualFinalOtherAllocatedSampleUpperBytes":self.final_other_allocated,
                "actualMaxObservedAllocatedPlusInstallReservationBytes":self.max_allocated_observed_with_reserve}
    def close(self):
        if self.closed:return
        self.closed=True;err=False
        fds=[v[0] for v in self.reg.values()]+[self.installfd,self.outfd,self.rootfd]
        self.reg.clear()
        for fd in fds:
            if fd is not None:
                try:os.close(fd)
                except OSError:err=True
        need(not err,"family-inventory-close")

def verify_bootstrap_stdout(path,d):
    need(path.resolve(strict=True)==path,"family-inventory-entry")
    s=path.lstat();expected=b"bazel 7.4.1\n"
    need(stat.S_ISREG(s.st_mode) and s.st_uid==os.getuid() and s.st_nlink==1 and
         s.st_size==len(expected),"family-inventory-entry")
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        tick(d);x=os.read(fd,len(expected)+1)
        need(x==expected and st9(s)==st9(os.fstat(fd))==st9(path.lstat()),
             "family-inventory-fixed-change");tick(d)
        return [len(x),hashlib.sha256(x).hexdigest()]
    finally:os.close(fd)
def finalize_bootstrap(root,z,plan,terminal,post_guard,d):
    """Post-release complete tree/marker proof. No child, no retry.
    post_guard is the exact independently selected same-run resource gate.
    """
    need(terminal["status"]=="GO" and terminal["rootStarts"]==1 and terminal["rootRC"]==0 and
         terminal["rootPIDFDReady"] is True and terminal["rootDirectOwnedWait"] is True and
         terminal["ownedForestEmptyAndECHILD"] is True and terminal["baselineRestored"] is True and
         terminal["unknownRelease"] is False and terminal["actualExactFinalThreadBaselineMatches"]==2,
         "family-inventory-root")
    sample=terminal["inventory"];zpin=manifest_pin(z);ppin=plan_pin(plan)
    need(zpin==plan["actualExactStreamedInstallManifestPin"]==terminal["actualExactStreamedInstallManifestPin"]==sample["actualExactStreamedInstallManifestPin"] and
         ppin==terminal["actualBootstrapPlanPin"]==sample["actualBootstrapPlanPin"] and
         sample["actualObservedFinalInstallLink"] is True and
         sample["actualEmbeddedJavaProvisionalBound"] is True and
         type(terminal["actualCreditedEmbeddedJavaValidSamples"]) is int and
         1<=terminal["actualCreditedEmbeddedJavaValidSamples"]<=terminal["validSamples"] and
         sample["observedCapBreachSticky"] is False and
         terminal["maxAccountedGeneratedBytes"]<=CAP,"family-inventory-root")
    first=post_guard();tick(d)
    need(type(first) is dict and first.get("actualGuardGO") is True,"family-inventory-root")
    rfd=root_fd(root);dev=os.fstat(rfd).st_dev
    try:
        with ExitStack() as st:
            out=fd_dir(rfd,"out",dev);st.callback(os.close,out)
            top=names(out,d,16);need("install" in top and not any(TEMP.fullmatch(k) for k in top),
                                       "family-inventory-fixed-change")
            inst=fd_dir(out,"install",dev);st.callback(os.close,inst)
            install=root/"out"/"install"
            identity=did(os.fstat(inst))
            need(list(identity)==sample["actualObservedInstallRootIdentity"],
                 "family-inventory-fixed-change")
            base=fd_dir(out,"base",dev);st.callback(os.close,base)
            link_exact(base,"install",install,inst,identity,d)
            result=verify_complete_tree(install,z,d)
            java=next(r for r in result["actualInstallMemberRows"] if r["path"]==JAVA)
            need(java["stat9"]==sample["actualObservedEmbeddedJavaStat9"] and
                 list(identity)==result["actualInstallRootIdentity"] and
                 did(os.fstat(inst))==identity==did(install.lstat()),
                 "family-inventory-fixed-change")
            link_exact(base,"install",install,inst,identity,d)
            need(result["actualMeasuredAllocated512ByteBlocksBytes"]+
                 sample["actualFinalOtherAllocatedSampleUpperBytes"]<=CAP,
                 "family-inventory-cap")
            binary=Path(plan["argv"][0])
            need(binary.resolve(strict=True)==binary and list(st9(binary.lstat()))==plan["actualExactBootstrapBinaryStat9"],
                 "family-inventory-fixed-change")
            controls=fd_dir(rfd,"control",dev);st.callback(os.close,controls)
            markerfd=os.open("bootstrap-plan.pin",os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=controls)
            st.callback(os.close,markerfd)
            verify_marker_fd(controls,"bootstrap-plan.pin",markerfd,plan["actualBootstrapPlanControlPin"],
                             plan["actualBootstrapPlanControlStat9"],d)
            result["actualExactBootstrapPlanMarkerFinalStatAndPinRejoined"]=True
            result["actualBootstrapPlanPin"]=ppin
            result["actualExactStreamedInstallManifestPin"]=zpin
            result["actualCreditedEmbeddedJavaValidSamples"]=terminal["actualCreditedEmbeddedJavaValidSamples"]
            result["actualBootstrapStdoutPin"]=verify_bootstrap_stdout(root/"control"/"bootstrap.stdout",d)
            result["actualExactVersionOutput"]=True
            result["actualSameRunFinalInstallLinkAndObservedJavaRejoined"]=True
            result["actualKnownOwnedBootstrapRelease"]=True
            result["actualSelectedStockNoBuildVersionCommandOnly"]=True
            result["actualCompleteOsStartCensus"]=False
    finally:os.close(rfd)
    second=post_guard();tick(d)
    # The trusted selected gate must signal false or throw on any incomplete
    # resource observation. No fabricated resource receipt here.
    need(type(first) is dict and first.get("actualGuardGO") is True and
         type(second) is dict and second.get("actualGuardGO") is True,
         "family-inventory-root")
    result["actualPostReleaseFullTreeGuardBefore"]=first
    result["actualPostReleaseFullTreeGuardAfter"]=second
    return result
