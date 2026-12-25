#!/usr/bin/env python3
"""Apply the exact selected Arrow 20.0.0 WASIp1 source-only profile.

This transformation does not download, build, link or run any target material.
It preserves upstream source file license headers; the resulting derivatives
remain subject to the upstream Apache Arrow license and notice requirements.
"""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import os
import stat
import sys

LOCK = Path(__file__).resolve().with_name("profile.lock.json")
CHANGES_PIN = [2920,"fc17650c1c94504cc3b7fe21ba6727840b606f5b4f377998fdc0cd69c9e8353c"]
LICENSE_PINS = {
    "profile-LICENSE.txt": [111773,"36f65c663f1c9c910af64c73cb4302667d6513c3f0a617e42bd896d767ff4604","7d5de9e3bfeb7d25621faf43daabe2efd4ed25af"],
    "profile-NOTICE.txt": [3032,"b62ea242642d3a18f1e29b0c1fe082415a6943fe158ee22b48cff3762f354009","2089c6fb20358ccf5e3a58ea27a234555b923f6b"]
}

def pin(data):
    return [len(data), hashlib.sha256(data).hexdigest(),
            hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()]

def require(ok, message):
    if not ok:
        raise ValueError(message)

def rel(name):
    require(isinstance(name, str) and name and not name.startswith("/") and
            "\\" not in name and all(x not in ("", ".", "..") for x in name.split("/")),
            "unsafe profile role path")
    return PurePosixPath(name)

def apply_bytes(body, row):
    require(pin(body) == row["old"], "old source SHA/Git mismatch: " + row["path"])
    old_header = body[:body.find(b"\n\n")] if b"\n\n" in body else b""
    for op in row["operations"]:
        offset, size = op["offset"], op["oldSize"]
        require(isinstance(offset, int) and isinstance(size, int) and
                0 <= offset <= len(body) and 0 <= size <= len(body)-offset,
                "out-of-bounds exact patch span")
        segment = body[offset:offset+size]
        require(hashlib.sha256(segment).hexdigest() == op["oldSHA256"],
                "old span digest mismatch: " + row["path"])
        body = body[:offset] + op["replacement"].encode("utf-8") + body[offset+size:]
    require(pin(body) == row["new"], "new source SHA/Git mismatch: " + row["path"])
    if old_header:
        require(body.startswith(old_header), "upstream opening header changed")
    return body

def stamp(s):
    return (s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)

def read_bound(path, cap):
    require(path.resolve(strict=True)==path and not path.is_symlink(),"redirected input")
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
    try:
        before=os.fstat(fd); st=stamp(before)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink==1 and
                0<=before.st_size<=cap and st==stamp(os.lstat(path)),"invalid bounded regular input")
        data=bytearray()
        while len(data)<before.st_size:
            x=os.read(fd,min(65536,before.st_size-len(data)))
            require(bool(x),"short regular input")
            data.extend(x)
        require(os.read(fd,1)==b"" and stamp(os.fstat(fd))==st==stamp(os.lstat(path)),
                "input changed while reading")
        return bytes(data)
    finally:
        os.close(fd)

def put_at(root_fd, name, body):
    q=rel(name).parts
    d=os.dup(root_fd)
    D=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW
    try:
        for part in q[:-1]:
            try:
                os.mkdir(part,0o700,dir_fd=d)
            except FileExistsError:
                pass
            new=os.open(part,D,dir_fd=d)
            s=os.fstat(new)
            require(stat.S_ISDIR(s.st_mode) and (s.st_mode&0o777)==0o700 and
                    stamp(s)==stamp(os.stat(part,dir_fd=d,follow_symlinks=False)),
                    "redirected output directory")
            os.close(d);d=new
        fd=os.open(q[-1],os.O_RDWR|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600,dir_fd=d)
        try:
            v=memoryview(body)
            while v:
                n=os.write(fd,v)
                require(n>0,"short profile output")
                v=v[n:]
            os.fsync(fd)
            s=os.fstat(fd);st=stamp(s)
            require(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and
                    (s.st_mode&0o777)==0o600 and s.st_size==len(body),"profile output metadata")
            require(os.pread(fd,len(body)+1,0)==body and
                    st==stamp(os.fstat(fd))==stamp(os.stat(q[-1],dir_fd=d,follow_symlinks=False)),
                    "sameFD profile output mismatch")
        finally:
            os.close(fd)
    finally:
        os.close(d)

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", required=True, help="verified exact Arrow 20.0.0 source root")
    p.add_argument("--out", required=True, help="new profile overlay directory")
    a=p.parse_args(argv)
    try:
        source=Path(a.source).resolve(strict=True)
        out=Path(a.out)
        out=out.parent.resolve(strict=True)/out.name
        require(source.is_dir() and not out.exists() and not out.is_symlink(),"fresh output required")
        lock=json.loads(read_bound(LOCK,128*1024).decode("utf-8"))
        rows=lock["roles"]
        require(lock["schema"]=="lx.arrow20.wasip1-source-profile/v1" and len(rows)==8 and
                len({r["path"] for r in rows})==8 and sum(len(r["operations"]) for r in rows)==34,
                "unexpected locked profile scope")
        attribution={}
        for name, expected in LICENSE_PINS.items():
            text=read_bound(LOCK.with_name(name),expected[0])
            require(pin(text)==expected,"upstream license/notice pin mismatch")
            attribution[name]=text
        changes=read_bound(LOCK.with_name("PROFILE_CHANGES.md"),CHANGES_PIN[0])
        require(pin(changes)[:2]==CHANGES_PIN,"change description pin mismatch")
        attribution["PROFILE_CHANGES.md"]=changes
        transformed={}
        for row in rows:
            name=row["input"]
            if name.startswith("source/"):
                path=source.joinpath(*rel(name[len("source/"):]).parts)
                require(path.resolve(strict=True)==path and path.is_file() and not path.is_symlink(),
                        "nonregular source role")
                old=read_bound(path,row["old"][0])
            else:
                require(name in transformed,"missing prerequisite profile role")
                old=transformed[name]
            transformed[row["path"]]=apply_bytes(old,row)
        os.umask(0o077)
        out.mkdir(mode=0o700)
        root_fd=os.open(out,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
        try:
            rid=os.fstat(root_fd)
            require((rid.st_mode&0o777)==0o700 and
                    stamp(rid)==stamp(os.lstat(out)),"profile root identity")
            for name, body in transformed.items():
                put_at(root_fd,name,body)
            for name, body in attribution.items():
                put_at(root_fd,name,body)
            receipt={"GO":True,"roles":[[name,pin(body)] for name,body in transformed.items()],
                     "source_only":True,"upstream_license_and_notice":LICENSE_PINS,
                     "native":False,"link":False,"guest":False}
            put_at(root_fd,"profile-receipt.json",(json.dumps(receipt,indent=2)+"\n").encode("utf-8"))
            os.fsync(root_fd)
            require(stamp(os.fstat(root_fd))==stamp(os.lstat(out)) and
                    set(os.listdir(root_fd))=={"integrated","ordinary","profile-LICENSE.txt",
                                              "profile-NOTICE.txt","PROFILE_CHANGES.md","profile-receipt.json"},
                    "profile output namespace mismatch")
        finally:
            os.close(root_fd)
        print(json.dumps({"GO":True,"roles":len(transformed),"spans":34,"source_only":True}))
        return 0
    except (OSError,ValueError,KeyError) as exc:
        print("HOLD: "+str(exc),file=sys.stderr)
        return 2

if __name__=="__main__":
    raise SystemExit(main())
