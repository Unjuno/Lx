#!/usr/bin/env python3
"""Recreate selected exact PySCF/libcint private source prerequisites, source-only."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys

HERE = Path(__file__).resolve().parent
LOCK_PIN = [31931,"b07ce175a9796a9832e673d944c853f9c74e1808df86316d4be38e44cbedbf84"]
D = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
F = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
MAX_INPUT = 4 * 1024 * 1024

class Hold(ValueError):
    pass

def need(ok, msg):
    if not ok:
        raise Hold(msg)

def pin(b):
    return [len(b), hashlib.sha256(b).hexdigest()]

def git_blob(b):
    return hashlib.sha1(("blob " + str(len(b)) + "\0").encode() + b).hexdigest()

def good_pin(p):
    return (isinstance(p, list) and len(p) == 2 and isinstance(p[0], int) and
            0 <= p[0] <= MAX_INPUT and isinstance(p[1], str) and
            re.fullmatch(r"[0-9a-f]{64}", p[1]) is not None)

def checked(b, identity):
    need(len(identity) == 2 and good_pin(identity[0]) and
         re.fullmatch(r"[0-9a-f]{40}", identity[1]) is not None and
         pin(b) == identity[0] and git_blob(b) == identity[1], "exact SHA/Git input identity")

def safe(name):
    p = PurePosixPath(name)
    need(not p.is_absolute() and p.parts and str(p) == name and
         all(re.fullmatch(r"[A-Za-z0-9_.+-]+", x) and x not in (".", "..") for x in p.parts),
         "unsafe relative role")
    return p.parts

def stamp(q):
    return (q.st_dev,q.st_ino,q.st_mode,q.st_uid,q.st_gid,q.st_nlink,q.st_size,q.st_mtime_ns,q.st_ctime_ns)

def open_root(path):
    p = Path(path).absolute()
    need(p.resolve() == p, "canonical source directory required")
    fd = os.open(p, D)
    try:
        ss = os.fstat(fd)
        tag = stamp(ss)
        need(stat.S_ISDIR(ss.st_mode) and tag == stamp(os.stat(p, follow_symlinks=False)), "source root identity")
        return p, fd, tag
    except BaseException:
        os.close(fd)
        raise

def root_gate(p, fd, tag):
    need(p.resolve() == p and stamp(os.fstat(fd)) == tag == stamp(os.stat(p, follow_symlinks=False)),
         "source root changed")

def read_exact(root_fd, key, expected):
    need(good_pin(expected), "exact expected size and SHA")
    parts = safe(key)
    chain = []
    fd = os.dup(root_fd)
    try:
        for part in parts[:-1]:
            child = os.open(part, D, dir_fd=fd)
            try:
                q = os.fstat(child)
                tag = stamp(q)
                need(stat.S_ISDIR(q.st_mode) and tag == stamp(os.stat(part, dir_fd=fd, follow_symlinks=False)),
                     "source directory identity")
            except BaseException:
                os.close(child)
                raise
            chain.append((fd, part, tag))
            fd = child
        leaf = parts[-1]
        f = os.open(leaf, F, dir_fd=fd)
        try:
            q = os.fstat(f)
            tag = stamp(q)
            need(stat.S_ISREG(q.st_mode) and q.st_size == expected[0] and
                 tag == stamp(os.stat(leaf, dir_fd=fd, follow_symlinks=False)), "exact source size/identity")
            with os.fdopen(os.dup(f), "rb") as stream:
                b = stream.read(expected[0] + 1)
                need(stream.read(1) == b"", "unexpected source trailing bytes")
            need(pin(b) == expected and tag == stamp(os.fstat(f)) ==
                 stamp(os.stat(leaf, dir_fd=fd, follow_symlinks=False)), "exact current selected source")
        finally:
            os.close(f)
        for parent_fd, n, tag in chain:
            need(tag == stamp(os.stat(n, dir_fd=parent_fd, follow_symlinks=False)), "source parent changed")
        return b
    finally:
        os.close(fd)
        for p, _, _ in reversed(chain):
            os.close(p)

def apply_one(old, row):
    """Exact byte-offset transformation with complete inverse, never execute input."""
    checked(old, row["old"])
    ops = row["operations"]
    need(ops and all(isinstance(x["offset"], int) and isinstance(x["oldBytes"], int) and
                     x["oldBytes"] >= 0 and re.fullmatch(r"[0-9a-f]{64}", x["oldSHA256"])
                     for x in ops), "exact operation syntax")
    current = old
    inverse = []
    for o in ops:
        start, end = o["offset"], o["offset"] + o["oldBytes"]
        need(0 <= start <= end <= len(current), "bounded current intermediate byte operation")
        old_segment = current[start:end]
        new_segment = o["replacement"].encode("utf-8")
        need(hashlib.sha256(old_segment).hexdigest() == o["oldSHA256"], "current source span SHA mismatch")
        current = current[:start] + new_segment + current[end:]
        inverse.append([start,start+len(new_segment),new_segment,old_segment])
    new = current
    checked(new, row["new"])
    back = new
    for a,b,n,v in reversed(inverse):
        need(back[a:b] == n, "exact inverse span")
        back=back[:a]+v+back[b:]
    need(back == old, "exact whole source inverse")
    if row.get("apacheOpeningHeader"):
        first = min(x["offset"] for x in ops)
        prefix = old[:first]
        need(b"Apache License, Version 2.0" in prefix and b"Copyright" in prefix and
             new[:first] == prefix, "preserve exact upstream Apache opening header")
    return new

def load_lock():
    p, fd, tag = open_root(HERE)
    try:
        data = read_exact(fd, "profile-lock.json", LOCK_PIN)
        root_gate(p, fd, tag)
    finally:
        os.close(fd)
    x = json.loads(data)
    validate(x)
    return x

def validate(x):
    need(x["schema"] == "lx.pyscf280.ordinary-h2-private-prerequisite-render/v2-draft", "profile schema")
    rows=x["roles"]
    need(len(rows)==11 and sum(len(r["operations"]) for r in rows)==43 and
         sum(r["kind"]=="stock-derivative" for r in rows)==8 and
         sum(r["kind"]=="historical-generated-header" for r in rows)==3,"exact 11-role/43-span profile")
    need(len({(r["sourceGroup"],r["source"]) for r in rows}) == 11 and
         len({r["privatePrerequisite"] for r in rows}) == 11, "distinct selected roots and outputs")
    need(len(x["licenses"])==3 and len(x["remainingPrivateSourcePrerequisites"])==6,
         "exact three notice roles and six remaining private inputs")
    for r in rows:
        safe(r["source"]); safe(r["privatePrerequisite"])
        need(r["sourceGroup"] in ("pyscf","libcint"), "explicit upstream group")
        need(good_pin(r["old"][0]) and good_pin(r["new"][0]), "exact source pins")
        if "control" in r:
            safe(r["control"]["path"])
            need(good_pin(r["control"]["pin"]), "exact CMake source control")
    for n in x["licenses"]:
        safe(n["source"]);safe(n["output"])
        need(n["sourceGroup"] in ("pyscf","libcint") and good_pin(n["pin"]), "exact license source")
    for name in x["remainingPrivateSourcePrerequisites"]:
        safe(name)
    return True

def put_tree(destination,bodies):
    out=Path(destination).absolute()
    parent=out.parent
    need(parent.is_dir() and parent.resolve()==parent and not os.path.lexists(out),
         "new private output directory required")
    pd=os.open(parent,D)
    try:
        need(stamp(os.fstat(pd))==stamp(os.stat(parent,follow_symlinks=False)), "output parent identity")
        os.mkdir(out.name,0o700,dir_fd=pd)
        root=os.open(out.name,D,dir_fd=pd)
        try:
            for name,b in sorted(bodies.items()):
                parts=safe(name);fd=os.dup(root)
                try:
                    for n in parts[:-1]:
                        try:os.mkdir(n,0o700,dir_fd=fd)
                        except FileExistsError:pass
                        child=os.open(n,D,dir_fd=fd);os.close(fd);fd=child
                    f=os.open(parts[-1],os.O_RDWR|os.O_CREAT|os.O_EXCL|getattr(os,"O_NOFOLLOW",0),0o600,dir_fd=fd)
                    try:
                        v=memoryview(b)
                        while v:
                            k=os.write(f,v);need(k>0,"exact private write");v=v[k:]
                        os.fsync(f)
                        q=stamp(os.fstat(f))
                        need(os.pread(f,len(b)+1,0)==b and q==stamp(os.stat(parts[-1],dir_fd=fd,follow_symlinks=False)),
                             "exact generated source readback")
                    finally:os.close(f)
                finally:os.close(fd)
        finally:os.close(root)
    finally:os.close(pd)
    return out

def render(args,lock):
    roots={}
    try:
        roots["pyscf"]=open_root(args.pyscf_root)
        roots["libcint"]=open_root(args.libcint_root)
        bodies={};records=[];controls=set()
        for row in lock["roles"]:
            root,fd,tag=roots[row["sourceGroup"]]
            if "control" in row:
                c=row["control"];key=(row["sourceGroup"],c["path"])
                if key not in controls:
                    cb=read_exact(fd,c["path"],c["pin"]);checked(cb,[c["pin"],c["git"]]);controls.add(key)
            old=read_exact(fd,row["source"],row["old"][0])
            new=apply_one(old,row)
            name=row["privatePrerequisite"];need(name not in bodies,"duplicate private prerequisite")
            bodies[name]=new
            records.append({"source":row["source"],"sourceGroup":row["sourceGroup"],"privatePrerequisite":name,
                            "old":row["old"],"new":row["new"],"kind":row["kind"],"operations":len(row["operations"])})
        for role in lock["licenses"]:
            _,fd,_=roots[role["sourceGroup"]];b=read_exact(fd,role["source"],role["pin"])
            checked(b,[role["pin"],role["git"]]);need(role["output"] not in bodies,"duplicate notice")
            bodies[role["output"]]=b
        for p,fd,tag in roots.values():root_gate(p,fd,tag)
        report={"status":"EXACT_SELECTED_SOURCE_RECONSTRUCTION","roles":records,"count":11,
                "remainingPrivateSourcePrerequisites":lock["remainingPrivateSourcePrerequisites"],
                "externalPrerequisites":lock["externalPrerequisites"],"scientificRuntime":"NOT_RUN","linked":False,
                "distributionReview":"NOT_ESTABLISHED","freshConfigure":False}
        bodies["profile-record.json"]=(json.dumps(report,indent=2)+"\n").encode()
        changes="# Selected PySCF/libcint source reconstruction changes\n\n"
        changes+="The following exact source derivatives or historical generated headers are changed for the finite ordinary H2 WASIp1 candidate. They are not stock full-feature source files. Upstream opening copyright/license headers are preserved where present. This private exact-byte reconstruction is not a redistribution clearance. Before distributing modified files, retain required prominent modification notices, applicable upstream LICENSE/NOTICE and other dependency obligations.\n\n"
        for r in records:changes+="- "+r["sourceGroup"]+"/"+r["source"]+" -> "+r["privatePrerequisite"]+" ("+r["kind"]+", "+str(r["operations"])+" checked operations).\n"
        bodies["CHANGES.md"]=changes.encode()
        put_tree(args.output,bodies)
        return report
    finally:
        for _,fd,_ in roots.values():os.close(fd)

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    s=p.add_subparsers(dest="command",required=True)
    s.add_parser("plan")
    r=s.add_parser("render")
    r.add_argument("--pyscf-root",required=True)
    r.add_argument("--libcint-root",required=True)
    r.add_argument("--output",required=True)
    a=p.parse_args(argv)
    try:
        lock=load_lock()
        if a.command=="plan":
            report={"status":"PLAN_ONLY","roles":11,"operations":43,
                    "remainingPrivateSourcePrerequisites":lock["remainingPrivateSourcePrerequisites"],
                    "externalPrerequisites":lock["externalPrerequisites"],"scientificRuntime":"NOT_RUN","linked":False}
        else:report=render(a,lock)
        print(json.dumps(report,indent=2))
        return 0
    except (Hold,OSError,ValueError,KeyError,UnicodeError) as e:
        print(json.dumps({"status":"HOLD","reason":str(e),"scientificRuntime":"NOT_RUN","linked":False}),file=sys.stderr)
        return 2
if __name__=="__main__":
    sys.exit(main())
