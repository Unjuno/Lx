#!/usr/bin/env python3
"""Offline comparison of a captured WASIp1 LZ4 path-patched Cargo unit graph.

This verifier never starts Cargo, a compiler, a build script, or staged
source. It verifies the exact two diagnostic lock pins and their sole
package-origin change, then normalizes only the three measured derivative
units to the existing *stock comparison* roles in memory. The supplied
graph and locks are not changed.
"""
import argparse
import copy
import hashlib
import json
import os
import posixpath
import re
import stat
import sys
import tomllib
import types
import urllib.parse

HERE=os.path.dirname(os.path.abspath(__file__))
STOCK_CODE=[20030,"947f8d0aabbc3a88cc278037b2f1f267be18984d1977053bdd73706aa2edd7d5"]
STOCK_MANIFEST=[45220,"f46e077ffdcde2a46ea394be12ef52ef633d654dbfd230730b87614c5fcd829a"]
PROFILE_MANIFEST=[44881,"b2568cf2f2d64e712abef0710e74c0b6415a24386db4233ea4f7e690a50025ac"]
REGISTRY="registry+https://github.com/rust-lang/crates.io-index"
LZ4_NAME="lz4-sys"
LZ4_VERSION="1.11.1+lz4-1.10.0"
REGISTRY_DIR="index.crates.io-1949cf8c6b5b557f"
EXPECTED_ROLES={
    ("lz4_sys",("lib",),("lib",),"src/lib.rs","wasm32-wasip1","build"),
    ("build-script-build",("custom-build",),("bin",),"build.rs",None,"build"),
    ("build-script-build",("custom-build",),("bin",),"build.rs","wasm32-wasip1","run-custom-build"),
}

class Hold(ValueError):pass
def need(ok,msg):
    if not ok:raise Hold(msg)
def pin(b):
    return [len(b),hashlib.sha256(b).hexdigest()]
def absolute(path):
    need(isinstance(path,str) and path.startswith("/") and path==posixpath.normpath(path)
         and path!="/" and "\\" not in path and "\0" not in path and "//" not in path,
         "absolute canonical path required")
    return path
def stamp(s):
    return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def dopen(path):
    path=absolute(path) if path!="/" else path
    flags=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC
    d=os.open("/",flags)
    try:
        for n in path[1:].split("/") if path!="/" else ():
            q=os.open(n,flags,dir_fd=d);os.close(d);d=q
        need(os.path.realpath(path)==path and stamp(os.fstat(d))==stamp(os.lstat(path)),"parent directory identity")
        return d
    except BaseException:os.close(d);raise
def read_exact(path,cap):
    parent,name=os.path.split(absolute(path));d=dopen(parent)
    try:
        ps=stamp(os.fstat(d));f=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC,dir_fd=d)
        try:
            s=os.fstat(f);old=stamp(s);need(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and 0<s.st_size<=cap
                and old==stamp(os.stat(name,dir_fd=d,follow_symlinks=False)),"unsafe regular input")
            b=bytearray()
            while len(b)<s.st_size:
                p=os.read(f,min(65536,s.st_size-len(b)));need(p,"short input");b.extend(p)
            need(not os.read(f,1) and old==stamp(os.fstat(f))==stamp(os.stat(name,dir_fd=d,follow_symlinks=False)),"input changed")
        finally:os.close(f)
        need(ps==stamp(os.fstat(d))==stamp(os.lstat(parent)),"input parent changed")
        return bytes(b)
    finally:os.close(d)
def pinned_sibling(name,expected):
    body=read_exact(HERE+"/"+name,1_000_000);need(pin(body)==expected,"fixed sibling input pin")
    return body
def load_stock():
    code=pinned_sibling("verify-target-preflight.py",STOCK_CODE)
    # Execute only the exact repository-local, independently tested stock
    # verifier definitions; __name__ is not __main__. No caller code is loaded.
    mod=types.ModuleType("polars_stock_preflight")
    mod.__file__=HERE+"/verify-target-preflight.py"
    exec(compile(code,mod.__file__,"exec"),mod.__dict__)
    return mod

def unique_json(raw):
    def pairs(items):
        out={}
        for k,v in items:
            need(k not in out,"duplicate JSON key");out[k]=v
        return out
    return json.loads(raw,object_pairs_hook=pairs)

def lock_identity(raw):
    doc=tomllib.loads(raw.decode("utf8"));packages=doc["package"]
    need(isinstance(packages,list) and len(packages)<=1000,"lock package cap")
    table={(p["name"],p["version"],p.get("source","")):p for p in packages}
    need(len(table)==len(packages),"duplicate lock identity")
    return doc,table

def check_lock_change(stock_raw,patched_raw,profile):
    ev=profile["profileEvidence"]
    need(pin(stock_raw)==ev["stockCandidateLock"] and pin(patched_raw)==ev["patchedCandidateLock"],"exact diagnostic lock pins")
    old,ot=lock_identity(stock_raw);new,nt=lock_identity(patched_raw)
    ok=(LZ4_NAME,LZ4_VERSION,REGISTRY);nk=(LZ4_NAME,LZ4_VERSION,"")
    need(len(ot)==len(nt)==440 and set(ot)-set(nt)=={ok} and set(nt)-set(ot)=={nk},"one package identity change")
    need(all(ot[k]==nt[k] for k in set(ot)&set(nt)),"other package record changed")
    need({k:v for k,v in old.items() if k!="package"}=={k:v for k,v in new.items() if k!="package"},"other lock information changed")
    need(ot[ok].get("checksum")==profile["package"]["archive"]["sha256"]
         and {k:v for k,v in ot[ok].items() if k not in ("source","checksum")}==nt[nk]
         and "source" not in nt[nk] and "checksum" not in nt[nk],"LZ4 exact registry-to-local change")
    return {"packages":440,"unchanged":439,"changed":1}

