#!/usr/bin/env python3
"""Verify exact source-only fixed-profile overlay membership and direct import edges.

No module execution, WASM, external fetch, Site operation or deployment. Metadata-only
external roles are not byte-reverified and do not establish transitive dependency closure.
"""
import argparse
import hashlib
import json
import os
import posixpath
import re
import stat
from pathlib import PurePosixPath

MAX_MANIFEST=131072
MAX_FILE=524288
MAX_TOTAL=2097152
HEX=re.compile(r"^[0-9a-f]{64}$")
ROLE=re.compile(r"^[a-z][a-z0-9_-]{0,63}$")
D=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW
F=os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK
def need(ok,reason):
    if not ok:raise ValueError(reason)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def pin(raw):return [len(raw),sha(raw)]
def stamp(s):return [str(x) for x in (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)]
def unique(pairs):
    r={}
    for k,v in pairs:
        need(k not in r,"duplicate JSON key")
        r[k]=v
    return r
def relative(path):
    need(type(path) is str and 0<len(path)<=512 and path.isascii() and not path.startswith("/") and "\\" not in path and ":" not in path and all(33<=ord(c)<127 for c in path),"unsafe relative path")
    need(all(c not in ("",".","..") for c in path.split("/")) and str(PurePosixPath(path))==path,"noncanonical relative path")
    return path
def role(x):
    need(type(x) is str and ROLE.fullmatch(x) is not None,"invalid role");return x
def exact_pin(x):
    need(type(x) is list and len(x)==2 and type(x[0]) is int and 0<=x[0]<=MAX_FILE and type(x[1]) is str and HEX.fullmatch(x[1]) is not None,"invalid source pin")
def safe_stamp(x):
    need(type(x) is list and len(x)==9 and all(type(v) is str and re.fullmatch(r"[0-9]+",v) for v in x),"invalid full9 stamp")
def open_base(base):
    need(type(base) is str and base.startswith("/") and base!="/" and posixpath.normpath(base)==base,"base path")
    ds=[os.open("/",D)];chain=[]
    try:
        for n in base[1:].split("/"):
            relative(n);p=ds[-1];q=os.open(n,D,dir_fd=p);ds.append(q);s=stamp(os.fstat(q));need(s==stamp(os.stat(n,dir_fd=p,follow_symlinks=False)),"ancestor identity")
            chain.append((p,n,q,s[:5]))
        return ds[-1],ds,chain
    except BaseException:
        for q in reversed(ds):os.close(q)
        raise
def gate(chain):
    for p,n,q,s in chain:
        need(stamp(os.fstat(q))[:5]==stamp(os.stat(n,dir_fd=p,follow_symlinks=False))[:5]==s,"ancestor changed")
def open_leaf(basefd,path,want_body,want_stamp,want_pin):
    parts=relative(path).split("/");fds=[];chain=[];d=basefd
    try:
        for n in parts[:-1]:
            q=os.open(n,D,dir_fd=d);fds.append(q);s=stamp(os.fstat(q));need(s==stamp(os.stat(n,dir_fd=d,follow_symlinks=False)),"source ancestor identity")
            chain.append((d,n,q,s[:5]));d=q
        n=parts[-1];f=os.open(n,F,dir_fd=d);fds.append(f)
        s=os.fstat(f);need(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_size==want_pin[0] and stamp(s)==want_stamp==stamp(os.stat(n,dir_fd=d,follow_symlinks=False)),"source identity/size")
        need(not (s.st_mode&0o022),"source group/other writable")
        raw=None
        if want_body:
            raw=os.pread(f,want_pin[0]+1,0);need(pin(raw)==want_pin,"source digest mismatch")
        need(stamp(os.fstat(f))==want_stamp==stamp(os.stat(n,dir_fd=d,follow_symlinks=False)),"source changed")
        gate(chain);return raw
    finally:
        for q in reversed(fds):os.close(q)
def import_edges(source):
    """Bounded accepted line grammar only, not a complete ECMAScript parser."""
    need(re.search(r"\bimport\s*\(",source) is None,"dynamic import not in bounded source profile")
    result=[]
    for line in source.splitlines():
        s=line.strip()
        if re.match(r"import\b",s):
            m=re.fullmatch(r"import\s+(?:(?:[^;]+?)\s+from\s+)?(['\"])([^'\"]+)\1\s*;?",s)
            need(m is not None,"unsupported import line grammar");result.append(m.group(2))
        elif re.match(r"export\s+(?:\{|\*)",s) and re.search(r"\bfrom\b",s):
            raise ValueError("re-export not in bounded source profile")
    need(len(result)==len(set(result)),"duplicate direct import")
    return result
def resolve_relative(path,spec):
    need(type(spec) is str and 0<len(spec)<=512 and spec.isascii() and (spec.startswith("./") or spec.startswith("../")) and "\\" not in spec and ":" not in spec and all(33<=ord(c)<127 for c in spec),"external or invalid import")
    return relative(posixpath.normpath(posixpath.join(posixpath.dirname(path),spec)))
