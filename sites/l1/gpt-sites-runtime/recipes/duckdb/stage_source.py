#!/usr/bin/env python3
"""Materialize verified DuckDB 1.3.0 source candidates, not a target build."""
import argparse
import hashlib
import types
import io
import json
import os
from pathlib import Path
import stat
import tarfile
import zlib

HERE = Path(__file__).resolve().parent
def load_verifier():
    path = HERE / "verify_source.py"
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        s = os.fstat(fd)
        stamp = lambda x:(x.st_dev,x.st_ino,x.st_mode,x.st_nlink,x.st_size,x.st_mtime_ns,x.st_ctime_ns)
        if not stat.S_ISREG(s.st_mode) or s.st_nlink != 1 or s.st_size != 7329:
            raise ValueError("invalid verifier sibling")
        body = os.pread(fd,7330,0)
        if len(body)!=7329 or hashlib.sha256(body).hexdigest()!="9984a9b8da64fc7d3a23ff025470082ebb72a2437d41f410f01d3e8a2e860bfd" or stamp(s)!=stamp(os.fstat(fd)) or stamp(s)!=stamp(os.lstat(path)):
            raise ValueError("verifier sibling changed")
    finally:
        os.close(fd)
    m=types.ModuleType("duck_verify")
    m.__file__=str(path)
    exec(compile(body,"verify_source.py","exec"),m.__dict__)
    return m
v=load_verifier()
D = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
W = os.O_RDWR | os.O_NOFOLLOW | os.O_EXCL | os.O_CREAT
ROOT_NAMES = {"duckdb_python.cpp", "setup.py", "sources.list", "includes.list",
              "pyproject.toml", "CMakeLists.txt", "LICENSE", "LICENSE.txt",
              "NOTICE", "NOTICE.txt", "MANIFEST.in", "README.md"}
def logical(name):
    # Published source list contains explicit ./ segments (not traversal).
    v.require(name and not name.startswith("/") and "\\" not in name and
              "\0" not in name and all(x not in ("", "..") for x in name.split("/")),
              "invalid listed role")
    return v.safe_path("/".join(x for x in name.split("/") if x != "."))
def roster(raw, source_lock, stage_lock):
    v.require(stage_lock["schema"] == "lx.duckdb130.source-stage/v1" and
              stage_lock["target"] == "wasm32-wasip1", "wrong stage lock")
    v.require(len(raw)==source_lock['archive']['tarBytes'] and v.sha(raw)==source_lock['archive']['tarSHA256'], "unverified decoded TAR")
    root = source_lock["archive"]["root"]
    controls = {r["path"]: r for r in stage_lock["controls"]}
    v.require(len(controls) == len(stage_lock["controls"]) and
              set(controls) == {"CMakeLists.txt", "includes.list", "pyproject.toml",
                                "setup.py", "sources.list"}, "wrong control roster")
    bodies, dirs = {}, set()
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:", errorlevel=2) as tf:
        for m in tf:
            v.require(m.name==root or m.name.startswith(root+"/"), "wrong root")
            v.require((m.isdir() or m.isreg()) and not m.linkname and not m.issparse(), "invalid source member")
            if m.name == root:
                v.require(m.isdir() and m.size==0, "invalid root")
                continue
            rel = v.safe_path(m.name[len(root)+1:])
            v.require(0<=m.size<=v.MAX_TAR and 0<=m.offset_data<=len(raw) and m.offset_data+m.size<=len(raw), "invalid member extent")
            if m.isdir():
                dirs.add(rel)
                continue
            # Archive was fully authenticated and structurally verified by verify_payload.
            if (rel in ROOT_NAMES or rel.startswith(("duckdb_build/", "src/"))) and "jemalloc" not in rel:
                f = tf.extractfile(m)
                v.require(f is not None, "missing source body")
                with f:
                    b = f.read(m.size+1)
                v.require(len(b) == m.size and rel not in bodies, "selected extent mismatch")
                bodies[rel] = b
    for p, row in controls.items():
        b = bodies[p]
        v.require(len(b) == row["bytes"] and v.sha(b) == row["sha256"] and
                  v.git_blob(b) == row["gitBlob"], "build-control byte mismatch")
    def lines(p):
        return [logical(x) for x in bodies[p].decode("utf-8").splitlines() if x]
    sources, includes = lines("sources.list"), lines("includes.list")
    v.require(len(sources) == stage_lock["sourceListCount"] and len(set(sources)) == len(sources)
              and len(includes) == stage_lock["includeListCount"], "source list roster mismatch")
    kept = [x for x in sources if "jemalloc" not in x]
    inc = [x for x in includes if "jemalloc" not in x]
    v.require(len(sources)-len(kept) == stage_lock["excludedJemallocCount"] and
              all(x in bodies and x.startswith("duckdb_build/") for x in kept),
              "stock nonjemalloc roster mismatch")
    v.require(all(x in dirs or any(p.startswith(x+"/") for p in bodies) for x in inc),
              "listed include directory absent")
    py = ["duckdb_python.cpp"] + sorted(p for p in bodies if p.startswith("src/") and p.endswith(".cpp"))
    v.require(len(py) > 1 and all(p in bodies for p in py), "Python binding source roster")
    v.require(len(bodies) <= v.MAX_MEMBERS and sum(map(len,bodies.values())) <= source_lock["archive"]["regularBytes"],
              "selected material exceeds authenticated archive")
    return bodies, {"listedNativeSources": kept, "pythonBindingSources": py, "includeDirectories": inc+["src/include"],
                    "excludedJemallocSources": len(sources)-len(kept),
                    "extensions": stage_lock["extensions"], "profile": "candidate: DUCKDB_NO_THREADS; no extension autoload/autoinstall macros; no jemalloc"}
