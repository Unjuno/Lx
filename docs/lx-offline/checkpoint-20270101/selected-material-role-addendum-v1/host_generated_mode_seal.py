#!/usr/bin/env python3
"""Postrelease seal only exact four verified host generated source trees.

The stock actor must already be GO and completely released. Do not change
install, source archives, or any other output. The old generated receipt
is kept; emit new full byte/stat proof after the selected mode transition.
No continuous immutability or future target execution claim.
"""
import os,stat
from pathlib import Path
from stock_bootstrap_boundaries import need,tick,st9,did,root_fd,fd_dir,names,same_at,canonical_pin
from stock_host_inventory import known_path,seal_generated_host_repos,rejoin_sealed_host_tree
from preowned_install_handoff import rejoin_tree
M=1024*1024
REPOS=("host_platform","local_config_cc","local_config_cc_toolchains","local_config_platform")

def transition(old,new,mode):
    need(type(old)is list and type(new)is list and len(old)==len(new)==9 and
         all(type(x)is int for x in old+new) and
         new[2]==(stat.S_IFMT(old[2])|mode) and
         all(old[i]==new[i] for i in (0,1,3,4,5,6,7)) and
         new[8]>=old[8],"host-role-seal-transition")
    return True

def split_tree(row):
    need(type(row)is dict and row.get("actualSameRunnerStockGeneratedRepoCompleteVerified") is True,"host-role-seal-proof")
    tree=row["actualCompleteGeneratedTree"]
    need(set(tree)=={"files","directories"} and type(tree["files"])is list and type(tree["directories"])is list and
         0<len(tree["files"])+len(tree["directories"])<=2000,"host-role-seal-proof")
    def relative(p,root=False):
        need(type(p)is str and (p!="" or root) and len(p)<=4096 and not p.startswith("/") and "\\" not in p and
             (not p or len(p.split("/"))<=16 and all(x not in ("",".","..") and 0<len(x)<=255 and
                 all(32<=ord(c)<=126 for c in x) for x in p.split("/"))),"host-role-seal-proof")
        return tuple(p.split("/")) if p else ()
    fs={};ds={}
    for x in tree["files"]:
        need(set(x)=={"path","kind","stat9","pin"} and x["kind"] in ("regular","exact-known-installed-source-link"),"host-role-seal-proof")
        p=relative(x["path"]);need(p not in fs,"host-role-seal-proof");fs[p]=x
    for x in tree["directories"]:
        need(set(x)=={"path","stat9"},"host-role-seal-proof")
        p=relative(x["path"],True);need(p not in fs and p not in ds,"host-role-seal-proof");ds[p]=x
    need(() in ds and ds[()]["stat9"]==row["actualRootStat9"] and
         row["actualMaterializedTreePin"]==canonical_pin(tree,8*M),"host-role-seal-proof")
    children={}
    for p in list(fs)+list(ds):
        if not p:continue
        need(p[:-1] in ds,"host-role-seal-proof")
        children.setdefault(p[:-1],set()).add(p[-1])
    return fs,ds,children

def compare_trees(before,after):
    need(set(before)==set(after)==set(REPOS),"host-role-seal-proof")
    count=0
    for role in REPOS:
        a,b=before[role],after[role];af,ad,_=split_tree(a);bf,bd,_=split_tree(b)
        need(a["actualRoot"]==b["actualRoot"] and set(af)==set(bf) and set(ad)==set(bd),"host-role-seal-proof")
        for p,x in af.items():
            y=bf[p];need(x["kind"]==y["kind"] and x["pin"]==y["pin"],"host-role-seal-proof")
            if x["kind"]=="regular":
                transition(x["stat9"],y["stat9"],0o500 if x["stat9"][2]&0o111 else 0o400)
                count+=1
            else:need(x==y,"host-role-seal-proof")
        for p,x in ad.items():transition(x["stat9"],bd[p]["stat9"],0o500);count+=1
    return count