def relpath(path,root):
    need(isinstance(path,str) and path.startswith(root+"/") and posixpath.normpath(path)==path,"source outside derivative root")
    rel=path[len(root)+1:];need(rel and all(x not in ("",".","..") for x in rel.split("/")),"unsafe source role")
    return rel

def comparison_graph(raw,workspace,cargo_home,derivative):
    workspace,cargo_home,derivative=map(absolute,(workspace,cargo_home,derivative))
    need(len({workspace,cargo_home,derivative})==3 and not derivative.startswith(workspace+"/")
         and not derivative.startswith(cargo_home+"/registry/src/"),"derivative must be a distinct caller root")
    actual=unique_json(raw)
    need(actual.get("version")==1 and isinstance(actual.get("units"),list)
         and len(actual["units"])==248 and len(actual.get("roots",[]))==1,"unit graph shape")
    compare=copy.deepcopy(actual);observed=[]
    for idx,(u,c) in enumerate(zip(actual["units"],compare["units"])):
        package=re.fullmatch(r"([A-Za-z0-9_-]+) ([^ ]+) \((.*)\)",u["pkg_id"])
        need(package is not None,"unit package identity")
        n,v,origin=package.groups()
        if n!=LZ4_NAME:continue
        need(v==LZ4_VERSION and origin.startswith("path+file://"),"actual LZ4 unit is not the derivative")
        uri=urllib.parse.urlsplit(origin.removeprefix("path+"))
        need(uri.scheme=="file" and not uri.netloc and not uri.query and not uri.fragment
             and urllib.parse.unquote(uri.path)==derivative,"unexpected LZ4 derivative source root")
        t=u["target"];rel=relpath(t["src_path"],derivative)
        role=(t["name"],tuple(t["kind"]),tuple(t["crate_types"]),rel,u["platform"],u["mode"])
        need(role in EXPECTED_ROLES and role not in observed,"unexpected or duplicate derivative unit role")
        observed.append(role)
        # Comparison only: transform the two identity fields, preserving every
        # actual feature, profile, dependency index, target and other unit.
        c["pkg_id"]=n+" "+v+" ("+REGISTRY+")"
        c["target"]["src_path"]=cargo_home+"/registry/src/"+REGISTRY_DIR+"/"+n+"-"+v+"/"+rel
    need(len(observed)==3 and set(observed)==EXPECTED_ROLES,"three exact LZ4 derivative roles required")
    return compare,observed

def verify(raw,stock_raw,patched_raw,workspace,cargo_home,derivative,stock,manifest,profile):
    need(len(raw)<=2_000_000,"unit graph size cap")
    changes=check_lock_change(stock_raw,patched_raw,profile)
    compare,roles=comparison_graph(raw,workspace,cargo_home,derivative)
    compare_bytes=stock.canonical(compare)
    stock_result=stock.verify_graph(compare_bytes,stock_raw,workspace,cargo_home,manifest)
    need(stock_result["status"]=="GO" and stock_result["units"]==248 and stock_result["edges"]==582
         and stock_result["registry_packages"]==134,"stock comparison semantic identity")
    # Actual patched graph scope differs only by the separately verified
    # three source origins; never report the normalized fixture as a stock run.
    return {"status":"GO","actual_input_graph_pin":pin(raw),"stock_comparison_semantic_pin":stock_result["unit_graph_semantic_pin"],
            "actual_units":248,"actual_edges":582,"actual_registry_packages":133,
            "actual_git_packages":stock_result["git_packages"],"actual_workspace_packages":stock_result["local_packages"],
            "actual_derivative_packages":1,"actual_unused_candidate_registry":stock_result["unused_candidate_registry"]+1,
            "normalized_derivative_units":3,"lock_change":changes,"published_lock_modified_by_verifier":False,
            "comparison_in_memory_only":True,"cargo_or_compiler_execution":False,
            "build_scripts_executed":False,"strict_link_verified":False,"runtime_verified":False}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--graph",required=True,help="absolute captured patched graph path or '-'")
    p.add_argument("--stock-lock",required=True,help="exact previous private diagnostic lock")
    p.add_argument("--patched-lock",required=True,help="exact patched private diagnostic lock")
    p.add_argument("--published-lock",help="optional exact original published lock")
    p.add_argument("--workspace",required=True)
    p.add_argument("--cargo-home",required=True)
    p.add_argument("--derivative",required=True)
    a=p.parse_args(argv)
    try:
        stock=load_stock();manifest=unique_json(pinned_sibling("target-preflight.json",STOCK_MANIFEST))
        profile=unique_json(pinned_sibling("lz4-wasip1-profile.json",PROFILE_MANIFEST))
        raw=sys.stdin.buffer.read(2_000_001) if a.graph=="-" else read_exact(a.graph,2_000_000)
        result=verify(raw,read_exact(a.stock_lock,1_000_000),read_exact(a.patched_lock,1_000_000),
                      a.workspace,a.cargo_home,a.derivative,stock,manifest,profile)
        if a.published_lock:
            need(pin(read_exact(a.published_lock,1_000_000))==profile["profileEvidence"]["publishedLockUnchanged"],"published lock pin")
        result["published_lock_checked"]=bool(a.published_lock)
        print(json.dumps(result,sort_keys=True,separators=(",",":")))
        return 0
    except (OSError,ValueError,KeyError,TypeError,IndexError,UnicodeError,tomllib.TOMLDecodeError) as e:
        print("HOLD: "+str(e),file=sys.stderr);return 1

if __name__=="__main__":
    raise SystemExit(main())