def write_file(rootfd, path, body):
    parts = path.split("/")
    fd = os.dup(rootfd)
    try:
        for leaf in parts[:-1]:
            try:
                os.mkdir(leaf, 0o700, dir_fd=fd)
            except FileExistsError:
                pass
            child = os.open(leaf, D, dir_fd=fd)
            os.close(fd)
            fd = child
        out = os.open(parts[-1], W, 0o600, dir_fd=fd)
        try:
            with os.fdopen(os.dup(out), "wb") as f:
                f.write(body)
            os.fsync(out)
            st = os.fstat(out)
            v.require(stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and st.st_size == len(body)
                      and os.pread(out,len(body)+1,0)==body and
                      v.stamp(st)==v.stamp(os.fstat(out))==v.stamp(os.stat(parts[-1],dir_fd=fd,follow_symlinks=False)),
                      "output extent or identity mismatch")
        finally:
            os.close(out)
    finally:
        os.close(fd)
def stage_bytes(payload, source_lock, stage_lock, output):
    output = Path(output).absolute()
    parent = output.parent
    v.require(parent.resolve(strict=True) == parent and not os.path.lexists(output),
              "fresh canonical output required")
    pd = os.open(parent, D)
    try:
        anchor = v.stamp(os.fstat(pd))[:5]
        v.require(anchor == v.stamp(os.lstat(parent))[:5], "output parent changed")
        raw, preflight = v.verify_payload(payload, source_lock)
        bodies, selected = roster(raw, source_lock, stage_lock)
        v.require(anchor == v.stamp(os.lstat(parent))[:5] and not os.path.lexists(output),
                  "output parent changed or output appeared")
        old_umask = os.umask(0o077)
        try:
            os.mkdir(output.name, 0o700, dir_fd=pd)
            rd = os.open(output.name, D, dir_fd=pd)
            try:
                rows = []
                for p,b in sorted(bodies.items()):
                    write_file(rd,p,b)
                    rows.append({"path":p,"bytes":len(b),"sha256":v.sha(b),"gitBlob":v.git_blob(b)})
                result = {"GO":True,"stage":"source-only","archive":preflight["archive"],"files":rows,
                          "bytes":sum(r["bytes"] for r in rows),"roles":selected,
                          "native":False,"link":False,"guest":False,"site":False}
                write_file(rd,"stage-receipt.json",json.dumps(result,sort_keys=True,separators=(",",":")).encode()+b"\n")
                v.require(v.stamp(os.fstat(rd)) == v.stamp(os.stat(output.name,dir_fd=pd,follow_symlinks=False))
                          and anchor == v.stamp(os.lstat(parent))[:5], "output root changed")
            finally:
                os.close(rd)
        finally:
            os.umask(old_umask)
        return result
    finally:
        os.close(pd)
def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive", required=True)
    p.add_argument("--output", required=True)
    a = p.parse_args(argv)
    try:
        source_lock = json.loads(v.read_named(HERE/"source.lock.json",65536))
        stage_lock = json.loads(v.read_named(HERE/"stage.lock.json",65536))
        r = stage_bytes(v.read_named(a.archive,v.MAX_COMPRESSED),source_lock,stage_lock,a.output)
        print(json.dumps({"GO":True,"stage":r["stage"],"files":len(r["files"]),"bytes":r["bytes"],
                          "native":False,"guest":False},sort_keys=True))
        return 0
    except (OSError,ValueError,KeyError,tarfile.TarError,zlib.error) as exc:
        print(json.dumps({"GO":False,"stage":"source-only","error":type(exc).__name__,
                          "native":False,"guest":False}))
        return 2
if __name__ == "__main__":
    raise SystemExit(main())
