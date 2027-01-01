#!/usr/bin/env python3
"""Exact bounded host stock configure generated inventory, source only.

Preowned install is an anchored same-run immutable input; only root mtime
changes from stock reuse permitted. Known symlinks never traversed, unknown
repository/link/vanish H. Two scans maximum, exact observed detached scratch
regular identity retains FD/max charge, no complete transient/quota claim.
"""
import hashlib, os, stat, time
from pathlib import Path
from contextlib import ExitStack
from stock_bootstrap_boundaries import (need,tick,st9,did,ino,root_fd,fd_dir,names,same_at,
    MAX_DEPTH,MAX_DIRS,MAX_FILES,MAX_MEMBER,LOG_CAP,CAP,FD_LIMIT,Hold)
from preowned_install_handoff import (PreownedInstallAnchor,exact_known_link,root_static)
HOST_REPOS={"rules_cc","platforms","bazel_skylib","bazel_tools","rules_java_builtin",
            "internal_platforms_do_not_use","local_config_cc","local_config_cc_toolchains",
            "local_config_platform","host_platform"}
HOST_OUT={"workspace","home","base","user","repository-cache"}
CONTROL={"configure.stdout","configure.stderr","workspace-events.pb"}
def authorized_top(path,n):
    if not path:return n in {"out","tmp","control"}
    if path==("out",):return n in HOST_OUT
    if path==("out","workspace"):return n=="WORKSPACE"
    if path==("control",):return n in CONTROL
    if path==("out","base","external"):
        return n in HOST_REPOS or n in {"@"+x+".marker" for x in HOST_REPOS}
    return True
def known_path(root,path,dev):
    need(type(path) is tuple and 1<=len(path)<=MAX_DEPTH,"family-inventory-entry")
    stack=ExitStack()
    try:
        fd=root_fd(root);stack.callback(os.close,fd)
        for n in path[:-1]:
            q=fd_dir(fd,n,dev);stack.callback(os.close,q);fd=q
        return stack,fd,path[-1]
    except BaseException:stack.close();raise
def verify_known_host_link(root,rootdev,parent,name,path,rule,allrules,install,d):
    tick(d);target=Path(rule["target"]);expected=rule["targetStat9"]
    if rule["targetKind"]=="stock-preowned-install-root":
        need(target==install.root and install.check(d) and root_static(st9(os.fstat(install.fd)))==root_static(expected),
             "family-inventory-fixed-change")
        return exact_known_link(parent,name,str(target),target,list(st9(os.fstat(install.fd))),d)
    if "knownAliasRoot" not in rule:
        return exact_known_link(parent,name,str(target),target,expected,d)
    # The generated cc_configure symlink may use the exact stock
    # output_base/external/bazel_tools source alias. Never follow that alias.
    # Prove the alias symlink itself and direct canonical installed file.
    alias=tuple(rule["knownAliasRoot"].split("/"));rel=tuple(rule["knownAliasRelative"].split("/"))
    need(alias==("out","base","external","bazel_tools") and rel in (
         ("tools","cpp","unix_cc_toolchain_config.bzl"),("tools","cpp","armeabi_cc_toolchain_config.bzl")),
         "family-inventory-entry")
    alias_rule=allrules["/".join(alias)]
    need(target==Path(alias_rule["target"])/Path(*rel) and
         target==install.root/"embedded_tools"/Path(*rel),"family-inventory-fixed-change")
    s=os.stat(name,dir_fd=parent,follow_symlinks=False)
    need(stat.S_ISLNK(s.st_mode) and s.st_uid==os.getuid() and s.st_nlink==1,"family-inventory-type")
    fd=os.open(name,os.O_PATH|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=parent)
    try:
        q=st9(s);same_at(parent,name,fd,q);raw=os.readlink("",dir_fd=fd)
        aliasraw=str(root/Path(*alias)/Path(*rel))
        need(raw in (str(target),aliasraw) and s.st_size==len(os.fsencode(raw)),
             "family-inventory-fixed-change")
        if raw==aliasraw:
            stack,ap,an=known_path(root,alias,rootdev)
            with stack:
                exact_known_link(ap,an,alias_rule["target"],Path(alias_rule["target"]),
                                 alias_rule["targetStat9"],d)
        need(target.resolve(strict=True)==target,"family-inventory-fixed-change")
        tfd=os.open(target,os.O_PATH|os.O_NOFOLLOW|os.O_CLOEXEC)
        try:
            need(st9(os.fstat(tfd))==tuple(expected)==st9(target.lstat()) and
                 stat.S_ISREG(os.fstat(tfd).st_mode),"family-inventory-fixed-change")
        finally:os.close(tfd)
        same_at(parent,name,fd,q);tick(d);return q
    finally:os.close(fd)
