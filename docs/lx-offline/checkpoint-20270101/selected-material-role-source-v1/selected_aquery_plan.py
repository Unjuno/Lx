#!/usr/bin/env python3
"""Exact same-run selected native-wire graph actor plan, source-only.

No workspace mutation in this stage: previous genuine target material
adapter must have applied the exact selected-only WORKSPACE to its owned
variant copy, sealed complete target material and emitted current proof.
No source fetch, target compile or actor launch here.
"""
import hashlib,os,re,stat,time
from pathlib import Path
from stock_bootstrap_boundaries import need,tick,st9,canonical_pin,pin,root_fd,same_at
from preowned_install_handoff import expected_tree
import aquery_workspace_formatter as fmt
from aquery_logical_point_lookup import check_material_role_policy
M=1024*1024
def prepare(proof,bootstrap,target,generated_root,user_label,host_bins,d):
    tick(d)
    need(type(target) is dict and target.get("actualGenuineSelectedTargetCMakeGeneratedConfigVerified") is True and
         target.get("actualExactStockOverlayAndSelectedVariantMaterialVerified") is True and
         target.get("actualSelectedWorkspaceGenuineStockProjectionVerified") is True and
         target.get("actualCompleteSameRunSealedRoleLedgersVerified") is True and
         target.get("actualCompleteAuthorizedSparseAliasMapVerified") is True,
         "family-inventory-root")
    check_material_role_policy(target)
    need(target["actualSelectedXlaRoot"]==proof["actualSelectedXlaRoot"] and
         target["actualSelectedXlaRootStat9"]==proof["actualSelectedXlaRootStat9"] and
         target["actualSelectedRepositoryRootRows"]==proof["actualPreownedRepositories"],
         "family-inventory-fixed-change")
    root=Path(target["actualSelectedXlaRoot"]);sourcefd=root_fd(root)
    try:
        st=tuple(target["actualSelectedWorkspaceStat9"]);p=pin(target["actualSelectedWorkspacePin"],M)
        need(list(st9(os.fstat(sourcefd)))==target["actualSelectedXlaRootStat9"] and p[0]>0,
             "family-inventory-fixed-change")
        fd=os.open("WORKSPACE",os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=sourcefd)
        try:
            same_at(sourcefd,"WORKSPACE",fd,st);raw=os.pread(fd,p[0]+1,0)
            need([len(raw),hashlib.sha256(raw).hexdigest()]==p,"family-inventory-fixed-change")
            same_at(sourcefd,"WORKSPACE",fd,st);tick(d)
        finally:os.close(fd)
    finally:os.close(sourcefd)
    roots=fmt.exact_preowned_roots(proof,bootstrap,d);material,boot,host,install,rejoin=roots
    need(root.resolve(strict=True)==root and str(generated_root/"out")==proof["actualOwnedAnalysisOutputRoot"] and
         generated_root.resolve(strict=True)==generated_root and generated_root.is_dir(),"family-inventory-root")
    argv=fmt.exact_query_args(proof,roots)
    # Rejoin exact output/selection flags rather than assume old formatter.
    need("--fetch" in argv and "--nofetch" not in argv and "--nobuild" in argv and "--repository_disable_download" in argv and
         "--experimental_workspace_rules_log_file="+str(generated_root/"out/workspace-events.pb") in argv and
         argv[-1]=="deps(//xla/pjrt/plugin/lx_static_reference:native_wire_codec)" and
         "--symlink_prefix=/" in argv,"family-inventory-root")
    need(type(user_label) is str and re.fullmatch(r"[A-Za-z0-9_.-]{1,64}",user_label) and
         type(host_bins) is list and 1<=len(host_bins)<=16 and len(set(host_bins))==len(host_bins),"family-inventory-root")
    for b in host_bins:
        q=Path(b);need(":" not in b and q.is_absolute() and q.resolve(strict=True)==q and q.is_dir(),"family-inventory-root")
    env={"PATH":":".join(host_bins),"HOME":str(generated_root/"out/home"),"TMPDIR":str(generated_root/"tmp"),
         "LANG":"C","LC_ALL":"C","USER":user_label,"LOGNAME":user_label,"HERMETIC_PYTHON_VERSION":"3.11"}
    links={"base/install":{"target":str(install),"targetKind":"stock-preowned-install-root",
                          "targetStat9":proof["actualBazelInstallBaseStat9"]}}
    fs,ds,_=expected_tree(bootstrap)
    for name,rel in fmt.STOCK_PREFIX_BUILTINS.items():
        q=tuple(rel.split("/"));need(q in ds,"family-inventory-entry")
        links["base/external/"+name]={"target":str(install/rel),"targetKind":"stock-embedded-prefix-root",
                                     "targetStat9":list(ds[q])}
    for name,row in proof["actualPreownedRepositories"].items():
        need("base/external/"+name not in links,"family-inventory-entry")
        links["base/external/"+name]={"target":row["actualRoot"],"targetKind":"selected-exact-local-repo-root",
                                     "targetStat9":row["actualRootStat9"]}
    java_stat=fs[("embedded_tools","jdk","bin","java")][1]
    actualBazel=Path(argv[0]);bootplan=proof["actualExactStockBootstrapPlan"]
    need(bootplan["argv"][0]==str(actualBazel) and tuple(st9(actualBazel.lstat()))==tuple(bootplan["actualExactBootstrapBinaryStat9"]) and
         st9((install/"embedded_tools/jdk/bin/java").lstat())==java_stat,"family-inventory-fixed-change")
    allow={str(actualBazel):list(st9(actualBazel.lstat())),str(install/"embedded_tools/jdk/bin/java"):list(java_stat)}
    policy=target["actualSelectedTargetAqueryPolicy"]
    need(type(policy) is dict and set(policy)=={"actualTargetSdkRoot","actualTargetSysroot","actualTargetCompilerPaths",
         "actualHostCompilerPaths","actualHostExecutionPlatforms","actualAllowedHostGeneratorMnemonics"},
         "family-inventory-entry")
    tick(d)
    return {"actualSelectedXlaRoot":str(root),"actualSelectedXlaRootStat9":target["actualSelectedXlaRootStat9"],
            "actualSelectedWorkspaceStat9":list(st),"actualSelectedWorkspacePin":p,
            "argv":argv,"exactCleanEnvironment":env,"actualKnownLocalRepositoryLinkPlan":links,
            "actualPreownedStockBootstrapInstallRoot":str(install),
            "actualExactStockBootstrapInstallReceiptPin":proof["actualExactStockBootstrapInstallReceiptPin"],
            "actualPreownedBazelAndEmbeddedJavaExecutables":allow,
            "actualSelectedTargetMaterialReceiptPin":canonical_pin(target,16*M),
            "actualSelectedSealedRoleLedgersPin":canonical_pin(target["actualSealedRoleLedgers"],M),
            "actualSelectedAuthorizedSparseAliasLedgerPin":canonical_pin(target["actualAuthorizedSparseAliasLedger"],M),
            "actualSelectedArtifactRepositoryRoleMapPin":canonical_pin(target["actualArtifactRepositoryRoleMap"],M),
            "actualSelectedTargetAqueryPolicy":policy,
            "actualTargetBuildSelected":False,"actualNoActorStarted":True}
