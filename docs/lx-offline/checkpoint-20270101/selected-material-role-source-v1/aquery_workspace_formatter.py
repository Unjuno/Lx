#!/usr/bin/env python3
"""Inactive selected public XLA direct-root workspace/aquery argument source.

No downloads, repository rules, Bazel, compiler, shell or subprocess launch.
An independently verified materialization/guard receipt is prerequisite to
future execution, not created by this formatter. Never use on ordinary XLA.
"""
import argparse
import hashlib
import json
import os
import re
import stat
import time
from pathlib import Path
from preowned_install_handoff import rejoin_tree, expected_tree, rejoin_bootstrap_binary

XLA_COMMIT = "df971129bd82e381954da0185b534220e21798a4"
STOCK_WORKSPACE_PIN = [2242,"c3b67df645f8bc2f566fcbe5c040d0f3ffb10a0f9af58e49b0df82dfb731bfcf"]
BAZEL_PIN = [59580428,"c97f02133adce63f0c28678ac1f21d65fa8255c80429b588aeeba8a1fac6202b"]
SELECTED_TOOLCHAIN = "lx_wasi_sdk34"
HOST_TOOLCHAIN = "local_config_cc_toolchains"
ROOT_TARGET = "//xla/pjrt/plugin/lx_static_reference:native_wire_codec"
MANDATORY = (
    "platforms","bazel_skylib","rules_cc","rules_python","bazel_features",
    "llvm-raw","llvm-project","stablehlo","com_google_absl",
    "local_config_cc","local_config_platform","host_platform","internal_platforms_do_not_use",
    SELECTED_TOOLCHAIN,HOST_TOOLCHAIN,
)
# Add an actual required repo ONLY through a new root-selected source plan
# and exact authority/materialization receipt. This is not a fake repo maker.
# These optional real official repositories have pinned authority in the plan;
# presence is not claimed mandatory without actual graph evidence.
OPTIONAL = ("rules_license","rules_java","rules_proto",
            "local_config_python")
MAX_PROOF = 1024*1024
MAX_INSTALL_RECEIPT=16*1024*1024
GENERATED_HOST_REPOS={"local_config_cc","local_config_platform","host_platform","local_config_cc_toolchains"}
STOCK_PREFIX_BUILTINS={"bazel_tools":"embedded_tools","rules_java_builtin":"rules_java"}
H = re.compile(r"[0-9a-f]{64}\Z")

def need(c, code):
    if not c: raise RuntimeError(code)

def pin_form(p):
    need(type(p) is list and len(p)==2 and type(p[0]) is int and p[0]>=0 and
         type(p[1]) is str and H.fullmatch(p[1]),"pin-form")
    return p

def file_pin(path, max_bytes):
    st0=path.lstat()
    need(stat.S_ISREG(st0.st_mode) and 0<=st0.st_size<=max_bytes,"file-shape")
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    d=hashlib.sha256(); n=0
    def ident(st):
        return (st.st_dev,st.st_ino,st.st_mode,st.st_size,st.st_mtime_ns,st.st_ctime_ns)
    with os.fdopen(fd,"rb") as f:
        need(ident(st0)==ident(os.fstat(f.fileno())),"file-pin-rejoin")
        for b in iter(lambda:f.read(1024*1024),b""):
            n+=len(b); need(n<=max_bytes,"file-pin-cap"); d.update(b)
        need(ident(st0)==ident(os.fstat(f.fileno()))==ident(path.lstat()), "file-pin-rejoin")
    need(n==st0.st_size,"file-size-rejoin")
    return [n,d.hexdigest()]

def unique_obj(pairs):
    d={}
    for k,v in pairs:
        need(k not in d,"duplicate-json-key")
        d[k]=v
    return d

def load_proof(path):
    def ident(st):
        return (st.st_dev,st.st_ino,st.st_mode,st.st_size,st.st_mtime_ns,st.st_ctime_ns)
    st0=path.lstat()
    need(stat.S_ISREG(st0.st_mode) and 0<st0.st_size<=MAX_PROOF,"proof-shape-cap")
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    with os.fdopen(fd,"rb") as f:
        need(ident(st0)==ident(os.fstat(f.fileno())),"proof-descriptor-rejoin")
        raw=f.read(MAX_PROOF+1)
        need(len(raw)==st0.st_size<=MAX_PROOF and
             ident(st0)==ident(os.fstat(f.fileno()))==ident(path.lstat()),
             "proof-descriptor-rejoin")
    expected=[len(raw),hashlib.sha256(raw).hexdigest()]
    return json.loads(raw.decode("utf-8"),object_pairs_hook=unique_obj),expected