class StockHostInventory:
    def __init__(self,root,policy,cap,entries,filecap,logcap):
        need((cap,entries,filecap,logcap)==(CAP,MAX_FILES,MAX_MEMBER,LOG_CAP) and
             policy.get("actualExactSelectedStockBazelInventoryQualified") is True and
             policy.get("actualSelectedStockHostConfigureOnly") is True,"family-inventory-root")
        self.root=root;self.rootfd=root_fd(root);self.rootid=did(os.fstat(self.rootfd));self.dev=self.rootid[0]
        self.install=None;self.closed=False;self.cap_breached=False
        self.reg={};self.dirs={};self.links={};self.pending={};self.maxfd=0;self.max_amount=0;self.samples=0;self.rejoined=0
        self.max_allocated=0;self.workspace_stat=None
        try:
            self.plan=policy["actualExactSelectedHostPlan"]
            self.workspace_bytes=self.plan["workspaceUTF8"].encode("utf-8")
            need(0<len(self.workspace_bytes)<=16*1024,"family-inventory-cap")
            self.rules=self.plan["actualSelectedNamedInstallAndLocalRepoLinkPlan"]
            need(type(self.rules) is dict and 1<=len(self.rules)<=16 and
                 "out/base/install" in self.rules,"family-inventory-entry")
            self.install=PreownedInstallAnchor(Path(self.plan["actualPreownedStockBootstrapInstallRoot"]),
                         policy["actualExactStockBootstrapInstallReceipt"],time.monotonic_ns()+100000000)
            self.bound(0)
        except BaseException:self.close();raise
    def bound(self,n):
        total=1+(2 if self.install is not None else 0)+len(self.reg)+n
        self.maxfd=max(self.maxfd,total)
        if total>FD_LIMIT:self.cap_breached=True;raise Hold("family-inventory-cap")
    def cap(self,ok):
        if not ok:self.cap_breached=True;raise Hold("family-inventory-cap")
    def check(self,d):
        tick(d);need(not self.closed and did(self.root.lstat())==self.rootid==did(os.fstat(self.rootfd)) and
             self.install.check(d),"family-inventory-root")
    def detached(self,key,path):
        need(path and path[0]=="tmp" and key in self.reg and self.reg[key]["path"]==path,
             "family-inventory-fixed-change")
        h=self.reg[key];s=os.fstat(h["fd"])
        need(ino(s)==key and stat.S_ISREG(s.st_mode) and s.st_nlink==0 and s.st_uid==os.getuid(),
             "family-inventory-fixed-change")
        h["detached"]=True;self.charge_file(h,s)
    def charge_file(self,h,s):
        need(ino(s)==h["id"] and s.st_uid==os.getuid() and stat.S_ISREG(s.st_mode) and
             not (s.st_mode&0o7022) and s.st_nlink in (0,1),"family-inventory-type")
        self.cap(0<=s.st_size<=h["limit"])
        h["maximum"]=max(h["maximum"],s.st_size);h["blocks"]=max(h["blocks"],s.st_blocks*512)
        self.cap(sum(v["maximum"] for v in self.reg.values())<=CAP and
                 sum(v["blocks"] for v in self.reg.values())<=CAP)
    def scan(self,d):
        live=set();seen_dirs=set();seen_links=set();hints=set();pending={};unstable=False;dirblocks=0;linkblocks=0
        def walk(fd,path,depth):
            nonlocal unstable,dirblocks,linkblocks
            tick(d);self.bound(depth+1);self.cap(depth<=MAX_DEPTH)
            a=did(os.fstat(fd));old=self.dirs.get(path,a);need(a==old,"family-inventory-fixed-change")
            self.dirs[path]=a;seen_dirs.add(path);dirblocks+=os.fstat(fd).st_blocks*512
            self.cap(len(seen_dirs)<=MAX_DIRS)
            first=names(fd,d,MAX_FILES);self.cap(len(first)<=MAX_FILES)
            g0=st9(os.fstat(fd));need(did(os.fstat(fd))==a,"family-inventory-fixed-change")
            if not path:need(set(first)=={"out","tmp","control"},"family-inventory-root")
            for n,number in sorted(first.items()):
                p=path+(n,);hints.add((p,number));tick(d)
                need(authorized_top(path,n),"family-inventory-entry")
                self.cap(len(hints)<=MAX_FILES)
                try:s=os.stat(n,dir_fd=fd,follow_symlinks=False)
                except FileNotFoundError:
                    self.detached((self.dev,number,stat.S_IFREG),p);unstable=True;continue
                if s.st_ino!=number:
                    self.detached((self.dev,number,stat.S_IFREG),p);unstable=True
                    hints.add((p,s.st_ino))
                need(s.st_dev==self.dev,"family-inventory-type")
                if not path or path==("out",):need(stat.S_ISDIR(s.st_mode),"family-inventory-type")
                if path in (("control",),("out","workspace")):need(stat.S_ISREG(s.st_mode),"family-inventory-type")
                if stat.S_ISDIR(s.st_mode):
                    need(not (path==("control",) or path==("out","workspace")),"family-inventory-type")
                    self.bound(depth+1);nf=fd_dir(fd,n,self.dev)
                    try:walk(nf,p,depth+1);need(did(os.fstat(nf))==did(os.stat(n,dir_fd=fd,follow_symlinks=False)),
                                             "family-inventory-fixed-change")
                    finally:os.close(nf)
                elif stat.S_ISLNK(s.st_mode):
                    name="/".join(p);need(name in self.rules,"family-inventory-type")
                    self.bound(depth+MAX_DEPTH+4)
                    q=verify_known_host_link(self.root,self.dev,fd,n,p,self.rules[name],self.rules,self.install,d)
                    need(self.links.get(p,q)==q,"family-inventory-fixed-change")
                    self.links[p]=q;seen_links.add(p);linkblocks+=s.st_blocks*512
                else:
                    need(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_uid==os.getuid() and
                         not (s.st_mode&0o7022),"family-inventory-type")
                    key=ino(s);h=self.reg.get(key)
                    if h is None:
                        self.bound(depth+1);mode=os.O_RDONLY if p==("out","workspace","WORKSPACE") else os.O_PATH
                        rf=os.open(n,mode|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=fd)
                        try:
                            t=os.fstat(rf);need(ino(t)==key and t.st_nlink==1,"family-inventory-unstable")
                            h={"id":key,"fd":rf,"path":p,"maximum":0,"blocks":0,"detached":False,
                               "limit":LOG_CAP if path==("control",) else MAX_MEMBER}
                            self.reg[key]=h
                        except BaseException:os.close(rf);raise
                    need(h["path"]==p and not h["detached"],"family-inventory-fixed-change")
                    self.charge_file(h,s);self.charge_file(h,os.fstat(h["fd"]))
                    t=os.stat(n,dir_fd=fd,follow_symlinks=False)
                    need(ino(t)==key and t.st_nlink==1,"family-inventory-unstable")
                    self.charge_file(h,t)
                    if p==("out","workspace","WORKSPACE"):
                        q=st9(s);need(self.workspace_stat is None or self.workspace_stat==q,"family-inventory-fixed-change")
                        same_at(fd,n,h["fd"],q)
                        need(os.pread(h["fd"],len(self.workspace_bytes)+1,0)==self.workspace_bytes,
                             "family-inventory-fixed-change")
                        same_at(fd,n,h["fd"],q);self.workspace_stat=q
                    live.add(key)
            self.bound(depth+1);after=names(fd,d,MAX_FILES);g1=st9(os.fstat(fd))
            if after==first:need(g0==g1,"family-inventory-unstable")
            if after!=first:
                unstable=True
                for n,v in first.items():
                    if after.get(n)!=v:self.detached((self.dev,v,stat.S_IFREG),path+(n,))
                for n,v in after.items():
                    if first.get(n)!=v:
                        need(authorized_top(path,n),"family-inventory-entry");pending[path+(n,)]=v
            need(did(os.fstat(fd))==a,"family-inventory-fixed-change")
            tick(d)
        walk(self.rootfd,(),0)
        for key,h in self.reg.items():
            if key not in live:self.detached(key,h["path"])
            else:self.charge_file(h,os.fstat(h["fd"]))
        need(seen_dirs==set(self.dirs) and seen_links==set(self.links),"family-inventory-fixed-change")
        for p,v in self.pending.items():
            if (p,v) not in hints:self.detached((self.dev,v,stat.S_IFREG),p)
        self.pending=pending
        logical=sum(v["maximum"] for v in self.reg.values())+sum(t[6] for t in self.links.values())
        alloc=dirblocks+linkblocks+sum(v["blocks"] for v in self.reg.values())
        self.cap(len(self.reg)+len(self.dirs)+len(self.links)<=MAX_FILES and logical<=CAP and alloc<=CAP)
        self.max_amount=max(self.max_amount,logical);self.max_allocated=max(self.max_allocated,alloc)
        return logical,unstable
    def snapshot(self,d):
        need(not self.cap_breached,"family-inventory-cap");self.check(d)
        for i in range(2):
            try:r,bad=self.scan(d)
            except Hold as e:
                if e.args==("family-inventory-cap",):self.cap_breached=True
                raise
            self.check(d);tick(d)
            if not bad and not self.pending:
                found=[h for h in self.reg.values() if h["path"]==("out","workspace","WORKSPACE") and not h["detached"]]
                need(self.workspace_stat is not None and len(found)==1,"family-inventory-fixed-change")
                self.bound(4);stack,parent,name=known_path(self.root,("out","workspace","WORKSPACE"),self.dev)
                with stack:
                    fd=found[0]["fd"];same_at(parent,name,fd,self.workspace_stat)
                    need(os.pread(fd,len(self.workspace_bytes)+1,0)==self.workspace_bytes,"family-inventory-fixed-change")
                    same_at(parent,name,fd,self.workspace_stat)
                self.check(d);tick(d)
                self.samples+=1;self.rejoined+=i;return r
        raise Hold("family-inventory-unstable")
    def metrics(self):
        return {"completeSnapshots":self.samples,"boundedReenumerations":self.rejoined,
                "maxRetainedRegularFDs":self.maxfd,"maxAccountedBytes":self.max_amount,
                "maxObservedAllocatedSampleBytes":self.max_allocated,"retainedFDLimit":FD_LIMIT,
                "snapshotPassLimit":2,"observedCapBreachSticky":self.cap_breached,
                "continuousKernelQuotaClaim":False,"exactDetachedTemporaryFileCount":sum(x["detached"] for x in self.reg.values()),
                "actualKnownStockLinksObserved":len(self.links),"actualStockInstallLinkObserved":("out","base","install") in self.links,
                "actualNoTraversalOfGeneratedLinks":True}
    def close(self):
        if self.closed:return
        self.closed=True;err=False
        for v in self.reg.values():
            try:os.close(v["fd"])
            except OSError:err=True
        self.reg.clear()
        if self.install is not None:
            try:self.install.close()
            except BaseException:err=True
        try:os.close(self.rootfd)
        except OSError:err=True
        need(not err,"family-inventory-close")

