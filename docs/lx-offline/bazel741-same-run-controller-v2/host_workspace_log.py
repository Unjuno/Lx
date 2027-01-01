#!/usr/bin/env python3
"""Read one bounded stock Bazel 7.4.1 WorkspaceEvent log after owned release.

Actual local repository execute events are posted before subprocess execution.
This proves exact logged driver requests, not an individual OS-start/wait or
RC for each request. The same-run process census and generated stock repo
identity are separate required evidence. No raw args/env/path emitted.
"""
import argparse
import collections
import hashlib
import json
import os
from pathlib import Path
import re
import stat

CAP = 16*1024*1024
MAX_FRAME = 1024*1024
MAX_EVENTS = 4096
MAX_FIELDS = 512
MAX_STR = 32768
H = re.compile(r"[0-9a-f]{64}\Z")
STOCK_GCC_CONTEXT = {"repository @local_config_cc","repository @@local_config_cc"}
META_CONTEXTS = STOCK_GCC_CONTEXT | {
    "repository @local_config_cc_toolchains","repository @@local_config_cc_toolchains",
    "repository @local_config_platform","repository @@local_config_platform",
    "repository @host_platform","repository @@host_platform",
}
COMPILE_OPTS = {
    "-print-resource-dir","-fno-canonical-system-headers","-no-canonical-prefixes",
    "-Wthread-safety","-Wself-assign","-Wunused-but-set-parameter",
    "-Wno-free-nonheap-object","-fcolor-diagnostics","-pass-exit-codes",
}
LINK_PROBES = {"-Wl,-no-as-needed","-Wl,--push-state","-Wl,-z,relro,-z,now","-Wl,--gc-sections"}
class Hold(Exception): pass
def need(c,code):
    if not c: raise Hold(code)

def identity(st):
    return (st.st_dev,st.st_ino,st.st_mode,st.st_size,st.st_mtime_ns,st.st_ctime_ns)

def read_exact(path,cap,allow_empty=False):
    st0=path.lstat()
    need(stat.S_ISREG(st0.st_mode) and int(not allow_empty)<=st0.st_size<=cap,"file-shape-cap")
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    with os.fdopen(fd,"rb") as f:
        need(identity(st0)==identity(os.fstat(f.fileno())),"file-rejoin")
        b=f.read(cap+1)
        need(len(b)==st0.st_size<=cap and
             identity(st0)==identity(os.fstat(f.fileno()))==identity(path.lstat()),
             "file-rejoin")
    return b,[len(b),hashlib.sha256(b).hexdigest()]

def varint(buf,p):
    start=p;v=0
    for i in range(10):
        need(p<len(buf),"truncated-varint")
        b=buf[p];p+=1
        need(i<9 or b<=1,"varint-overflow")
        v|=(b&127)<<(7*i)
        if b<128:
            need(i==0 or b!=0,"noncanonical-varint")
            return v,p
    raise Hold("varint-overflow")

def fields(buf,schema):
    """schema maps exact field number to (wire-type, repeated)."""
    p=0;out={};n=0
    while p<len(buf):
        tag,p=varint(buf,p)
        i=tag>>3;t=tag&7
        need(i in schema and t==schema[i][0],"proto-field-wire")
        n+=1
        need(n<=MAX_FIELDS,"proto-field-cap")
        if t==0:
            val,p=varint(buf,p)
        elif t==2:
            m,p=varint(buf,p)
            need(m<=MAX_FRAME and p+m<=len(buf),"proto-length")
            val=buf[p:p+m];p+=m
        else:
            raise Hold("proto-wire")
        if schema[i][1]:
            out.setdefault(i,[]).append(val)
        else:
            need(i not in out,"proto-duplicate-field")
            out[i]=val
    return out

def utf(b,cap=MAX_STR):
    need(type(b) is bytes and len(b)<=cap,"proto-string-shape")
    s=b.decode("utf-8")
    need("\x00" not in s,"proto-nul")
    return s

def text_field(d,i,cap=MAX_STR):
    need(i in d,"proto-required-field")
    return utf(d[i],cap)