def canonical(path):
    need(type(path) is str and path.startswith("/") and
         all(x not in ("",".","..") for x in path[1:].split("/")) and
         "\x00" not in path and "\r" not in path and "\n" not in path,
         "absolute-path")
    return Path(path)

def stat9_dir(path):
    s=path.lstat()
    need(stat.S_ISDIR(s.st_mode) and path.resolve(strict=True)==path,"directory-root")
    return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,
            s.st_size,s.st_mtime_ns,s.st_ctime_ns]

def inside(p,root):
    need(p==root or root in p.parents,"owned-root")
    return p

def exact_preowned_roots(proof,receipt,d):
    material=canonical(proof["actualPublicMaterialRoot"])
    boot=canonical(proof["actualOwnedStockBootstrapRoot"])
    host=canonical(proof["actualOwnedStockHostConfigureRoot"])
    install=canonical(proof["actualBazelInstallBase"])
    need(proof["actualSameRunnerStockBootstrapReceiptQualified"] is True and
         proof["actualSameRunnerStockHostGeneratedRepoReceiptQualified"] is True and
         install==boot/"out"/"install" and all(a!=b and a not in b.parents and b not in a.parents for a,b in
             ((material,boot),(material,host),(boot,host))),"same-run-preowned-roots")
    need(rejoin_bootstrap_binary(canonical(proof["actualBazelExecutable"]),proof["actualExactStockBootstrapPlan"],receipt,
         proof["actualExactStockBootstrapInstallReceiptPin"],install,d),
         "preowned-binary-rejoin")
    r=rejoin_tree(install,receipt,d,True)
    need(r["actualCompletePreownedInstallStatRejoin"] is True and
         r["actualPreownedInstallCurrentRootStat9"]==proof["actualBazelInstallBaseStat9"],"bazel-install-rejoin")
    _,dirs,_=expected_tree(receipt)
    for name,relative in STOCK_PREFIX_BUILTINS.items():
        q=tuple(relative.split("/"));need(q in dirs,"stock-prefix-builtin")
        need(stat9_dir(install/relative)==list(dirs[q]),"stock-prefix-builtin")
        # Exact stock prefix already declares these. Do not duplicate or
        # synthesize a marker. The stock rules_java_builtin local.bzl rule
        # has only a preowned directory symlink implementation.
    need(("platforms",) in dirs and stat9_dir(install/"platforms")==list(dirs[("platforms",)]),
         "stock-embedded-platforms")
    return material,boot,host,install,r