def seal_generated_host_repos(root,plan,bootstrap_receipt,d):
    """Postrelease exact four generated repo bytes/stat/known symlink rows.
    This is not a complete native system-tool/target compile closure.
    """
    import json
    from stock_bootstrap_boundaries import canonical_pin
    result={};total=0;count=0;dircount=0;allocated=0
    targetroot=Path(plan["actualPreownedStockBootstrapInstallRoot"])
    rules=plan["actualSelectedNamedInstallAndLocalRepoLinkPlan"]
    anchor=PreownedInstallAnchor(targetroot,bootstrap_receipt,d)
    rootfd=None
    try:
        rootfd=root_fd(root);dev=os.fstat(rootfd).st_dev
        stack,external_parent,external_name=known_path(root,("out","base","external"),dev)
        with stack:
            external=fd_dir(external_parent,external_name,dev)
            try:
                for name in sorted(("local_config_cc","local_config_cc_toolchains","local_config_platform","host_platform")):
                    q=fd_dir(external,name,dev);rows=[];dirs=[];seen=set();second_seen=set();second_dirs=set()
                    def walk(fd,prefix,depth,second=False):
                        nonlocal total,count,dircount,allocated
                        tick(d);need(depth<=16,"family-inventory-cap")
                        a=st9(os.fstat(fd));ls=names(fd,d,2000)
                        if not second:
                            dirs.append({"path":"/".join(prefix),"stat9":list(a)});allocated+=os.fstat(fd).st_blocks*512;dircount+=1
                            need(count+dircount<=2000 and allocated<=64*1024*1024,"family-inventory-cap")
                        else:
                            need({"path":"/".join(prefix),"stat9":list(a)} in dirs,"family-inventory-fixed-change");second_dirs.add("/".join(prefix))
                        for leaf,no in sorted(ls.items()):
                            tick(d);r=prefix+(leaf,);rel="/".join(r);x=os.stat(leaf,dir_fd=fd,follow_symlinks=False)
                            need(x.st_ino==no and x.st_dev==dev,"family-inventory-unstable")
                            if stat.S_ISDIR(x.st_mode):
                                nf=fd_dir(fd,leaf,dev)
                                try:walk(nf,r,depth+1,second)
                                finally:os.close(nf)
                            else:
                                if stat.S_ISLNK(x.st_mode):
                                    full=("out","base","external",name)+r;k="/".join(full)
                                    need(k in rules,"family-inventory-type")
                                    st=verify_known_host_link(root,dev,fd,leaf,full,rules[k],rules,anchor,d)
                                    v={"path":rel,"kind":"exact-known-installed-source-link","stat9":list(st),
                                       "pin":rules[k]["targetPin"]}
                                else:
                                    need(stat.S_ISREG(x.st_mode) and x.st_uid==os.getuid() and x.st_nlink==1 and
                                         0<=x.st_size<=LOG_CAP and not (x.st_mode&0o7022),"family-inventory-type")
                                    rf=os.open(leaf,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=fd)
                                    try:
                                        st=st9(x);same_at(fd,leaf,rf,st)
                                        if not second:
                                            h=hashlib.sha256();n=0
                                            while True:
                                                tick(d);b=os.read(rf,1024*1024)
                                                if not b:break
                                                n+=len(b);need(n<=x.st_size,"family-inventory-cap");h.update(b)
                                            need(n==x.st_size,"family-inventory-fixed-change")
                                            v={"path":rel,"kind":"regular","stat9":list(st),"pin":[n,h.hexdigest()]}
                                        else:
                                            v=next(z for z in rows if z["path"]==rel)
                                            need(v["kind"]=="regular" and v["stat9"]==list(st),"family-inventory-fixed-change")
                                        same_at(fd,leaf,rf,st)
                                    finally:os.close(rf)
                                if not second:
                                    need(rel not in seen,"family-inventory-entry");seen.add(rel);rows.append(v);count+=1
                                    total+=x.st_size;allocated+=x.st_blocks*512
                                    need(count+dircount<=2000 and total<=32*1024*1024 and allocated<=64*1024*1024,
                                         "family-inventory-cap")
                                else:
                                    need(v in rows,"family-inventory-fixed-change");second_seen.add(rel)
                        need(a==st9(os.fstat(fd)) and ls==names(fd,d,2000),"family-inventory-unstable")
                    try:
                        walk(q,(),0);walk(q,(),0,True)
                        need(second_seen==seen and second_dirs=={x["path"] for x in dirs},"family-inventory-fixed-change")
                        need(st9(os.fstat(q))==st9(os.stat(name,dir_fd=external,follow_symlinks=False)),
                             "family-inventory-fixed-change")
                        roots=[x for x in dirs if x["path"]==""]
                        need(len(roots)==1 and any(x["path"] in ("WORKSPACE","WORKSPACE.bazel") and x["kind"]=="regular" for x in rows),
                             "family-inventory-entry")
                        body={"files":rows,"directories":dirs}
                        result[name]={"actualRoot":str(root/"out/base/external"/name),
                                      "actualRootStat9":roots[0]["stat9"],"actualMaterializedTreePin":canonical_pin(body,8*1024*1024),
                                      "actualCompleteGeneratedTree":body,"actualSameRunnerStockGeneratedRepoCompleteVerified":True}
                    finally:os.close(q)
            finally:os.close(external)
        need(count+dircount<=2000 and total<=32*1024*1024 and allocated<=64*1024*1024,"family-inventory-cap")
        anchor.check(d);tick(d)
        return {"actualFourCompleteStockGeneratedRepoRows":result,"actualGeneratedFileRows":count,"actualGeneratedDirectoryRows":dircount,
                "actualGeneratedLogicalBytes":total,"actualGeneratedAllocatedBytes":allocated}
    finally:
        try:
            if rootfd is not None:os.close(rootfd)
        finally:anchor.close()