def select_marker(root,plan,d):
    """Create only a new bounded owned proof control, no actor."""
    tick(d)
    marker=root/"control/analysis-plan.pin"
    need(root.resolve(strict=True)==root and marker.parent.resolve(strict=True)==marker.parent and
         not os.path.lexists(marker),"family-inventory-root")
    raw=canonical_marker(plan)
    need(0<len(raw)<=4096,"family-inventory-cap")
    fd=os.open(marker,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
    with os.fdopen(fd,"wb") as f:need(f.write(raw)==len(raw),"family-inventory-fixed-change")
    pp=root_fd(root);cf=None;rf=None
    try:
        cf=os.open("control",os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=pp)
        rf=os.open("analysis-plan.pin",os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=cf)
        sig=st9(os.fstat(rf));same_at(cf,"analysis-plan.pin",rf,sig)
        need(stat.S_ISREG(os.fstat(rf).st_mode) and sig[3]==1 and os.pread(rf,len(raw)+1,0)==raw,"family-inventory-fixed-change")
        same_at(cf,"analysis-plan.pin",rf,sig);tick(d)
    finally:
        if rf is not None:os.close(rf)
        if cf is not None:os.close(cf)
        os.close(pp)
    return {**plan,"actualAnalysisPlanControlPin":[len(raw),hashlib.sha256(raw).hexdigest()],
            "actualAnalysisPlanControlStat9":list(sig)}

def canonical_marker(plan):
    import json
    row={"role":"selected-native-wire-aquery-only","selectedTargetMaterialReceiptPin":plan["actualSelectedTargetMaterialReceiptPin"],
         "stockBootstrapInstallReceiptPin":plan["actualExactStockBootstrapInstallReceiptPin"],
         "workspacePin":plan["actualSelectedWorkspacePin"],
         "exactUnmarkedActorPlanPin":canonical_pin(plan,M)}
    return json.dumps(row,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