def format_sources(proof,roots):
    need(type(proof) is dict and proof.get("actualXlaCommit")==XLA_COMMIT and
         proof.get("actualSelectedPublicSourceOverlayVerified") is True and
         proof.get("actualNoPrivateInput") is True and
         proof.get("actualStockHostCpuValue") == "k8" and
         proof.get("actualStockHostConstraints") == ["@platforms//cpu:x86_64","@platforms//os:linux"],
         "selected-source-proof")
    material,boot,host,install,rejoin=roots
    selected=inside(canonical(proof["actualSelectedXlaRoot"]),material)
    need(stat9_dir(selected)==proof["actualSelectedXlaRootStat9"],"xla-root-stat")
    need(file_pin(selected/"WORKSPACE",4096)==STOCK_WORKSPACE_PIN,"stock-workspace-pin")
    # Required source/manifests are separately validated actual receipts; this
    # formatter only binds exact root stat identity and receipt pin. No fake
    # repository or missing dependency is filled in.
    pin_form(proof["actualIndependentPublicMaterializationReceiptPin"])
    rows=proof["actualPreownedRepositories"]
    need(type(rows) is dict and set(MANDATORY)<=set(rows)<=set(MANDATORY+OPTIONAL),
         "exact-inactive-repository-names")
    paths={}
    stats={}
    for name,row in rows.items():
        need(type(row) is dict and row.get("actualMaterializedPublicSourceVerified") is True and
             row.get("actualNoPostCloseRepositoryCommandOrDownloadNeeded") is True,"repo-material")
        pin_form(row.get("actualOfficialAuthorityPin"))
        pin_form(row.get("actualMaterializedTreePin"))
        root=canonical(row["actualRoot"])
        if name in GENERATED_HOST_REPOS:
            need(root==host/"out"/"base"/"external"/name and
                 row.get("actualSameRunnerStockGeneratedRepoCompleteVerified") is True,
                 "stock-generated-host-repo")
        elif name=="internal_platforms_do_not_use":
            need(root==install/"platforms" and row.get("actualStockEmbeddedMaterialVerified") is True,
                 "stock-embedded-platforms")
        else:inside(root,material)
        need(stat9_dir(root)==row["actualRootStat9"],"repo-root-rejoin")
        # A genuine local repository requires a real workspace boundary.
        # An exact permitted source symlink (LLVM overlay) must already have
        # been independently verified in its actual materialization receipt.
        wf=[root/"WORKSPACE",root/"WORKSPACE.bazel"]
        need(any(x.is_file() for x in wf),"repo-workspace-missing")
        need(root not in paths.values(),"repository-root-alias")
        paths[name]=root
        stats[name]=row["actualRootStat9"]
    # Direct native_wire_codec analysis has no proven TSL source/load edge.
    # Do not materialize a fabricated WORKSPACE or pretend the ordinary
    # stock tf_vendored provider is an admitted local_repository. If the
    # configured graph actually requires TSL, its genuine vendored alias
    # and metadata need a separately verified source/material plan.
    lines=['workspace(name = "xla")','']
    for name in sorted(paths):
        # Preserve stock LLVM repo mapping; no invented binding for missing
        # repo. If a selected target actually uses it, real local_config_python
        # material must be supplied as an optional exact public repository.
        mapping=', repo_mapping = {"@python_runtime":"@local_config_python"}' if name=="llvm-project" else ""
        lines.append("local_repository(name = "+json.dumps(name)+
                     ", path = "+json.dumps(str(paths[name]))+mapping+")")
    lines+=["",
      'register_execution_platforms("@local_config_platform//:host")',
      'register_toolchains("@lx_wasi_sdk34//:wasip1_cc","@local_config_cc_toolchains//:cc-toolchain-k8")',
      ""]
    workspace="\n".join(lines)
    for name,root in paths.items():
        need(stat9_dir(root)==stats[name],"repo-final-root-rejoin")
    need(stat9_dir(selected)==proof["actualSelectedXlaRootStat9"],"xla-final-root-rejoin")
    return workspace

