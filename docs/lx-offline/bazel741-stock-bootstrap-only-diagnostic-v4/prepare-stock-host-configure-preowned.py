#!/usr/bin/env python3
"""Inactive stock Bazel7.4.1 native Linux GCC configuration-query formatter.

This does not run anything. The separate guarded actor may execute the exact
stock host configure probes; it is NOT a no-compiler actor and no WASI target
is built. Outputs and process receipts must be captured on the same runner.
"""
import hashlib
import json
from pathlib import Path
import os
import re
import stat
from preowned_install_handoff import rejoin_tree, expected_tree, rejoin_bootstrap_binary

BAZEL=[59580428,"c97f02133adce63f0c28678ac1f21d65fa8255c80429b588aeeba8a1fac6202b"]
REPOS={"rules_cc","platforms","bazel_skylib"}
HEX=re.compile(r"[0-9a-f]{64}\Z")
EXPR="set(@local_config_cc//:cc-compiler-k8 @local_config_cc_toolchains//:cc-toolchain-k8 @local_config_platform//:host)"
def need(c,code):
    if not c:raise RuntimeError(code)
def pin_form(x):
    need(type(x) is list and len(x)==2 and type(x[0]) is int and x[0]>0 and
         type(x[1]) is str and HEX.fullmatch(x[1]),"pin-form")
    return x
def abs_path(x):
    need(type(x) is str and x.startswith("/") and
         all(t not in ("",".","..") for t in x[1:].split("/")) and
         "\x00" not in x and "\n" not in x and "\r" not in x,"absolute-path")
    return Path(x)
def within(p,r):
    need(p==r or r in p.parents,"owned-path")
    return p
def dir_stat9(p):
    st=p.lstat()
    need(stat.S_ISDIR(st.st_mode) and p.resolve(strict=True)==p,"directory")
    return [st.st_dev,st.st_ino,st.st_mode,st.st_nlink,st.st_uid,st.st_gid,
            st.st_size,st.st_mtime_ns,st.st_ctime_ns]
def file_pin(path,limit):
    st=path.lstat()
    need(stat.S_ISREG(st.st_mode) and 0<st.st_size<=limit,"file-cap")
    def ident(x):return (x.st_dev,x.st_ino,x.st_mode,x.st_size,x.st_mtime_ns,x.st_ctime_ns)
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    d=hashlib.sha256();n=0
    with os.fdopen(fd,"rb") as f:
        need(ident(st)==ident(os.fstat(f.fileno())),"file-rejoin")
        for b in iter(lambda:f.read(1024*1024),b""):
            n+=len(b);need(n<=limit,"file-cap");d.update(b)
        need(n==st.st_size and ident(st)==ident(os.fstat(f.fileno()))==ident(path.lstat()),
             "file-rejoin")
    return [n,d.hexdigest()]
