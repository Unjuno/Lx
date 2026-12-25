#!/usr/bin/env python3
"""Reproduce a bounded WASIp1-only LZ4 *source* profile, not a compiled library.

The crate is supplied by the caller. No download, Cargo, compiler, import of
staged code, or runtime action occurs. The complete original MIT notice is
retained in the derived crate. The vendored code's distribution terms remain
separate.
"""
import argparse
import hashlib
import io
import json
import os
import re
import stat
import tarfile
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
MAX_MANIFEST = 1_000_000
FIXED_MANIFEST = [44881,"b2568cf2f2d64e712abef0710e74c0b6415a24386db4233ea4f7e690a50025ac"]
MAX_COMPRESSED = 2_000_000
MAX_EXPANDED = 8_000_000
MAX_FILES = 1000
MAX_MEMBERS = 2000
MAX_FILE = 2_000_000
MAX_OUTPUT = 5_000_000
D = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
F = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC

def require(ok, message):
    if not ok:
        raise ValueError(message)

def pin(data):
    return [len(data), hashlib.sha256(data).hexdigest()]

def stamp(s):
    return (s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_gid,
            s.st_nlink, s.st_size, s.st_mtime_ns, s.st_ctime_ns)

def canonical_absolute(path):
    require(isinstance(path, str) and os.path.isabs(path)
            and path == os.path.normpath(path) and path != "/"
            and "//" not in path and "\0" not in path, "use canonical absolute path")
    return path

def dir_open(path):
    require(path == "/" or canonical_absolute(path), "invalid parent")
    fd = os.open("/", D)
    try:
        for part in path[1:].split("/") if path != "/" else ():
            require(part not in ("", ".", ".."), "unsafe component")
            nxt = os.open(part, D, dir_fd=fd)
            os.close(fd)
            fd = nxt
        return fd
    except BaseException:
        os.close(fd)
        raise

def parent_identity(fd, parent):
    a = os.fstat(fd)
    b = os.lstat(parent)
    require(stat.S_ISDIR(a.st_mode) and (a.st_dev,a.st_ino,a.st_mode) ==
            (b.st_dev,b.st_ino,b.st_mode), "named parent changed")

def read_exact(path, cap):
    path = canonical_absolute(path)
    parent, name = os.path.split(path)
    fd = dir_open(parent)
    try:
        parent_identity(fd,parent)
        leaf = os.open(name,F,dir_fd=fd)
        try:
            s = os.fstat(leaf)
            require(stat.S_ISREG(s.st_mode) and 0 < s.st_size <= cap
                    and stamp(s)==stamp(os.stat(name,dir_fd=fd,follow_symlinks=False)),
                    "unsafe input or size cap")
            # Read exactly the measured count; os.read may return a short read.
            buf=bytearray()
            while len(buf) < s.st_size:
                part=os.read(leaf,min(65536,s.st_size-len(buf)))
                require(bool(part),"short input")
                buf.extend(part)
            require(not os.read(leaf,1)
                    and stamp(os.fstat(leaf))==stamp(s)
                    and stamp(os.stat(name,dir_fd=fd,follow_symlinks=False))==stamp(s),
                    "input changed")
            parent_identity(fd,parent)
            return bytes(buf)
        finally:
            os.close(leaf)
    finally:
        os.close(fd)

def safe_rel(name):
    return (isinstance(name,str) and name and not name.startswith("/")
            and "\\" not in name and "\0" not in name
            and all(part not in ("",".","..") for part in name.split("/")))

def valid_pin(p):
    return (isinstance(p,list) and len(p)==2 and type(p[0]) is int
            and 0<=p[0]<=MAX_FILE and isinstance(p[1],str)
            and re.fullmatch(r"[0-9a-f]{64}",p[1]) is not None)