def rejoin_sealed_host_tree(root,plan,bootstrap_receipt,sealed,d):
    """Metadata-only final exact sealed generated rows, including actual links."""
    anchor=PreownedInstallAnchor(Path(plan["actualPreownedStockBootstrapInstallRoot"]),bootstrap_receipt,d)
    rootfd=None
    try:
        rootfd=root_fd(root);dev=os.fstat(rootfd).st_dev
        rules=plan["actualSelectedNamedInstallAndLocalRepoLinkPlan"]
        for name,row in sorted(sealed.items()):
            stack,parent,n=known_path(root,("out","base","external",name),dev)
            with stack:
                q=fd_dir(parent,n,dev);seen=set();dirs=set()
                try:
                    files={tuple(x["path"].split("/")):x for x in row["actualCompleteGeneratedTree"]["files"]}
                    ds={(() if not x["path"] else tuple(x["path"].split("/"))):x for x in row["actualCompleteGeneratedTree"]["directories"]}
                    children={}
                    for p in set(files)|set(ds):
                        if p:children.setdefault(p[:-1],set()).add(p[-1])
                    def walk(fd,p):
                        tick(d);a=st9(os.fstat(fd));need(list(a)==ds[p]["stat9"],"family-inventory-fixed-change")
                        ls=names(fd,d,2000);need(set(ls)==children.get(p,set()),"family-inventory-entry");dirs.add(p)
                        for leaf,no in sorted(ls.items()):
                            x=p+(leaf,);v=os.stat(leaf,dir_fd=fd,follow_symlinks=False)
                            need(v.st_ino==no,"family-inventory-unstable")
                            if x in ds:
                                nf=fd_dir(fd,leaf,dev)
                                try:walk(nf,x)
                                finally:os.close(nf)
                            else:
                                r=files[x];seen.add(x);need(list(st9(v))==r["stat9"],"family-inventory-fixed-change")
                                if r["kind"]=="exact-known-installed-source-link":
                                    full=("out","base","external",name)+x
                                    need(list(verify_known_host_link(root,dev,fd,leaf,full,rules["/".join(full)],rules,anchor,d))==r["stat9"],
                                         "family-inventory-fixed-change")
                                else:
                                    need(r["kind"]=="regular","family-inventory-entry")
                                    rf=os.open(leaf,os.O_PATH|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=fd)
                                    try:same_at(fd,leaf,rf,tuple(r["stat9"]))
                                    finally:os.close(rf)
                        need(a==st9(os.fstat(fd)) and ls==names(fd,d,2000),"family-inventory-unstable")
                    walk(q,())
                    cur=root/"out"/"base"/"external"/name
                    need(seen==set(files) and dirs==set(ds) and
                         list(st9(os.fstat(q)))==list(st9(os.stat(n,dir_fd=parent,follow_symlinks=False)))==list(st9(cur.lstat()))==row["actualRootStat9"] and
                         cur.resolve(strict=True)==cur,"family-inventory-fixed-change")
                finally:os.close(q)
        need(root.resolve(strict=True)==root and st9(os.fstat(rootfd))==st9(root.lstat()),"family-inventory-fixed-change")
        anchor.check(d);tick(d);return True
    finally:
        try:
            if rootfd is not None:os.close(rootfd)
        finally:anchor.close()
