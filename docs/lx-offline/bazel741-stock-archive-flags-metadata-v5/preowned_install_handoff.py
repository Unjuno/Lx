#!/usr/bin/env python3
"""Same-run preowned stock Bazel install handoff; source-only.

Prior bootstrap exact complete authentic SHA tree, known release and version
are prerequisites, not replaced by this stat-only rejoin. No source body
reread or traversal through generated symlinks, launch or network.
"""
import os, stat, time
from pathlib import Path
from contextlib import ExitStack
from stock_bootstrap_boundaries import (need,tick,parts,pin,st9,did,root_fd,fd_dir,names,
    same_at,plan_pin,canonical_pin,MAX_FILES,MAX_DIRS,MAX_DEPTH,MAX_MEMBER,MAX_INSTALL,KEY,JAVA,BAZEL,CAP,Hold)
def root_static(s):
    # Only stock launcher SetMtime on reused install directory can change
    # root mtime and ctime; all other root stat fields must remain exact.
    return tuple(s[:7])
def row_stat(q):
    need(type(q) is list and len(q)==9 and all(type(x) is int and x>=0 for x in q),
         "family-inventory-entry")
    return tuple(q)
def expected_tree(r):
    need(type(r) is dict and r.get("actualCompleteInstallSHAAndStatTree") is True and
         r.get("actualExactVersionOutput") is True and r.get("actualKnownOwnedBootstrapRelease") is True and
         r.get("actualSameRunFinalInstallLinkAndObservedJavaRejoined") is True and
         r.get("actualExactBootstrapPlanMarkerFinalStatAndPinRejoined") is True and
         type(r.get("actualCreditedEmbeddedJavaValidSamples")) is int and r["actualCreditedEmbeddedJavaValidSamples"]>0 and
         pin(r["actualBootstrapPlanPin"],CAP)[0]>0 and pin(r["actualExactStreamedInstallManifestPin"],CAP)[0]>0,
         "family-inventory-root")
    f=r["actualInstallMemberRows"];q=r["actualInstallDirectoryRows"]
    need(type(f) is list and type(q) is list and 1<=len(f)<=MAX_FILES and
         1<=len(q)<=MAX_DIRS+1 and len(f)+len(q)<=MAX_FILES,"family-inventory-cap")
    fs={};ds={};n=0;children={}
    for x in f:
        need(type(x) is dict and set(x)=={"path","pin","stat9"},"family-inventory-entry")
        p=parts(x["path"]);v=pin(x["pin"],MAX_MEMBER);t=row_stat(x["stat9"])
        need(p not in fs and stat.S_ISREG(t[2]) and t[3]==1 and t[6]==v[0],
             "family-inventory-entry")
        fs[p]=(v,t);n+=v[0];need(n<=MAX_INSTALL,"family-inventory-cap")
        children.setdefault(p[:-1],set()).add(p[-1])
    for x in q:
        need(type(x) is dict and set(x)=={"path","stat9"},"family-inventory-entry")
        p=() if x["path"]=="" else parts(x["path"]);t=row_stat(x["stat9"])
        need(p not in ds and not p in fs and stat.S_ISDIR(t[2]),"family-inventory-entry")
        ds[p]=t
        if p:children.setdefault(p[:-1],set()).add(p[-1])
    need(set(children)<=set(ds) and () in ds and
         n==r["actualLogicalFileBytes"] and
         (KEY,) in fs and tuple(JAVA.split("/")) in fs and
         fs[(KEY,)][0]==r["actualInstallKeyPin"] and fs[tuple(JAVA.split("/"))][0]==r["actualEmbeddedJavaPin"] and
         ds[()]==row_stat(r["actualInstallRootStat9"]),"family-inventory-entry")
    return fs,ds,children
def rejoin_tree(root,receipt,d,after_selected_reuse=False):
    """Rejoin exactly all previous rows/stat; no content body reread."""
    need(type(after_selected_reuse) is bool,"family-inventory-entry")
    fs,ds,children=expected_tree(receipt);seen=set();seendirs=set()
    fd=root_fd(root);base=os.fstat(fd);dev=base.st_dev
    def walk(p,f):
        tick(d);before=st9(os.fstat(f));expected=ds[p]
        need((root_static(before)==root_static(expected) if not p and after_selected_reuse
              else before==expected),"family-inventory-fixed-change")
        ls=names(f,d,MAX_FILES);need(set(ls)==children.get(p,set()),"family-inventory-entry")
        seendirs.add(p)
        for name in sorted(ls):
            tick(d);a=p+(name,);t=os.stat(name,dir_fd=f,follow_symlinks=False)
            need(t.st_ino==ls[name],"family-inventory-unstable")
            if a in ds:
                nf=fd_dir(f,name,dev)
                try:walk(a,nf);need(st9(os.fstat(nf))==st9(os.stat(name,dir_fd=f,follow_symlinks=False)),
                                    "family-inventory-fixed-change")
                finally:os.close(nf)
            else:
                need(a in fs and st9(t)==fs[a][1],"family-inventory-fixed-change")
                nf=os.open(name,os.O_PATH|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=f)
                try:same_at(f,name,nf,fs[a][1])
                finally:os.close(nf)
                seen.add(a)
        need(ls==names(f,d,MAX_FILES) and before==st9(os.fstat(f)),"family-inventory-unstable")
    try:
        walk((),fd)
        need(seen==set(fs) and seendirs==set(ds) and st9(os.fstat(fd))==st9(root.lstat()),
             "family-inventory-fixed-change")
        return {"actualCompletePreownedInstallStatRejoin":True,
                "actualRejoinedFileRows":len(seen),"actualRejoinedDirectoryRows":len(seendirs),
                "actualPreownedInstallCurrentRootStat9":list(st9(os.fstat(fd))),
                "actualRootTimestampReusePermitted":after_selected_reuse,
                "actualNoInstalledFileBodyReread":True}
    finally:os.close(fd)