def format_plan(p,d):
    # The plan formatter binds actual receipt pins; it is not authorization.
    need(p.get("actualHostGccMetadataVerified") is True and
         p.get("actualHostCpuOS")==["x86_64","linux"] and
         p.get("actualNativeGccTarget") in ("x86_64-linux-gnu","x86_64-pc-linux-gnu") and
         p.get("actualSameRunnerFiniteHostProfileQualified") is True and
         p.get("actualFamilyNetworkDenialQualified") is True and
         p.get("actualNoPrivateData") is True,"actual-host-prerequisites")
    for k in ("actualNativeHostToolMetadataReceiptPin","actualPublicMaterialReceiptPin",
              "actualFiniteHostProfileReceiptPin","actualFamilyNetworkDenialReceiptPin",
              "actualExactOwnedOutputAndProcessPlanPin"):
        pin_form(p[k])
    root=abs_path(p["actualPublicMaterialRoot"])
    owned=abs_path(p["actualOwnedHostConfigureRoot"])
    need(root!=owned and root not in owned.parents and owned not in root.parents,
         "separate-owned-root")
    need(dir_stat9(root)==p["actualPublicMaterialRootStat9"] and
         dir_stat9(owned)==p["actualOwnedHostConfigureRootStat9"],"root-rejoin")
    bazel=within(abs_path(p["actualBazelExecutable"]),root)
    need(bazel.resolve(strict=True)==bazel and file_pin(bazel,BAZEL[0])==BAZEL,
         "bazel-release")
    # Same runner stock bootstrap owns this separate installed tree. No
    # second extraction, material copy or earlier run artifact substitution.
    install=abs_path(p["actualPreownedStockBootstrapInstallPath"])
    pub_bootstrap=abs_path(p["actualOwnedStockBootstrapRoot"])
    receipt=p["actualExactStockBootstrapInstallReceipt"]
    need(p["actualSameRunnerStockBootstrapReceiptQualified"] is True and
         install==pub_bootstrap/"out"/"install" and
         all(a!=b and a not in b.parents and b not in a.parents for a,b in
             ((pub_bootstrap,owned),(pub_bootstrap,root))),
         "preowned-install-root")
    need(rejoin_bootstrap_binary(bazel,p["actualExactStockBootstrapPlan"],receipt,
         p["actualExactStockBootstrapInstallReceiptPin"],install,d),"preowned-binary-rejoin")
    rejoin=rejoin_tree(install,receipt,d,False)
    need(rejoin["actualCompletePreownedInstallStatRejoin"] is True and
         rejoin["actualPreownedInstallCurrentRootStat9"]==p["actualPreownedStockBootstrapInstallStat9"],
         "preowned-install-rejoin")
    gcc=abs_path(p["actualNativeGccDriverAlias"])
    canonical=abs_path(p["actualNativeGccCanonicalExecutable"])
    need(gcc.resolve(strict=True)==canonical and
         file_pin(canonical,1024*1024*1024)==p["actualNativeGccExecutablePin"],
         "gcc-identity")
    bins=[abs_path(x) for x in p["actualVerifiedNativeHostBinDirectories"]]
    need(1<=len(bins)<=16 and len(bins)==len(set(bins)) and gcc.parent in bins,
         "gcc-bin-path")
    for b in bins:
        need(":" not in str(b),"gcc-bin-path")
        dir_stat9(b)
    ar=abs_path(p["actualNativeArDriverAlias"])
    arc=abs_path(p["actualNativeArCanonicalExecutable"])
    need(ar.parent in bins and ar.resolve(strict=True)==arc and
         file_pin(arc,1024*1024*1024)==p["actualNativeArExecutablePin"],"ar-identity")
    rows=p["actualPreownedRepositories"]
    need(type(rows) is dict and set(rows)==REPOS,"exact-host-bootstrap-repos")
    lines=['workspace(name = "lx_public_stock_host_configure")']
    known_links={"out/base/install":{"target":str(install),"targetKind":"stock-preowned-install-root",
        "targetStat9":p["actualPreownedStockBootstrapInstallStat9"]}}
    installed_files,installed_dirs,_=expected_tree(receipt)
    for name,relative in (("bazel_tools","embedded_tools"),("rules_java_builtin","rules_java"),
                          ("internal_platforms_do_not_use","platforms")):
        q=tuple(relative.split("/"));need(q in installed_dirs,"stock-embedded-repo")
        known_links["out/base/external/"+name]={"target":str(install/relative),
            "targetKind":"stock-embedded-repo-root","targetStat9":list(installed_dirs[q])}
    for name,leaf,expected_pin in (
        ("cc_toolchain_config.bzl","unix_cc_toolchain_config.bzl",[60244,"dfee9d4e56421497002c1bb932a1cf9323eca9273374419ca436e7d4b1421134"]),
        ("armeabi_cc_toolchain_config.bzl","armeabi_cc_toolchain_config.bzl",[2985,"c2352924e391dd002714c10a129e17310385e677527c5a9ed0c28d0e35e9de23"])):
        rel="embedded_tools/tools/cpp/"+leaf;q=tuple(rel.split("/"))
        need(q in installed_files and installed_files[q][0]==expected_pin,"stock-installed-source-link")
        known_links["out/base/external/local_config_cc/"+name]={"target":str(install/rel),
            "targetKind":"stock-installed-template","targetStat9":list(installed_files[q][1]),
            "targetPin":expected_pin,"knownAliasRoot":"out/base/external/bazel_tools",
            "knownAliasRelative":"tools/cpp/"+leaf}
    for name in sorted(rows):
        r=rows[name]
        need(r.get("actualMaterializedPublicSourceVerified") is True,"repo-material")
        for k in ("actualOfficialAuthorityPin","actualMaterializedTreePin"):pin_form(r[k])
        path=within(abs_path(r["actualRoot"]),root)
        need(dir_stat9(path)==r["actualRootStat9"],"repo-rejoin")
        need((path/"WORKSPACE").is_file() or (path/"WORKSPACE.bazel").is_file(),
             "repo-workspace")
        lines.append("local_repository(name="+json.dumps(name)+", path="+json.dumps(str(path))+")")
        known_links["out/base/external/"+name]={"target":str(path),"targetKind":"exact-preowned-public-repo-root",
            "targetStat9":r["actualRootStat9"]}
    # Exact official stock macro; this is intentionally allowed to generate
    # actual local_config_cc and local_config_cc_toolchains before aquery.
    # Stock local_config_platform and host_platform default suffix metadata
    # must also be captured, with no source download or other repo commands.
    lines+=['load("@bazel_tools//tools/cpp:cc_configure.bzl","cc_configure")',
            "cc_configure()",""]
    for n in ("out","tmp","control","out/workspace","out/home"):
        q=owned/n
        need(dir_stat9(q)==p["actualOwnedHostSubdirStat9"][n],"host-subdir-rejoin")
    for n in ("out/install","out/base","out/user","out/repository-cache","control/workspace-events.pb"):
        q=owned/n
        need(not q.exists() and not q.is_symlink(),"not-fresh-host-output")
    user=p["actualObservedHostUserName"]
    need(type(user) is str and re.fullmatch(r"[A-Za-z0-9_.-]{1,64}",user),"host-user")
    env={"PATH":":".join(str(b) for b in bins),"HOME":str(owned/"out/home"),
         "USER":user,"LOGNAME":user,"LANG":"C","LC_ALL":"C","TMPDIR":str(owned/"tmp"),
         "CC":str(gcc),"AR":str(ar),"BAZEL_CXXOPTS":"-std=c++17",
         "BAZEL_CONLYOPTS":"","BAZEL_COMPILER":"gcc"}
    # No inherited tokens, config files, environment overlays or remote
    # endpoints. The external owned launcher must use exactly this clean map.
    argv=[str(bazel),"--batch","--ignore_all_rc_files","--noautodetect_server_javabase",
          "--install_base="+str(install),
          "--output_base="+str(owned/"out/base"),"--output_user_root="+str(owned/"out/user"),
          "--host_jvm_args=-Xms64m","--host_jvm_args=-Xmx512m",
          "--host_jvm_args=-Xss512k","--host_jvm_args=-XX:ReservedCodeCacheSize=96m",
          "--host_jvm_args=-XX:MaxMetaspaceSize=256m",
          "--host_jvm_args=-XX:CompressedClassSpaceSize=64m",
          "--host_jvm_args=-XX:ActiveProcessorCount=1","--host_jvm_args=-XX:+UseSerialGC",
          "query","--noenable_bzlmod","--noexperimental_repo_remote_exec",
          "--repository_disable_download","--repository_cache="+str(owned/"out/repository-cache"),
          "--repo_env=CC="+str(gcc),"--repo_env=AR="+str(ar),
          "--repo_env=BAZEL_CXXOPTS=-std=c++17","--repo_env=BAZEL_CONLYOPTS=",
          "--repo_env=BAZEL_COMPILER=gcc",
          "--experimental_workspace_rules_log_file="+str(owned/"control/workspace-events.pb"),
          "--output=label",EXPR]
    # No --nofetch here: the explicitly approved stock host configure rules
    # must generate the genuine native repository. No download or source
    # fetch is allowed; network and actual logged requests enforce scope.
    return {"workspaceUTF8":"\n".join(lines),"cwd":str(owned/"out/workspace"),
            "argv":argv,"exactCleanEnvironment":env,
            "expectedStockDriverCompileRequests":[9,11],
            "expectedStockDriverLinkRequests":[5,6],
            "expectedStockDriverMetadataRequests":[10,16],
            "actualPreownedStockBootstrapInstallRoot":str(install),
            "actualExactStockBootstrapInstallReceiptPin":p["actualExactStockBootstrapInstallReceiptPin"],
            "actualPreownedStockBootstrapInstallStatRejoin":rejoin,
            "actualSelectedNamedInstallAndLocalRepoLinkPlan":known_links,
            "actualFullStockGeneratedLinkMapAndInventorySeparateH":True,
            "actualNoActorStarted":True,
            "actualNoTargetBuild":True,
            "actualFutureWholeFamilyCensusAndGeneratedRepoIdentityRequired":True}