def finalize_stock_host(root,plan,bootstrap_receipt,terminal,stock_log_policy,stock_tool_policy,post_guard,d):
    from host_workspace_log import read_exact
    from stock_local_log import parse_host_with_exact_builtins
    from verify_generated_host_repos import read, PIN, verify_contents
    from preowned_install_handoff import rejoin_tree,expected_tree
    from stock_bootstrap_boundaries import canonical_pin
    need(terminal["actualStockHostPlanPin"]==canonical_pin(plan,1024*1024) and
         terminal["actualStockBootstrapReceiptPin"]==plan["actualExactStockBootstrapInstallReceiptPin"]==canonical_pin(bootstrap_receipt,16*1024*1024) and
         terminal["actualStockHostOwnedRootIdentity"]==list(did(root.lstat())) and
         terminal["actualStockHostOwnedRootPathPin"]==canonical_pin(str(root),8192) and
         terminal["status"]=="GO" and terminal["rootStarts"]==1 and terminal["rootRC"]==0 and
         terminal["rootPIDFDReady"] is True and terminal["rootDirectOwnedWait"] is True and
         terminal["ownedForestEmptyAndECHILD"] is True and terminal["baselineRestored"] is True and
         terminal["unknownRelease"] is False and terminal["actualExactFinalThreadBaselineMatches"]==2 and
         terminal["inventory"]["actualStockInstallLinkObserved"] is True and
         terminal["inventory"]["observedCapBreachSticky"] is False,"family-inventory-root")
    first=post_guard();need(type(first) is dict and first.get("actualGuardGO") is True,"family-inventory-root");tick(d)
    install=Path(plan["actualPreownedStockBootstrapInstallRoot"])
    rejoin=rejoin_tree(install,bootstrap_receipt,d,True)
    need(rejoin["actualCompletePreownedInstallStatRejoin"] is True,"family-inventory-fixed-change")
    base=root/"out/base";control=root/"control";cc=base/"external/local_config_cc"
    out,op=read_exact(control/"configure.stdout",LOG_CAP)
    expected={"@local_config_cc//:cc-compiler-k8","@local_config_cc_toolchains//:cc-toolchain-k8",
              "@local_config_platform//:host"}
    lines=out.decode("utf-8","strict").splitlines()
    normalized=[x[1:] if x.startswith("@@") else x for x in lines]
    need(len(normalized)==3 and set(normalized)==expected,"family-inventory-entry")
    raw,lp=read_exact(control/"workspace-events.pb",LOG_CAP)
    log=parse_host_with_exact_builtins(raw,stock_log_policy,str(install),str(base));tick(d)
    sealed=seal_generated_host_repos(root,plan,bootstrap_receipt,d)
    # Exact prior named verifier's pure byte comparison. Read only direct
    # canonical targets, not traversal through the two known source links.
    templates=install/"embedded_tools/tools/cpp"
    installed={};prior_files,_,_=expected_tree(bootstrap_receipt)
    for name,pin0 in PIN.items():
        path=templates/name;v=prior_files[tuple(("embedded_tools/tools/cpp/"+name).split("/"))]
        need(list(st9(path.lstat()))==list(v[1]) and v[0]==pin0,"family-inventory-fixed-change")
        b,pin1=read(path);need(pin0==pin1 and st9(path.lstat())==v[1],"family-inventory-fixed-change")
        installed[name]=b
    repo_rows=sealed["actualFourCompleteStockGeneratedRepoRows"]
    def row_for(repo,name):
        rows=[r for r in repo_rows[repo]["actualCompleteGeneratedTree"]["files"] if r["path"]==name]
        need(len(rows)==1,"family-inventory-entry");return rows[0]
    def read_named(repo,name):
        v=row_for(repo,name);path=base/"external"/repo/name
        need(v["kind"]=="regular" and list(st9(path.lstat()))==v["stat9"],"family-inventory-fixed-change")
        raw,pin0=read(path)
        need(pin0==v["pin"] and list(st9(path.lstat()))==v["stat9"],"family-inventory-fixed-change")
        return raw
    generated={}
    for name in ("BUILD","tools/cpp/empty.cc","cc_wrapper.sh","builtin_include_directory_paths","validate_static_library.sh"):
        generated[name]=read_named("local_config_cc",name)
    for name,target in (("cc_toolchain_config.bzl","unix_cc_toolchain_config.bzl"),
                        ("armeabi_cc_toolchain_config.bzl","armeabi_cc_toolchain_config.bzl")):
        r=row_for("local_config_cc",name)
        need(r["kind"]=="exact-known-installed-source-link" and r["pin"]==PIN[target],
             "family-inventory-fixed-change")
        generated[name]=installed[target]
    generated["toolchains.BUILD"]=read_named("local_config_cc_toolchains","BUILD")
    generated["platform.BUILD.bazel"]=read_named("local_config_platform","BUILD.bazel")
    generated["host.constraints.bzl"]=read_named("host_platform","constraints.bzl")
    controls=verify_contents(installed,generated,stock_tool_policy);tick(d)
    need(controls["status"]=="GO-stock-generated-named-controls-only" and
         rejoin_sealed_host_tree(root,plan,bootstrap_receipt,repo_rows,d),"family-inventory-fixed-change")
    second=post_guard();need(type(second) is dict and second.get("actualGuardGO") is True,"family-inventory-root");tick(d)
    return {"actualStockHostGeneratedNamedControlsVerified":True,
            "actualStockHostGeneratedRows":sealed["actualFourCompleteStockGeneratedRepoRows"],
            "actualGeneratedFileRows":sealed["actualGeneratedFileRows"],
            "actualGeneratedLogicalBytes":sealed["actualGeneratedLogicalBytes"],
            "actualGeneratedAllocatedBytes":sealed["actualGeneratedAllocatedBytes"],
            "actualStockHostWorkspaceLogPin":lp,"actualStockHostQueryStdoutPin":op,
            "actualStockHostLoggedDriverRequests":log,"actualStockHostExactNativeControls":controls,
            "actualSameRunStockBootstrapInstallRejoin":rejoin,
            "actualPostReleaseGuardBefore":first,"actualPostReleaseGuardAfter":second,
            "actualKnownOwnedHostRelease":True,"actualNoIndividualDriverOSStartWaitRCOrTargetBuildClaim":True}