class PreownedInstallAnchor:
    """Fast same generation/parent named roster rejoin, no inner traversal.
    Actual complete stat tree rejoin before+after the separately selected actor
    and exact trusted upstream reuse path required. No continuous mutation claim.
    """
    def __init__(self,root,receipt,d):
        fs,ds,_=expected_tree(receipt)
        self.root=root;self.parent=root.parent;self.parentfd=root_fd(self.parent)
        self.fd=None;self.closed=False
        try:
            self.fd=fd_dir(self.parentfd,root.name,os.fstat(self.parentfd).st_dev)
            self.parentid=did(os.fstat(self.parentfd));self.rootid=did(os.fstat(self.fd))
            self.initial=root_static(st9(os.fstat(self.fd)))
            need(root.name=="install" and self.initial==root_static(ds[()]),"family-inventory-root")
            self.parent_names=names(self.parentfd,d,16)
            need({"install","base","home","workspace"}<=set(self.parent_names)<={"install","base","user","home","workspace"},
                 "family-inventory-root")
            need(self.parent_names[root.name]==self.rootid[1],"family-inventory-fixed-change")
            self.check(d)
        except BaseException:self.close();raise
    def check(self,d):
        tick(d)
        need(not self.closed and did(os.fstat(self.parentfd))==self.parentid==did(self.parent.lstat()) and
             did(os.fstat(self.fd))==self.rootid==did(os.stat(self.root.name,dir_fd=self.parentfd,follow_symlinks=False)) and
             root_static(st9(os.fstat(self.fd)))==self.initial==root_static(st9(self.root.lstat())) and
             names(self.parentfd,d,16)==self.parent_names,"family-inventory-fixed-change")
        tick(d)
        return True
    def close(self):
        if self.closed:return
        self.closed=True;err=False
        for f in (self.fd,self.parentfd):
            if f is not None:
                try:os.close(f)
                except OSError:err=True
        need(not err,"family-inventory-close")
def rejoin_bootstrap_binary(bazel,bootstrap_plan,receipt,receipt_pin,install,d):
    tick(d)
    need(canonical_pin(receipt,16*1024*1024)==receipt_pin and
         bootstrap_plan["actualBootstrapInstallPath"]==str(install) and
         bootstrap_plan["actualBootstrapJavaPath"]==str(install/JAVA) and
         install.resolve(strict=True)==install and
         plan_pin(bootstrap_plan)==receipt["actualBootstrapPlanPin"] and
         bootstrap_plan["actualExactStreamedInstallManifestPin"]==receipt["actualExactStreamedInstallManifestPin"] and
         bootstrap_plan["argv"][0]==str(bazel) and bazel.resolve(strict=True)==bazel and
         st9(bazel.lstat())==row_stat(bootstrap_plan["actualExactBootstrapBinaryStat9"]),
         "family-inventory-fixed-change")
    tick(d);return True
def exact_known_link(parentfd,name,expected_raw,canonical_target,target_stat,d):
    """Admit one source-authorized known absolute target. No symlink traversal.
    Chain-to-another-link cases not accepted by this simple function.
    """
    tick(d);need(len(parts(name))==1,"family-inventory-name");target_stat=row_stat(target_stat)
    need(type(expected_raw) is str and isinstance(canonical_target,Path) and
         expected_raw==str(canonical_target) and canonical_target.is_absolute() and
         canonical_target.resolve(strict=True)==canonical_target,
         "family-inventory-entry")
    a=os.stat(name,dir_fd=parentfd,follow_symlinks=False)
    need(stat.S_ISLNK(a.st_mode) and a.st_uid==os.getuid() and a.st_nlink==1,
         "family-inventory-type")
    link=os.open(name,os.O_PATH|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=parentfd)
    try:
        same_at(parentfd,name,link,st9(a))
        need(os.readlink("",dir_fd=link)==expected_raw and a.st_size==len(os.fsencode(expected_raw)),
             "family-inventory-fixed-change")
        # Separate no-follow open of the already source-authorized canonical
        # provider. This does not follow the generated link.
        target=os.open(canonical_target,os.O_PATH|os.O_NOFOLLOW|os.O_CLOEXEC)
        try:
            q=st9(os.fstat(target))
            need(q==target_stat==st9(canonical_target.lstat()) and
                 (stat.S_ISDIR(q[2]) or stat.S_ISREG(q[2])) and
                 canonical_target.resolve(strict=True)==canonical_target,
                 "family-inventory-fixed-change")
        finally:os.close(target)
        same_at(parentfd,name,link,st9(a));tick(d)
        return st9(a)
    finally:os.close(link)
