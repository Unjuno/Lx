#!/usr/bin/env python3
"""Exact workspace log supplement for selected local repository materialization.

Only genuine stock local.bzl symlink calls from two source-pinned embedded
directory roles. Native local_repository symlinks do not imply a log event.
No logged execute is not a complete OS process/compile start census.
"""
import collections,re
from pathlib import Path
from host_workspace_log import (CAP,MAX_EVENTS,MAX_FRAME,Hold,need,varint,fields,
    utf,text_field,parse_log)
NAMES={"rules_java_builtin":"rules_java","internal_platforms_do_not_use":"platforms"}
SCHEMA={1:(2,False),2:(2,False)}|{n:(2,False) for n in range(3,15)}
def abs_path(v):
    need(type(v) is str and v.startswith("/") and "\0" not in v and
         all(t not in ("",".","..") for t in v[1:].split("/")),"absolute-path")
    return Path(v)
def policy_map(install,base,mode):
    i=abs_path(install);b=abs_path(base)
    need(mode in ("host","query"),"policy-fields")
    allowed=NAMES if mode=="host" else {"rules_java_builtin":NAMES["rules_java_builtin"]}
    source=[str(i/"embedded_tools/tools/build_defs/repo/local.bzl"),
            str(b/"external/bazel_tools/tools/build_defs/repo/local.bzl"),
            "@bazel_tools//tools/build_defs/repo:local.bzl"]
    return {name:{"target":str(i/rel),"path":str(b/"external"/name),
                  "sourcePrefixes":[x+":62:" for x in source]} for name,rel in allowed.items()}
def local_event(frame,k,context,policy):
    # Exact stock repository_ctx.symlink posts targetPath, linkPath and
    # caller Location before createSymbolicLink. Only this known source.
    name=None
    for n in policy:
        if context in ("repository @"+n,"repository @@"+n):name=n;break
    if name is None:return None
    need(k==8,"unexpected-stock-local-event")
    loc=text_field(frame,1,4096);p=policy[name]
    need(any(loc.startswith(s) and re.fullmatch(r"[1-9][0-9]*",loc[len(s):]) for s in p["sourcePrefixes"]),
         "unexpected-stock-local-source")
    event=fields(frame[k],{1:(2,False),2:(2,False)})
    need(set(event)=={1,2} and text_field(event,1,4096)==p["target"] and
         text_field(event,2,4096)==p["path"],"unexpected-stock-local-link")
    return name
def split_events(raw,install,base,mode):
    need(type(raw) is bytes and len(raw)<=CAP,"file-shape-cap")
    policy=policy_map(install,base,mode);i=0;events=0;rest=[];local=collections.Counter()
    while i<len(raw):
        start=i;n,i=varint(raw,i);events+=1
        need(events<=MAX_EVENTS and 0<n<=MAX_FRAME and i+n<=len(raw),"event-frame")
        frame=fields(raw[i:i+n],SCHEMA);i+=n
        kinds=set(frame)&set(range(3,15));need(len(kinds)==1,"event-oneof")
        k=next(iter(kinds));context=text_field(frame,2,4096)
        if k==3 and mode=="query":raise Hold("post-close-repository-execute-event")
        if k in (4,5):raise Hold("post-close-download-event")
        if k in (11,13,14):raise Hold("post-close-material-mutation-event")
        name=local_event(frame,k,context,policy)
        if name is None:
            need(mode=="host","unexpected-stock-query-metadata-event")
            rest.append(raw[start:i])
        else:
            local[name]+=1;need(local[name]==1,"stock-local-event-repeat")
    need(i==len(raw),"event-trailing")
    return b"".join(rest),{"actualStockLocalSymlinkRequestCounts":dict(sorted(local.items())),
                           "actualTotalLoggedEvents":events}
def parse_host_with_exact_builtins(raw,host_policy,install,base):
    rest,local=split_events(raw,install,base,"host")
    out=parse_log(rest,host_policy);out.update(local)
    out["actualNoAdditionalStockLocalExecuteOrDownloadRequests"]=True
    return out
def parse_query_local_materialization_only(raw,install,base):
    rest,out=split_events(raw,install,base,"query")
    need(rest==b"","unexpected-stock-query-metadata-event")
    out.update({"status":"GO-exact-logged-stock-local-symlink-only",
         "actualLoggedRepositoryExecuteRequests":0,"actualLoggedDownloadOrMaterialMutationRequests":0,
         "actualNoTotalProcessStartOrCompilerStartClaim":True,
         "actualCompleteSameRunLogFlushAndOwnedReleaseAndExactLinkMarkersRequired":True})
    return out