def seal(root,plan,bootstrap,terminal,previous,previous_pin,post_guard,d):
    tick(d)
    need(root.is_absolute() and root.resolve(strict=True)==root and
         previous_pin==canonical_pin(previous,16*M) and previous.get("actualKnownOwnedHostRelease") is True and
         previous.get("actualStockHostGeneratedNamedControlsVerified") is True and
         terminal.get("status")=="GO" and type(terminal.get("rootStarts")) is int and terminal.get("rootStarts")==1 and
         type(terminal.get("rootRC")) is int and terminal.get("rootRC")==0 and
         terminal.get("rootPIDFDReady") is True and terminal.get("rootDirectOwnedWait") is True and
         terminal.get("ownedForestEmptyAndECHILD") is True and terminal.get("baselineRestored") is True and
         terminal.get("unknownRelease") is False and type(terminal.get("actualExactFinalThreadBaselineMatches")) is int and terminal.get("actualExactFinalThreadBaselineMatches")==2 and
         terminal["actualStockHostPlanPin"]==canonical_pin(plan,M) and
         terminal["actualStockBootstrapReceiptPin"]==canonical_pin(bootstrap,16*M)==plan["actualExactStockBootstrapInstallReceiptPin"] and
         terminal["actualStockHostOwnedRootIdentity"]==list(did(root.lstat())) and
         terminal["actualStockHostOwnedRootPathPin"]==canonical_pin(str(root),8192),"host-role-seal-proof")
    before=previous["actualStockHostGeneratedRows"];need(set(before)==set(REPOS),"host-role-seal-proof")
    first=post_guard();need(type(first)is dict and first.get("actualGuardGO") is True,"host-role-seal-guard")
    need(rejoin_sealed_host_tree(root,plan,bootstrap,before,d),"host-role-seal-proof")
    install=Path(plan["actualPreownedStockBootstrapInstallRoot"])
    initial_install=rejoin_tree(install,bootstrap,d,True)
    need(initial_install["actualCompletePreownedInstallStatRejoin"] is True,"host-role-seal-proof")
    rfd=root_fd(root);dev=os.fstat(rfd).st_dev
    changed=0
    try:
        for role in REPOS:
            row=before[role];fs,ds,children=split_tree(row)
            current=root/"out/base/external"/role
            need(str(current)==row["actualRoot"],"host-role-seal-proof")
            stack,parent,name=known_path(root,("out","base","external",role),dev)
            with stack:
                q=fd_dir(parent,name,dev)
                try:
                    def walk(fd,p,anc,name0):
                        nonlocal changed
                        tick(d);old=ds[p]["stat9"];a=os.fstat(fd)
                        need(a.st_uid==os.getuid() and a.st_dev==dev and list(st9(a))==old,"host-role-seal-proof")
                        ls=names(fd,d,2000);need(set(ls)==children.get(p,set()),"host-role-seal-proof")
                        for leaf,no in sorted(ls.items()):
                            x=p+(leaf,);v=os.stat(leaf,dir_fd=fd,follow_symlinks=False)
                            need(v.st_ino==no and v.st_dev==dev,"host-role-seal-proof")
                            if x in ds:
                                nf=fd_dir(fd,leaf,dev)
                                try:walk(nf,x,fd,leaf)
                                finally:os.close(nf)
                            else:
                                entry=fs[x];st=tuple(entry["stat9"])
                                need(st9(v)==st,"host-role-seal-proof")
                                if entry["kind"]=="exact-known-installed-source-link":
                                    need(stat.S_ISLNK(v.st_mode),"host-role-seal-proof")
                                    continue # old and final complete link rejoin; never follow/chmod.
                                need(stat.S_ISREG(v.st_mode) and v.st_uid==os.getuid() and v.st_nlink==1,
                                     "host-role-seal-proof")
                                rf=os.open(leaf,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=fd)
                                try:
                                    same_at(fd,leaf,rf,st);tick(d)
                                    mode=0o500 if st[2]&0o111 else 0o400
                                    os.fchmod(rf,mode);new=st9(os.fstat(rf))
                                    transition(list(st),list(new),mode);same_at(fd,leaf,rf,new);changed+=1
                                finally:os.close(rf)
                        need(ls==names(fd,d,2000) and tuple(old)==st9(os.fstat(fd)),"host-role-seal-proof")
                        tick(d);same_at(anc,name0,fd,tuple(old));os.fchmod(fd,0o500)
                        new=st9(os.fstat(fd));transition(old,list(new),0o500);same_at(anc,name0,fd,new);changed+=1
                    walk(q,(),parent,name)
                    need(st9(os.fstat(q))==st9(current.lstat()) and current.resolve(strict=True)==current,"host-role-seal-proof")
                finally:os.close(q)
        need(st9(os.fstat(rfd))==st9(root.lstat()) and root.resolve(strict=True)==root,"host-role-seal-proof")
    finally:os.close(rfd)
    tick(d);observed=seal_generated_host_repos(root,plan,bootstrap,d)
    after=observed["actualFourCompleteStockGeneratedRepoRows"]
    need(compare_trees(before,after)==changed and
         observed["actualGeneratedFileRows"]==previous["actualGeneratedFileRows"] and
         observed["actualGeneratedLogicalBytes"]==previous["actualGeneratedLogicalBytes"] and
         rejoin_sealed_host_tree(root,plan,bootstrap,after,d),"host-role-seal-proof")
    final_install=rejoin_tree(install,bootstrap,d,True)
    need(final_install["actualCompletePreownedInstallStatRejoin"] is True,"host-role-seal-proof")
    final=post_guard();need(type(final)is dict and final.get("actualGuardGO") is True,"host-role-seal-guard");tick(d)
    return {**previous,"actualStockHostGeneratedRows":after,"actualGeneratedAllocatedBytes":observed["actualGeneratedAllocatedBytes"],
            "actualSameRunStockBootstrapInstallRejoin":final_install,"actualPostReleaseGuardBefore":first,
            "actualPostReleaseGuardAfter":final,"actualPreviousGeneratedReceiptPin":previous_pin,
            "actualStockHostPlanPin":canonical_pin(plan,M),"actualStockBootstrapReceiptPin":canonical_pin(bootstrap,16*M),
            "actualCompletePostReleaseGeneratedModeSeal":True,"actualModeTransitions":changed,
            "actualNoSourceArchiveOrInstallChmod":True,"actualNoContinuousWriterClaim":True}