def manifest_check(m):
    require(m.get("schema")=="lx.polars130.lz4-wasip1-source-profile.v1"
            and m.get("target")=="wasm32-wasip1", "wrong profile")
    package=m["package"]; ar=package["archive"]
    require(package.get("name")=="lz4-sys" and package.get("version")=="1.11.1+lz4-1.10.0", "unexpected crate identity")
    require(type(ar["size"]) is int and 0<ar["size"]<=MAX_COMPRESSED
            and re.fullmatch(r"[0-9a-f]{64}",ar["sha256"]) is not None
            and safe_rel(ar["tarRoot"]) and "/" not in ar["tarRoot"],"archive pin")
    files=m["files"]; dirs=m["dirs"]; expected=m["expected"]
    require(isinstance(files,list) and 0<len(files)<=MAX_FILES
            and isinstance(dirs,list) and len(dirs)<=MAX_MEMBERS,"manifest roster cap")
    require(type(expected["files"]) is int and type(expected["dirs"]) is int
            and len(files)==expected["files"] and len(dirs)==expected["dirs"]
            and type(expected["oldBytes"]) is int and type(expected["newBytes"]) is int
            and 0<expected["oldBytes"]<=MAX_OUTPUT and 0<expected["newBytes"]<=MAX_OUTPUT,
            "manifest output cap")
    by={}
    for row in files:
        require(isinstance(row,list) and len(row)==4,"bad file row")
        rel,old,new,mode=row
        require(safe_rel(rel) and rel not in by and valid_pin(old) and valid_pin(new)
                and type(mode) is int and mode in (0o600,0o700),"bad file row details")
        by[rel]=(old,new,mode)
    require(all(safe_rel(d) for d in dirs) and len(set(dirs))==len(dirs)
            and not set(dirs)&set(by),"invalid directory roster")
    ancestors=set()
    for rel in set(by)|set(dirs):
        p=rel.split("/")
        ancestors.update("/".join(p[:i]) for i in range(1,len(p)))
    require(ancestors <= set(dirs),"incomplete directory roster")
    e=m["edit"]; lic=package["license"]
    require(e["path"]=="build.rs" and by[e["path"]][:2]==(e["oldPin"],e["newPin"])
            and lic["path"]=="LICENSE" and by["LICENSE"][:2]==(lic["pin"],lic["pin"]),
            "edit or notice identity")
    require(sum(x[0][0] for x in by.values())==expected["oldBytes"]
            and sum(x[1][0] for x in by.values())==expected["newBytes"]
            and [p for p,x in sorted(by.items()) if x[0]!=x[1]]==["build.rs"],
            "unexpected profile scope")
    return by,set(dirs)

def adapt_build_rs(old,e):
    require(pin(old)==e["oldPin"],"stock build.rs pin")
    lo,hi=e["oldOffset"];nlo,nhi=e["newOffset"]
    a=e["old"].encode("ascii");b=e["new"].encode("ascii")
    require(type(lo) is int and type(hi) is int and 0<=lo<hi<=len(old)
            and nlo==lo and nhi==lo+len(b) and old[lo:hi]==a
            and old.count(a)==1,"exact old span")
    require(a==b'        || target.starts_with("wasm32-wasi")\n'
            and b==b'        || (target.starts_with("wasm32-wasi") && target != "wasm32-wasip1")\n',
            "only exact WASIp1 condition permitted")
    out=old[:lo]+b+old[hi:]
    require(pin(out)==e["newPin"] and out[nlo:nhi]==b
            and out[:nlo]+a+out[nhi:]==old,"candidate pin or inverse")
    return out

def plan(archive,m):
    rows, dirs = manifest_check(m)
    ar=m["package"]["archive"]
    require(pin(archive)==[ar["size"],ar["sha256"]],"official archive pin mismatch")
    z=zlib.decompressobj(16+zlib.MAX_WBITS)
    raw=z.decompress(archive,MAX_EXPANDED+1)
    require(len(raw)<=MAX_EXPANDED and z.eof and not z.unconsumed_tail
            and not z.unused_data,"bounded single gzip archive")
    found={};seen=set()
    root=ar["tarRoot"]
    with tarfile.open(fileobj=io.BytesIO(raw),mode="r:") as tf:
        for member in tf:
            name=member.name
            require(safe_rel(name) and not member.issparse()
                    and name not in seen and len(seen)<MAX_MEMBERS,"unsafe/duplicate tar member")
            seen.add(name)
            mode=member.mode
            require(type(mode) is int and mode>=0 and (mode&~0o177777)==0
                    and (mode&0o7000)==0,"unsafe mode")
            if name==root:
                require(member.isdir() and not member.linkname and (mode&0o170000) in (0,0o040000),"logical root is not a safe directory")
                continue
            require(name.startswith(root+"/"),"wrong logical archive root")
            rel=name[len(root)+1:]
            require(safe_rel(rel),"unsafe relative member")
            if member.isdir():
                require(rel in dirs and not member.linkname and (mode&0o170000) in (0,0o040000),"unexpected directory")
                continue
            require(member.type in (tarfile.REGTYPE,tarfile.AREGTYPE)
                    and (mode&0o170000) in (0,0o100000) and not member.linkname
                    and rel in rows and rel not in found,"unexpected nonregular or unlisted member")
            old_pin,new_pin,wanted_mode=rows[rel]
            require(member.size==old_pin[0]<=MAX_FILE
                    and (0o700 if mode&0o111 else 0o600)==wanted_mode,"member size/mode")
            f=tf.extractfile(member)
            require(f is not None,"missing member payload")
            with f:
                old=f.read(member.size+1)
            require(pin(old)==old_pin,"stock file pin mismatch: "+rel)
            new=adapt_build_rs(old,m["edit"]) if rel=="build.rs" else old
            require(pin(new)==new_pin,"candidate file pin mismatch: "+rel)
            found[rel]=(new,wanted_mode)
    require(set(found)==set(rows) and len(found)==m["expected"]["files"]
            and sum(len(v[0]) for v in found.values())==m["expected"]["newBytes"],
            "incomplete profile")
    return found, dirs

