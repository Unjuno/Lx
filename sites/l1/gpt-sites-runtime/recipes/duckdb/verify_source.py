#!/usr/bin/env python3
"""Verify the fixed DuckDB 1.3.0 Python source package offline.

This does not download, extract, import, build, link or execute any source.
"""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import stat
import tarfile
import zlib

LOCK = Path(__file__).with_name("source.lock.json")
MAX_COMPRESSED = 16 * 1024 * 1024
MAX_TAR = 80 * 1024 * 1024
MAX_MEMBERS = 6000

def require(ok, message):
    if not ok:
        raise ValueError(message)

def sha(b):
    return hashlib.sha256(b).hexdigest()

def git_blob(b):
    return hashlib.sha1(("blob " + str(len(b)) + "\0").encode() + b).hexdigest()

def stamp(s):
    return (s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_gid, s.st_nlink,
            s.st_size, s.st_mtime_ns, s.st_ctime_ns)

def read_named(path, cap):
    path = Path(path).absolute()
    require(path.resolve(strict=True) == path, "input must be a canonical named regular file")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        s = os.fstat(fd)
        require(stat.S_ISREG(s.st_mode) and s.st_nlink == 1 and 0 < s.st_size <= cap
                and stamp(s) == stamp(os.lstat(path)), "bounded stable regular input required")
        body = bytearray()
        while len(body) < s.st_size:
            chunk = os.read(fd, min(1024 * 1024, s.st_size - len(body)))
            require(chunk, "short input read")
            body.extend(chunk)
        require(os.read(fd, 1) == b"" and stamp(s) == stamp(os.fstat(fd)) ==
                stamp(os.lstat(path)), "input changed during read")
        return bytes(body)
    finally:
        os.close(fd)

def safe_path(name):
    require(isinstance(name, str) and name and not name.startswith("/") and
            "\\" not in name and "\0" not in name and
            all(x not in ("", ".", "..") for x in name.split("/")), "unsafe archive path")
    require(str(PurePosixPath(name)) == name, "noncanonical archive path")
    return name

def expand(payload, expected):
    require(0 < expected <= MAX_TAR, "invalid decoded size bound")
    dec = zlib.decompressobj(16 + zlib.MAX_WBITS)
    raw = dec.decompress(payload, expected + 1)
    require(dec.eof and not dec.unused_data and not dec.unconsumed_tail and
            len(raw) == expected, "gzip stream framing or decoded size mismatch")
    return raw

def verify_tar(raw, contract):
    a = contract["archive"]
    require(len(raw) == a["tarBytes"] and sha(raw) == a["tarSHA256"], "decoded TAR pin mismatch")
    root = safe_path(a["root"])
    require("/" not in root, "single archive root expected")
    anchors = contract["anchors"]
    wanted = {safe_path(r["path"]): r for r in anchors}
    require(len(wanted) == len(anchors) and 0 < len(wanted) <= 32, "anchor roster invalid")
    seen, matched = set(), {}
    files = total = directories = 0
    root_entry = False
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:", errorlevel=2) as tf:
        for member in tf:
            name = safe_path(member.name)
            require(len(seen) < MAX_MEMBERS and name not in seen, "duplicate or excessive TAR member")
            seen.add(name)
            require(name == root or name.startswith(root + "/"), "wrong archive root")
            require(member.isdir() or member.isreg(), "unsupported TAR member type")
            require(not member.linkname and not member.issparse(), "unexpected link/sparse material")
            if name == root:
                require(member.isdir() and member.size == 0, "archive root is not a directory")
                root_entry = True
                directories += 1
                continue
            rel = name[len(root) + 1:]
            if member.isdir():
                require(member.size == 0 and rel not in wanted, "invalid directory member")
                directories += 1
                continue
            require(0 <= member.size <= MAX_TAR and member.offset_data >= 0 and
                    member.offset_data + member.size <= len(raw), "member extent outside bounded TAR")
            files += 1
            total += member.size
            require(total <= a["regularBytes"], "unexpected regular byte total")
            if rel in wanted:
                row = wanted[rel]
                require(member.size == row["bytes"] and 0 < member.size <= 2 * 1024 * 1024,
                        "selected source size mismatch")
                f = tf.extractfile(member)  # file-like object only; never extract to disk
                require(f is not None, "selected regular source missing")
                with f:
                    body = f.read(member.size + 1)
                require(len(body) == row["bytes"] and sha(body) == row["sha256"] and
                        git_blob(body) == row["gitBlob"], "selected source SHA/Git mismatch")
                matched[rel] = {"path": rel, "bytes": len(body), "sha256": sha(body),
                                "gitBlob": git_blob(body)}
    require(files == a["regularFiles"] and total == a["regularBytes"] and
            set(matched) == set(wanted), "incomplete source archive or anchor roster")
    require(a["reportedDirectories"] in {directories, directories - int(root_entry)},
            "directory inventory mismatch")
    return {"regularFiles": files, "regularBytes": total, "directoriesObserved": directories,
            "rootDirectoryEntry": root_entry, "anchors": [matched[r["path"]] for r in anchors]}

def verify_payload(payload, contract):
    require(contract["schema"] == "lx.duckdb130.source-preflight/v1", "unexpected source lock schema")
    a = contract["archive"]
    require(len(payload) == a["size"] <= MAX_COMPRESSED and sha(payload) == a["sha256"] and
            hashlib.sha512(payload).hexdigest() == a["sha512"], "source distribution hash mismatch")
    raw = expand(payload, a["tarBytes"])
    result = verify_tar(raw, contract)
    return raw, {"GO": True, "stage": "source-preflight", "archive": {"name": a["name"],
            "bytes": len(payload), "sha256": sha(payload), "tarBytes": len(raw),
            "tarSHA256": sha(raw)}, **result, "native": False, "link": False,
            "guest": False, "site": False}

def verify_bytes(payload, contract):
    return verify_payload(payload, contract)[1]

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("verify", choices=["verify"])
    parser.add_argument("--archive", required=True, help="explicit local fixed PyPI source archive")
    args = parser.parse_args(argv)
    try:
        contract = json.loads(read_named(LOCK, 64 * 1024))
        require(len(contract["anchors"]) == 7 and contract["archive"]["name"] ==
                "duckdb-1.3.0.tar.gz", "unexpected fixed source lock roster")
        print(json.dumps(verify_bytes(read_named(args.archive, MAX_COMPRESSED), contract),
                         sort_keys=True, separators=(",", ":")))
        return 0
    except (OSError, ValueError, KeyError, tarfile.TarError, zlib.error) as exc:
        # Do not disclose absolute local paths on stdout.
        print(json.dumps({"GO": False, "stage": "source-preflight",
                          "error": type(exc).__name__, "native": False, "guest": False}))
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