def bounded_policy(p):
    need(type(p) is dict and set(p)=={"actualPinnedNativeGccDriverAlias",
        "actualPinnedNativeGccDriverPin","actualPinnedNativeGccFamily",
        "actualOwnedLocalConfigCcRoot","actualVerifiedHostBinDirectories",
        "actualCleanActorEnvironment","actualSourceAuthorityPin"},"policy-fields")
    def pin(x):
        need(type(x) is list and len(x)==2 and type(x[0]) is int and x[0]>0 and
             type(x[1]) is str and H.fullmatch(x[1]),"pin-form")
    pin(p["actualPinnedNativeGccDriverPin"]);pin(p["actualSourceAuthorityPin"])
    need(p["actualPinnedNativeGccFamily"]=="gcc-linux-x86_64","host-gcc-family")
    for n in ("actualPinnedNativeGccDriverAlias","actualOwnedLocalConfigCcRoot"):
        a=p[n]
        need(type(a) is str and a.startswith("/") and "\x00" not in a and
             all(k not in ("",".","..") for k in a[1:].split("/")),"absolute-path")
    bins=p["actualVerifiedHostBinDirectories"]
    need(type(bins) is list and 1<=len(bins)<=16 and len(set(bins))==len(bins) and
         all(type(x) is str and x.startswith("/") and "\x00" not in x for x in bins),
         "host-bin-dirs")
    env=p["actualCleanActorEnvironment"]
    need(type(env) is dict and len(env)<=64 and all(
         type(k) is str and type(v) is str and len(v)<=4096 and "\x00" not in v
         for k,v in env.items()),"clean-env-shape")
    # Raw event env is never printed. Only predeclared non-secret environment
    # names in the selected launcher may be present.
    safe={"PATH","HOME","USER","LOGNAME","LANG","LC_ALL","TMPDIR","TMP","TEMP",
          "JAVA_HOME","CC","AR","GCOV","BAZEL_CXXOPTS","BAZEL_CONLYOPTS",
          "BAZEL_COMPILER","BAZEL_SH","BAZEL_LLVM_COV","BAZEL_LLVM_PROFDATA",
          "BAZEL_DO_NOT_DETECT_CPP_TOOLCHAIN","CC_CONFIGURE_DEBUG","SHELL","PWD"}
    need(set(env)<=safe and env.get("CC")==p["actualPinnedNativeGccDriverAlias"] and
         env.get("BAZEL_CXXOPTS")=="-std=c++17" and
         env.get("BAZEL_DO_NOT_DETECT_CPP_TOOLCHAIN","0")!="1","clean-env-contract")
    return p

def parse_exec(value,p,where,context):
    f=fields(value,{2:(2,True),3:(0,False),4:(2,True),5:(0,False),6:(2,False)})
    argv=[utf(x) for x in f.get(2,[])]
    need(1<=len(argv)<=64 and all(x and "\n" not in x and "\r" not in x for x in argv),
         "execute-argv")
    need(f.get(3)==600 and f.get(5,0)==1,"stock-execute-parameters")
    out=text_field(f,6,4096)
    need(out==p["actualOwnedLocalConfigCcRoot"],"stock-execute-cwd")
    seen={}
    for q in f.get(4,[]):
        v=fields(q,{1:(2,False),2:(2,False)})
        k=utf(v.get(1,b""),256);x=utf(v.get(2,b""),4096)
        need(k and k not in seen,"env-map-duplicate")
        seen[k]=x
    need(all(k in p["actualCleanActorEnvironment"] and
             p["actualCleanActorEnvironment"][k]==v for k,v in seen.items()),
         "unexpected-event-environment")
    need(context in STOCK_GCC_CONTEXT,"unexpected-execute-context")
    need(argv[0]==p["actualPinnedNativeGccDriverAlias"],"unexpected-execute-tool")
    m=re.search(r"(?:/|:)unix_cc_configure\.bzl:([0-9]+):[0-9]+\Z",where)
    need(m is not None,"unexpected-execute-source")
    line=int(m[1]);args=argv[1:]
    empty=p["actualOwnedLocalConfigCcRoot"]+"/tools/cpp/empty.cc"
    # All stock native GCC execute forms from exact unix_cc_configure.bzl.
    if args==["-v"]:
        need(line==271,"metadata-source-line")
        return "metadata-version-v","-v"
    if args==["--version"]:
        need(line==276,"metadata-source-line")
        return "metadata-version","--version"
    allowed_extra={"-std=c++17","-stdlib=libc++","-fno-canonical-system-headers",
                   "-no-canonical-prefixes"}
    if len(args)>=4 and args[:4] in (["-E","-xc","-","-v"],["-E","-xc++","-","-v"]):
        need(line==124 and len(args[4:])==len(set(args[4:])) and
             set(args[4:])<=allowed_extra,"preprocess-args")
        return "metadata-preprocess",args[1]
    if args and args[0]=="-print-resource-dir" and "-c" not in args:
        need(line==146 and len(args[1:])==len(set(args[1:])) and
             set(args[1:])<=allowed_extra,"resource-dir-args")
        return "metadata-resource-dir","-print-resource-dir"
    if len(args)==5 and args[0] in COMPILE_OPTS and args[1:]==["-o","/dev/null","-c",empty]:
        need(line==155,"compile-probe-source-line")
        return "host-compile",args[0]
    if (len(args)==7 and args[:5]==[empty,"-o","/dev/null","-Wl,--start-lib","-Wl,--end-lib"] and
        args[5] in ("-fuse-ld=lld","-fuse-ld=gold") and args[6]=="-v"):
        need(line==187,"linker-discovery-source-line")
        return "host-link-discovery",args[5]
    if len(args)>=4 and args[-3:]==["-o","/dev/null",empty] and args[-4] in LINK_PROBES:
        prefix=args[:-4]
        allowed={"-fuse-ld=lld","-fuse-ld=gold"}|{"-B"+x for x in p["actualVerifiedHostBinDirectories"]}
        need(line==167 and len(prefix)<=4 and set(prefix)<=allowed and
             len(prefix)==len(set(prefix)) and
             sum(x.startswith("-fuse-ld=") for x in prefix)<=1,
             "link-probe-args")
        return "host-link-option",args[-4]
    raise Hold("unexpected-stock-host-command")