def exact_query_args(proof,roots):
    need(proof.get("actualSeparateNoNetworkAndSelectedRepoNoCommandRouteQualified") is True and
         proof.get("actualFiniteFamilyProfileIndependentlyQualified") is True and
         proof.get("actualSeparateImmutableSourceAndInstallBaseVerified") is True,
         "actual-actor-preconditions")
    for k in ("actualNoNetworkAndSelectedRepoNoCommandReceiptPin",
              "actualExactOwnedProcessCensusPlanPin",
              "actualExactFiniteFamilyReceiptPin",
              "actualSelectedWorkspacePeerPin",
              "actualPublicMaterialInventoryPin"):
        pin_form(proof[k])
    root,boot,host,install,rejoin=roots
    bazel=inside(canonical(proof["actualBazelExecutable"]),root)
    need(bazel.resolve(strict=True)==bazel and file_pin(bazel,BAZEL_PIN[0])==BAZEL_PIN,"bazel-release-pin")
    # Paths are fresh owned analysis outputs, not an ambient cache.
    outroot=canonical(proof["actualOwnedAnalysisOutputRoot"])
    need(all(a!=outroot and a not in outroot.parents and outroot not in a.parents for a in (root,boot,host)),
         "separate-output-root")
    need(stat9_dir(outroot)==proof["actualOwnedAnalysisOutputRootStat9"],"output-root-rejoin")
    for x in (outroot/"base",outroot/"user",outroot/"repository-cache",outroot/"workspace-events.pb"):
        need(not x.exists() and not x.is_symlink(),"fresh-output-subroot")
    startup=[
      str(bazel),"--batch","--ignore_all_rc_files","--noautodetect_server_javabase",
      "--install_base="+str(install),"--output_user_root="+str(outroot/"user"),
      "--output_base="+str(outroot/"base"),
      "--host_jvm_args=-Xms64m","--host_jvm_args=-Xmx512m",
      "--host_jvm_args=-Xss512k","--host_jvm_args=-XX:ReservedCodeCacheSize=96m",
      "--host_jvm_args=-XX:MaxMetaspaceSize=256m",
      "--host_jvm_args=-XX:CompressedClassSpaceSize=64m",
      "--host_jvm_args=-XX:ActiveProcessorCount=1","--host_jvm_args=-XX:+UseSerialGC",
    ]
    flags=[
      # Fresh output_base means stock RepositoryDelegatorFunction cannot
      # create absent local repos with --nofetch. --fetch here authorizes only
      # selected native local symlink/marker materialization prior to graph
      # observation, plus the two exact genuine stock prefix built-ins.
      "aquery","--nobuild","--fetch","--repository_disable_download",
      "--repository_cache="+str(outroot/"repository-cache"),
      "--noenable_bzlmod","--noexperimental_repo_remote_exec",
      "--incompatible_enable_cc_toolchain_resolution=true",
      "--platforms=@lx_wasi_sdk34//:wasip1",
      "--host_platform=@local_config_platform//:host",
      "--extra_execution_platforms=@local_config_platform//:host",
      "--extra_toolchains=@lx_wasi_sdk34//:wasip1_cc,@local_config_cc_toolchains//:cc-toolchain-k8",
      "--define=lx_static_wasip1_reference=true",
      "--define=framework_shared_object=false",
      "--define=tsl_protobuf_header_only=true",
      "--define=use_fast_cpp_protos=true","--define=allow_oversize_protos=true",
      "--define=grpc_no_ares=true",
      "--copt=-DLX_STATIC_WASIP1_REFERENCE_INTERPRETER",
      "--nostart_end_lib","--compilation_mode=opt","--jobs=1",
      "--symlink_prefix=/",
      "--repo_env=HERMETIC_PYTHON_VERSION=3.11",
      "--experimental_workspace_rules_log_file="+str(outroot/"workspace-events.pb"),
      "--output=jsonproto","--include_artifacts","--include_commandline",
      "--include_param_files","--include_file_write_contents",
      "deps("+ROOT_TARGET+")",
    ]
    # Explicitly no remote executor/cache endpoint or host/user .bazelrc.
    # These flags are an inactive source candidate; a true actual --nobuild
    # no-network selected source route and actual process census are separate;
    # an unexpected repository command/compiler or unknown census is H.
    return startup+flags

def load_exact_install_receipt(proof):
    root=canonical(proof["actualOwnedStockBootstrapRoot"])
    path=root/"control"/"actual-installed-tree.json"
    need(path.resolve(strict=True)==path and path==canonical(proof["actualExactStockBootstrapInstallReceiptPath"]),
         "stock-bootstrap-receipt-path")
    expected=pin_form(proof["actualExactStockBootstrapInstallReceiptPin"])
    st=path.lstat()
    need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size==expected[0] and 0<st.st_size<=MAX_INSTALL_RECEIPT,
         "stock-bootstrap-receipt-cap")
    def ident(q):return (q.st_dev,q.st_ino,q.st_mode,q.st_nlink,q.st_size,q.st_mtime_ns,q.st_ctime_ns)
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    with os.fdopen(fd,"rb") as f:
        need(ident(st)==ident(os.fstat(f.fileno())),"stock-bootstrap-receipt-rejoin")
        raw=f.read(MAX_INSTALL_RECEIPT+1)
        need([len(raw),hashlib.sha256(raw).hexdigest()]==expected and
             ident(st)==ident(os.fstat(f.fileno()))==ident(path.lstat()),"stock-bootstrap-receipt-rejoin")
    return json.loads(raw.decode("utf-8"),object_pairs_hook=unique_obj)