def parse_manifest(raw,expected):
    need(type(raw) is bytes and 0<len(raw)<=MAX_MANIFEST and type(expected) is str and HEX.fullmatch(expected) and sha(raw)==expected,"manifest digest/size")
    m=json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=lambda x:(_ for _ in ()).throw(ValueError("nonfinite JSON")))
    need(type(m) is dict and set(m)=={"schema","activation","packId","resultId","roles"} and m["schema"]=="lx.fixed-profile-source-overlay/v1" and m["activation"] is False and m["packId"] is None and m["resultId"] is None,"source-only manifest identity")
    return m
def verify(base,raw,expected):
    m=parse_manifest(raw,expected);items=m["roles"];need(type(items) is list and 1<=len(items)<=64,"role bounds")
    roles={};physical={};logical=set();total=0
    for row in items:
        need(type(row) is dict and set(row)=={"role","source","logical","pin","stamp","verification","imports","literals"},"role shape")
        k=role(row["role"]);src=relative(row["source"]);log=relative(row["logical"]);exact_pin(row["pin"]);safe_stamp(row["stamp"])
        mode=row["verification"];need(mode in ("body","prior-metadata"),"verification mode")
        need(k not in roles and log not in logical,"duplicate role or logical path");logical.add(log);roles[k]=row
        identity=(row["pin"],row["stamp"],mode)
        if src in physical:need(physical[src]==identity,"inconsistent source alias")
        else:physical[src]=identity;total+=row["pin"][0]
        imp=row["imports"];lit=row["literals"];need(type(imp) is list and len(imp)<=24 and type(lit) is list and len(lit)<=16 and all(type(x) is str and 1<=len(x)<=1024 for x in lit) and len(lit)==len(set(lit)),"edge/literal bounds")
        if mode=="prior-metadata":need(not imp and not lit,"metadata-only role cannot assert imports or code literals")
    need(total<=MAX_TOTAL,"aggregate source cap")
    d,ds,chain=open_base(base)
    try:
        gate(chain);cache={}
        for src,(p,s,mode) in physical.items():
            cache[src]=open_leaf(d,src,mode=="body",s,p)
        reloc=set();edges=0;verified=[]
        for k,row in roles.items():
            if row["verification"]!="body":continue
            code=cache[row["source"]].decode("utf-8")
            need(all(code.count(x)==1 for x in row["literals"]),"required literal absent or duplicated")
            expected_edges=[];seen=set()
            for e in row["imports"]:
                need(type(e) is dict and set(e)=={"specifier","target","resolution"},"edge shape")
                spec=e["specifier"];target=role(e["target"]);need(target in roles and spec not in seen,"unknown/duplicate edge");seen.add(spec);expected_edges.append(spec);dst=roles[target]
                how=e["resolution"]
                if how=="logical":need(resolve_relative(row["logical"],spec)==dst["logical"],"logical import target mismatch")
                elif how=="physical-only":
                    need(resolve_relative(row["source"],spec)==dst["source"],"physical import target mismatch");reloc.add(k)
                else:raise ValueError("unknown edge resolution")
                edges+=1
            need(import_edges(code)==expected_edges,"direct import roster mismatch")
            verified.append(k)
        gate(chain)
        # Re-observe every source identity; do not reread any body.
        for src,(p,s,mode) in physical.items():open_leaf(d,src,False,s,p)
        gate(chain)
        return {"source_roles":len(roles),"unique_sources":len(physical),"body_sources":sum(v[2]=="body" for v in physical.values()),"prior_metadata_sources":sum(v[2]=="prior-metadata" for v in physical.values()),"direct_edges":edges,"source_bytes_declared":total,"body_roles":sorted(verified),"relocation_hold_roles":sorted(reloc),"activation":False,"deployment_ready":False,"full_dependency_closure":False,"scope":"source-only exact pins/direct import edges; no runtime or provider acceptance"}
    finally:
        for q in reversed(ds):os.close(q)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--base",required=True);p.add_argument("--manifest",required=True);p.add_argument("--manifest-sha256",required=True);a=p.parse_args()
    path=os.path.abspath(a.manifest);parent,name=posixpath.split(path);relative(name)
    d,ds,chain=open_base(parent)
    try:
        f=os.open(name,F,dir_fd=d)
        try:
            s=os.fstat(f);need(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_size<=MAX_MANIFEST and stamp(s)==stamp(os.stat(name,dir_fd=d,follow_symlinks=False)),"manifest file")
            raw=os.pread(f,s.st_size+1,0);need(stamp(s)==stamp(os.fstat(f))==stamp(os.stat(name,dir_fd=d,follow_symlinks=False)),"manifest changed");gate(chain)
        finally:os.close(f)
    finally:
        for q in reversed(ds):os.close(q)
    print(json.dumps(verify(a.base,raw,a.manifest_sha256),sort_keys=True,separators=(",",":")))
if __name__=="__main__":main()