def parse_log(raw,policy):
    p=bounded_policy(policy);i=0;events=0
    roles=collections.Counter();detail=collections.Counter();meta=collections.Counter()
    allowed={1:(2,False),2:(2,False)}|{n:(2,False) for n in range(3,15)}
    while i<len(raw):
        events+=1
        need(events<=MAX_EVENTS,"event-cap")
        n,i=varint(raw,i)
        need(0<n<=MAX_FRAME and i+n<=len(raw),"event-frame")
        frame=fields(raw[i:i+n],allowed);i+=n
        kinds=set(frame)&set(range(3,15));need(len(kinds)==1,"event-oneof")
        k=next(iter(kinds))
        context=text_field(frame,2,4096)
        where=utf(frame.get(1,b""),4096)
        if k in (4,5):
            raise Hold("post-close-download-event")
        if k in (11,13,14):
            raise Hold("post-close-material-mutation-event")
        if k==3:
            role,option=parse_exec(frame[k],p,where,context)
            roles[role]+=1
            detail[(role,option)]+=1
        else:
            need(k in (6,7,8,9,10,12) and context in META_CONTEXTS,
                 "unexpected-metadata-context")
            # The outer exact oneof is validated. Other metadata event
            # content remains source-bound by actual generated output
            # inventory; it is not asserted as a complete file manifest.
            meta[k]+=1
    need(events>0 and i==len(raw),"empty-or-trailing-log")
    need(roles["metadata-version-v"]==3 and roles["metadata-version"]==1 and
         roles["metadata-preprocess"]==6 and roles["metadata-resource-dir"]<=6,
         "metadata-request-counts")
    for option in COMPILE_OPTS-{"-fno-canonical-system-headers","-no-canonical-prefixes"}:
        need(detail[("host-compile",option)]==1,"compile-probe-count")
    need(detail[("host-compile","-fno-canonical-system-headers")]==2 and
         detail[("host-compile","-no-canonical-prefixes")] in (0,1,2) and
         9<=roles["host-compile"]<=11,"compile-probe-count")
    need(detail[("host-link-discovery","-fuse-ld=lld")]==1 and
         detail[("host-link-discovery","-fuse-ld=gold")] in (0,1),"link-discovery-count")
    for option in LINK_PROBES:
        need(detail[("host-link-option",option)]==1,"link-probe-count")
    need(5<=roles["host-link-discovery"]+roles["host-link-option"]<=6,
         "link-probe-count")
    return {"status":"GO-stock-logged-requests-only","eventCount":events,
            "metadataEventCountsByProtoField":dict(sorted(meta.items())),
            "actualLoggedDriverRequestsByRole":dict(sorted(roles.items())),
            "actualLoggedHostCompileRequests":roles["host-compile"],
            "actualLoggedHostLinkRequests":roles["host-link-discovery"]+roles["host-link-option"],
            "actualLoggedUnknownOrDownloadRequests":0,
            "actualLoggedMaterialMutationEventKinds11_13_14":0,
            "actualNoIndividualProcessStartWaitOrReturncodeClaim":True,
            "actualGeneratedStockReposAndOwnedProcessCensusSeparate":True}