def output_controls(proof, proof_path, workspace_path, argv_path):
    control=canonical(proof["actualOwnedSourceControlRoot"])
    material=canonical(proof["actualPublicMaterialRoot"])
    analysis=canonical(proof["actualOwnedAnalysisOutputRoot"])
    boot=canonical(proof["actualOwnedStockBootstrapRoot"]);host=canonical(proof["actualOwnedStockHostConfigureRoot"])
    need(all(a!=b and a not in b.parents and b not in a.parents for a,b in
             ((control,material),(control,analysis),(control,boot),(control,host))),"separate-control-root")
    need(stat9_dir(control)==proof["actualOwnedSourceControlRootStat9"],"control-root-rejoin")
    need(proof_path==control/"actual-material-preflight.json" and
         workspace_path==control/"selected-WORKSPACE" and
         argv_path==control/"exact-aquery-argv.json","exact-control-paths")
    return control

def write_controls(control,proof,workspace,argv_record):
    rootfd=os.open(control,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
    def ident(s):
        return (s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid)
    def stat9(s):
        return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,
                s.st_size,s.st_mtime_ns,s.st_ctime_ns]
    try:
        first=os.fstat(rootfd)
        need(stat9(first)==proof["actualOwnedSourceControlRootStat9"] and
             stat9(first)==stat9(control.lstat()),"control-descriptor-rejoin")
        for name,value in (("selected-WORKSPACE",workspace),
                           ("exact-aquery-argv.json",argv_record)):
            raw=value.encode("utf-8")
            need(0<len(raw)<=MAX_PROOF,"control-output-cap")
            fd=os.open(name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,
                       0o600,dir_fd=rootfd)
            with os.fdopen(fd,"wb") as f:
                f.write(raw)
                f.flush()
                st=os.fstat(f.fileno())
                need(stat.S_ISREG(st.st_mode) and st.st_size==len(raw),"control-output-size")
            expected=[len(raw),hashlib.sha256(raw).hexdigest()]
            need(file_pin(control/name,MAX_PROOF)==expected,"control-output-readback")
            need(ident(first)==ident(os.fstat(rootfd))==ident(control.lstat()),"control-final-root")
    finally:
        os.close(rootfd)

def main():
    a=argparse.ArgumentParser()
    a.add_argument("proof",type=Path)
    a.add_argument("workspace_output",type=Path)
    a.add_argument("argv_output",type=Path)
    x=a.parse_args()
    p,pp=load_proof(x.proof)
    control=output_controls(p,x.proof,x.workspace_output,x.argv_output)
    receipt=load_exact_install_receipt(p);d=time.monotonic_ns()+30_000_000_000
    roots=exact_preowned_roots(p,receipt,d)
    workspace=format_sources(p,roots)
    argv=exact_query_args(p,roots)
    need(time.monotonic_ns()<=d,"source-format-deadline")
    root,boot,host,install,rejoin=roots
    links={"base/install":{"target":str(install),"targetKind":"stock-preowned-install-root",
                          "targetStat9":p["actualBazelInstallBaseStat9"]}}
    _,dirs,_=expected_tree(receipt)
    for name,relative in STOCK_PREFIX_BUILTINS.items():
        links["base/external/"+name]={"target":str(install/relative),"targetKind":"stock-embedded-prefix-root",
            "targetStat9":list(dirs[tuple(relative.split("/"))])}
    for name,row in p["actualPreownedRepositories"].items():
        links["base/external/"+name]={"target":row["actualRoot"],"targetKind":"selected-exact-local-repo-root",
            "targetStat9":row["actualRootStat9"]}
    record={"schema":"LX inactive one Bazel741 selected native-wire aquery local materialization argv",
            "proofPin":pp,"argv":argv,"actualStarts":0,"actualNoPublicMutation":True,
            "actualSelectedLocalRepoMaterializationOnly":True,
            "actualStockPrefixRepositoryNames":["bazel_tools","rules_java_builtin"],
            "actualZeroLoggedRepositoryCommandAndDownloadProofRequiredSeparately":True,
            "actualKnownLocalRepositoryLinkPlan":links,
            "actualCompleteStockBuiltInAndTransitiveClosureStillH":True}
    write_controls(control,p,workspace,json.dumps(record,indent=2)+"\n")
    print('{"stage":"selected-xla-direct-aquery-source-format","status":"GO","actorStarts":0}')
if __name__=="__main__": main()