def write_all(fd,data):
    view=memoryview(data)
    while view:
        n=os.write(fd,view)
        require(n>0,"short write")
        view=view[n:]

def fresh_stage(output,found,dirs,m):
    output=canonical_absolute(output)
    parent,name=os.path.split(output)
    pfd=dir_open(parent)
    root_fd=None
    cfd=None
    old_umask=os.umask(0o077)
    try:
        parent_identity(pfd,parent)
        os.mkdir(name,0o700,dir_fd=pfd)
        root_fd=os.open(name,D,dir_fd=pfd)
        sroot=os.fstat(root_fd)
        def anchored():
            parent_identity(pfd,parent)
            x=os.fstat(root_fd);y=os.stat(name,dir_fd=pfd,follow_symlinks=False)
            require((x.st_dev,x.st_ino,x.st_mode)==(y.st_dev,y.st_ino,y.st_mode)
                    ==(sroot.st_dev,sroot.st_ino,sroot.st_mode),"output root changed")
        os.mkdir("crate",0o700,dir_fd=root_fd)
        cfd=os.open("crate",D,dir_fd=root_fd)
        crate_id=stamp(os.fstat(cfd))[:5]
        def crate_anchor(exact=None):
            anchored()
            x=stamp(os.fstat(cfd));y=stamp(os.stat("crate",dir_fd=root_fd,follow_symlinks=False))
            require(x[:5]==y[:5]==crate_id and stat.S_ISDIR(x[2]) and stat.S_IMODE(x[2])==0o700,"named crate identity changed")
            if exact is not None:require(x==y==exact,"named crate metadata changed")
            return x
        crate_anchor()
        def at(rel):
            d=os.dup(cfd)
            try:
                for part in rel.split("/") if rel else ():
                    q=os.open(part,D,dir_fd=d);os.close(d);d=q
                return d
            except BaseException:
                os.close(d)
                raise
        def put(d,name,data,mode):
            fd=os.open(name,os.O_RDWR|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,mode,dir_fd=d)
            try:
                write_all(fd,data);os.fsync(fd)
                s=os.fstat(fd)
                require(stat.S_ISREG(s.st_mode) and stat.S_IMODE(s.st_mode)==mode
                        and s.st_nlink==1 and s.st_size==len(data),"output metadata")
                os.lseek(fd,0,os.SEEK_SET);read=bytearray()
                while len(read)<s.st_size:
                    chunk=os.read(fd,min(65536,s.st_size-len(read)))
                    require(bool(chunk),"short readback");read.extend(chunk)
                require(not os.read(fd,1) and pin(bytes(read))==pin(data)
                        and stamp(os.fstat(fd))==stamp(s)
                        and stamp(os.stat(name,dir_fd=d,follow_symlinks=False))==stamp(s),
                        "output readback")
                return stamp(s)
            finally:
                os.close(fd)
        for rel in sorted(dirs,key=lambda x:(x.count("/"),x)):
            par,leaf=os.path.split(rel);d=at(par)
            try:os.mkdir(leaf,0o700,dir_fd=d)
            finally:os.close(d)
        written={}
        for rel,(body,mode) in sorted(found.items()):
            par,leaf=os.path.split(rel);d=at(par)
            try:written[rel]=put(d,leaf,body,mode)
            finally:os.close(d)
        # Complete nofollow logical namespace and exact named directory
        # identity/stability. Keep the named crate FD through receipt/final gate.
        def snapshot():
            crate_stamp=crate_anchor()
            seen_files={};seen_dirs={}
            def walk(d,rel=""):
                stable=stamp(os.fstat(d))
                for n in sorted(os.listdir(d)):
                    r=rel+"/"+n if rel else n;s=os.stat(n,dir_fd=d,follow_symlinks=False)
                    if stat.S_ISDIR(s.st_mode):
                        require(stat.S_IMODE(s.st_mode)==0o700,"unsafe directory mode")
                        sv=stamp(s);q=os.open(n,D,dir_fd=d)
                        try:
                            require(stamp(os.fstat(q))==sv,"named directory identity changed")
                            walk(q,r)
                            require(stamp(os.fstat(q))==sv==stamp(os.stat(n,dir_fd=d,follow_symlinks=False)),
                                    "named directory metadata changed")
                        finally:os.close(q)
                        seen_dirs[r]=sv
                    else:
                        require(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and r in found
                                and stamp(s)==written[r] and s.st_size==len(found[r][0])
                                and stat.S_IMODE(s.st_mode)==found[r][1],"unexpected staged entry")
                        seen_files[r]=stamp(s)
                require(stamp(os.fstat(d))==stable,"directory changed during survey")
            walk(cfd)
            crate_anchor(crate_stamp)
            require(set(seen_files)==set(found) and set(seen_dirs)==set(dirs),"incomplete staged namespace")
            return crate_stamp,seen_files,seen_dirs
        baseline=snapshot()
        seen_files={p:[len(body),hashlib.sha256(body).hexdigest(),mode] for p,(body,mode) in found.items()}
        seen_dirs=set(baseline[2])
        anchored()
        require(set(os.listdir(root_fd))=={"crate"},"unexpected pre-receipt stage root")
        receipt={"schema":"lx.polars130.lz4-wasip1-source-profile-receipt.v1","sourcePlanCaptured":True,
                 "target":m["target"],"archive":[m["package"]["archive"]["size"],m["package"]["archive"]["sha256"]],
                 "changed":["build.rs"],"files":[[p,*v] for p,v in sorted(seen_files.items())],
                 "dirs":sorted(seen_dirs),"sourceBytes":m["expected"]["newBytes"],
                 "oldBuildRs":m["edit"]["oldPin"],"newBuildRs":m["edit"]["newPin"],
                 "sourceOnly":True,"cargo":False,"compile":False,"link":False,"guest":False}
        body=(json.dumps(receipt,sort_keys=True,separators=(",",":"))+"\n").encode("ascii")
        put(root_fd,"receipt.json",body,0o600)
        anchored()
        require(snapshot()==baseline,"named crate tree changed before final receipt gate")
        crate_anchor(baseline[0])
        require(set(os.listdir(root_fd))=={"crate","receipt.json"},"unexpected stage root contents")
        return receipt
    finally:
        if cfd is not None:os.close(cfd)
        if root_fd is not None:os.close(root_fd)
        os.close(pfd)
        os.umask(old_umask)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive",required=True,help="absolute path to exact official .crate")
    parser.add_argument("--output",required=True,help="absolute fresh private stage directory")
    args=parser.parse_args()
    try:
        raw_manifest=read_exact(HERE+"/lz4-wasip1-profile.json",MAX_MANIFEST)
        require(pin(raw_manifest)==FIXED_MANIFEST,"fixed manifest pin mismatch")
        m=json.loads(raw_manifest)
        manifest_check(m)
        body=read_exact(args.archive,MAX_COMPRESSED)
        found,dirs=plan(body,m)
        r=fresh_stage(args.output,found,dirs,m)
        print(json.dumps({"GO":True,"files":len(r["files"]),"dirs":len(r["dirs"]),
                          "sourceBytes":r["sourceBytes"],"changed":r["changed"],
                          "sourceOnly":True,"cargo":False,"compile":False,"link":False,"guest":False}))
    except (OSError,ValueError,KeyError,TypeError,tarfile.TarError,zlib.error) as e:
        parser.exit(1,"HOLD: "+str(e)+"; a created partial output, if any, is not a usable stage.\n")

if __name__=="__main__":
    main()