def parse_no_command_log(raw,policy):
    need(type(policy) is dict and set(policy)=={
       "actualAllowedMetadataEventsByContext","actualSourceAuthorityPin"},"policy-fields")
    p=policy["actualSourceAuthorityPin"]
    need(type(p) is list and len(p)==2 and type(p[0]) is int and p[0]>0 and
         type(p[1]) is str and H.fullmatch(p[1]),"pin-form")
    allow=policy["actualAllowedMetadataEventsByContext"]
    need(type(allow) is dict and len(allow)<=128,"metadata-context-policy")
    for k,v in allow.items():
        need(type(k) is str and re.fullmatch(r"repository @@?[A-Za-z0-9_.+\-]+",k) and
             type(v) is list and v and all(type(x) is int and x in (6,7,8,9,10,12) for x in v) and
             len(v)==len(set(v)),"metadata-context-policy")
    i=0;events=0;meta=collections.Counter()
    schema={1:(2,False),2:(2,False)}|{n:(2,False) for n in range(3,15)}
    while i<len(raw):
        events+=1
        need(events<=MAX_EVENTS,"event-cap")
        n,i=varint(raw,i)
        need(0<n<=MAX_FRAME and i+n<=len(raw),"event-frame")
        frame=fields(raw[i:i+n],schema);i+=n
        kinds=set(frame)&set(range(3,15));need(len(kinds)==1,"event-oneof")
        k=next(iter(kinds))
        if k==3:raise Hold("post-close-repository-execute-event")
        if k in (4,5):raise Hold("post-close-download-event")
        if k in (11,13,14):raise Hold("post-close-material-mutation-event")
        context=text_field(frame,2,4096)
        if 1 in frame:utf(frame[1],4096)
        need(context in allow and k in allow[context],"unexpected-metadata-event")
        meta[k]+=1
    need(i==len(raw),"event-trailing")
    # Empty actual log is valid only if same-run explicit flag, exact file
    # present, complete command RC0/log flush and owned release are verified
    # by the outer actor receipt. The parser does not assert those facts.
    return {"status":"GO-no-logged-repository-command-only","eventCount":events,
            "metadataEventCountsByProtoField":dict(sorted(meta.items())),
            "actualLoggedRepositoryExecuteRequests":0,
            "actualLoggedDownloadOrMaterialMutationRequests":0,
            "actualNoTotalProcessStartOrCompilerStartClaim":True,
            "actualCompleteSameRunLogAndOwnedReleaseRequiredSeparately":True}

def main():
    a=argparse.ArgumentParser()
    a.add_argument("log",type=Path)
    a.add_argument("policy",type=Path)
    a.add_argument("--mode",choices=["host","no-command"],default="host")
    x=a.parse_args()
    try:
        b,bp=read_exact(x.log,CAP,allow_empty=x.mode=="no-command");j,jp=read_exact(x.policy,1024*1024)
        def unique(pairs):
            o={}
            for k,v in pairs:
                need(k not in o,"duplicate-json-key")
                o[k]=v
            return o
        p=json.loads(j.decode("utf-8"),object_pairs_hook=unique)
        r=parse_log(b,p) if x.mode=="host" else parse_no_command_log(b,p)
        r["actualLogPin"]=bp;r["actualPolicyPin"]=jp
        print(json.dumps(r,sort_keys=True,separators=(",",":")))
        return 0
    except Hold as e:
        print(json.dumps({"stage":"stock-host-config-workspace-log","status":"H","code":e.args[0]}))
        return 2
    except Exception:
        print('{"stage":"stock-host-config-workspace-log","status":"H","code":"unexpected-bounded-parse"}')
        return 2
if __name__=="__main__":raise SystemExit(main())
