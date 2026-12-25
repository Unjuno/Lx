#!/usr/bin/env python3
"""Offline, read-only Polars target preflight. Never invokes Cargo, Rustc, or a build."""
from __future__ import annotations

import argparse
import collections
import gzip
import hashlib
import io
import json
import os
import posixpath
import re
import stat
import sys
import tarfile
import tomllib
import urllib.parse
import zlib
from pathlib import Path

REGISTRY = "registry+https://github.com/rust-lang/crates.io-index"
SPARSE = "sparse+https://index.crates.io/"
TARGET = "wasm32-wasip1"
HOST = "x86_64-unknown-linux-gnu"
MANIFEST = Path(__file__).with_name("target-preflight.json")
HARD_LIMITS = {"per_archive_bytes": 20000000, "expanded_bytes": 1500000000,
               "members_per_archive": 100000, "total_members": 1000000}
MAX_ARCHIVES = 275
MAX_COMPRESSED_BYTES = 180000000
MAX_MANIFEST_BYTES = 1000000
NOFOLLOW = os.O_NOFOLLOW | os.O_CLOEXEC

class Hold(ValueError):
    """An input does not satisfy the measured preflight."""

def need(condition, message):
    if not condition:
        raise Hold(message)

def canonical(value):
    return (json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":")) + "\n").encode("ascii")

def pin(value):
    return [len(value), hashlib.sha256(value).hexdigest()]

def stamp(st):
    return (st.st_dev, st.st_ino, st.st_mode, st.st_uid, st.st_gid, st.st_nlink,
            st.st_size, st.st_mtime_ns, st.st_ctime_ns)

def unique_json(raw):
    def pairs(values):
        result = {}
        for key, value in values:
            need(key not in result, "duplicate JSON key")
            result[key] = value
        return result
    return json.loads(raw, object_pairs_hook=pairs)

def absolute_path(value):
    path = os.fspath(value)
    need(path.startswith("/") and os.path.normpath(path) == path and "\\0" not in path and "\\\\" not in path, "absolute canonical path required")
    return path

def directory_fd(path):
    path = absolute_path(path)
    flags = os.O_RDONLY | os.O_DIRECTORY | NOFOLLOW
    fd = os.open("/", flags)
    try:
        for part in path.split("/")[1:]:
            if not part:
                continue
            nxt = os.open(part, flags, dir_fd=fd)
            os.close(fd)
            fd = nxt
        need(os.path.realpath(path) == path and stamp(os.fstat(fd)) == stamp(os.lstat(path)), "directory identity")
        return fd
    except BaseException:
        os.close(fd)
        raise

def read_small(path, max_bytes):
    path = absolute_path(path)
    base, name = os.path.split(path)
    d = directory_fd(base)
    try:
        p = stamp(os.fstat(d))
        fd = os.open(name, os.O_RDONLY | os.O_NONBLOCK | NOFOLLOW, dir_fd=d)
        try:
            st = os.fstat(fd)
            s = stamp(st)
            need(stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and 0 <= st.st_size <= max_bytes, "regular input size")
            need(s == stamp(os.stat(name, dir_fd=d, follow_symlinks=False)), "named input identity")
            out = bytearray()
            while len(out) < st.st_size:
                b = os.read(fd, min(65536, st.st_size - len(out)))
                need(b, "short input")
                out.extend(b)
            need(not os.read(fd, 1) and s == stamp(os.fstat(fd)) ==
                 stamp(os.stat(name, dir_fd=d, follow_symlinks=False)), "input changed")
        finally:
            os.close(fd)
        need(p == stamp(os.fstat(d)) == stamp(os.lstat(base)), "input parent changed")
        return bytes(out)
    finally:
        os.close(d)

def crate_roster(manifest):
    limits = manifest["limits"]
    need(all(type(limits.get(k)) is int and 0 < limits[k] <= ceiling
             for k, ceiling in HARD_LIMITS.items()), "manifest resource cap outside fixed ceiling")
    rows = manifest["candidate_registry"]
    need(isinstance(rows, list) and 0 < len(rows) <= MAX_ARCHIVES, "candidate archive count cap")
    result = {}
    for row in rows:
        n, v, digest, size = row
        need(re.fullmatch(r"[A-Za-z0-9_-]{1,100}", n) and
             re.fullmatch(r"[0-9][0-9A-Za-z.+-]{0,100}", v) and
             re.fullmatch(r"[0-9a-f]{64}", digest) and
             type(size) is int and 0 < size <= manifest["limits"]["per_archive_bytes"], "crate identity")
        need((n, v) not in result, "duplicate crate")
        result[n, v] = (digest, size)
    need(len(result) == manifest["observed_cache"]["archives"] and
         sum(s for _, s in result.values()) == manifest["observed_cache"]["compressed_bytes"] and
         sum(s for _, s in result.values()) <= MAX_COMPRESSED_BYTES, "cache count/size")
    need(pin(canonical(sorted([[n, v, REGISTRY, h] for (n, v), (h, _) in result.items()]))) ==
         manifest["candidate_registry_checksum_roster_pin"], "checksum roster")
    return result

class HashFD(io.RawIOBase):
    def __init__(self, fd, cap):
        self.fd, self.cap, self.count, self.digest = fd, cap, 0, hashlib.sha256()
    def readable(self):
        return True
    def readinto(self, buf):
        data = os.read(self.fd, min(len(buf), self.cap - self.count))
        self.count += len(data)
        self.digest.update(data)
        buf[:len(data)] = data
        return len(data)

class Expanded:
    def __init__(self, stream, aggregate, cap):
        self.stream, self.aggregate, self.cap, self.size = stream, aggregate, cap, 0
    def read(self, n):
        need(isinstance(n, int) and n >= 0, "bounded decompression")
        if n == 0:
            return b""
        remaining = self.cap - self.aggregate[0]
        need(remaining > 0, "expanded byte cap")
        v = self.stream.read(min(n, remaining))
        self.aggregate[0] += len(v)
        self.size += len(v)
        return v

def safe_member(name):
    need(isinstance(name, str) and 0 < len(name.encode("utf-8")) <= 4096 and
         "\\" not in name and "\0" not in name and not name.startswith("/"), "unsafe TAR path")
    parts = name.split("/")
    need(all(p not in ("", ".", "..") for p in parts), "unsafe TAR component")
    return parts

def archive_metadata(dirfd, n, v, digest, size, budget, limits):
    file = n + "-" + v + ".crate"
    logical_root = n + "-" + v
    fd = os.open(file, os.O_RDONLY | os.O_NONBLOCK | NOFOLLOW, dir_fd=dirfd)
    try:
        s = os.fstat(fd)
        before = stamp(s)
        need(stat.S_ISREG(s.st_mode) and s.st_nlink == 1 and s.st_size == size and before ==
             stamp(os.stat(file, dir_fd=dirfd, follow_symlinks=False)), "crate file identity/size")
        stream = HashFD(fd, size)
        entries, regular, geometry, names, dirs = [], [], [], set(), set()
        with io.BufferedReader(stream, buffer_size=65536) as buffer:
            with gzip.GzipFile(fileobj=buffer, mode="rb") as gz:
                e = Expanded(gz, budget, limits["expanded_bytes"])
                with tarfile.open(fileobj=e, mode="r|", bufsize=10240) as tf:
                    for m in tf:
                        need(len(entries) < limits["members_per_archive"], "archive member cap")
                        name = m.name[:-1] if m.isdir() and m.name.endswith("/") else m.name
                        parts = safe_member(name)
                        need(parts[0] == logical_root and name not in names, "TAR root or duplicate")
                        need(m.type in (tarfile.REGTYPE, tarfile.AREGTYPE, tarfile.DIRTYPE) and
                             not m.linkname and not m.sparse and
                             not any(k.startswith("GNU.sparse") for k in m.pax_headers),
                             "TAR link/sparse/special entry")
                        typ = "dir" if m.isdir() else "file"
                        need(m.size >= 0 and (typ == "file" or m.size == 0), "TAR entry size")
                        mode = stat.S_IMODE(m.mode)
                        expected_type = stat.S_IFDIR if typ == "dir" else stat.S_IFREG
                        need(mode & ~0o777 == 0 and (m.mode & ~0o7777) in (0, expected_type), "TAR mode")
                        names.add(name)
                        entries.append([name, typ, m.size, mode])
                        geometry.append([name, m.offset, m.offset_data, m.size, m.mode])
                        if typ == "file":
                            need(len(parts) > 1, "TAR regular root")
                            regular.append(["/".join(parts[1:]), m.size])
                        else:
                            dirs.add(name)
                while e.read(1048576):
                    pass
            while buffer.read(65536):
                pass
            compressed = stream.count
            actual_sha = stream.digest.hexdigest()
        need(compressed == size and not os.read(fd, 1) and actual_sha == digest, "crate checksum")
        need(before == stamp(os.fstat(fd)) ==
             stamp(os.stat(file, dir_fd=dirfd, follow_symlinks=False)), "crate changed")
        files = {logical_root + "/" + p for p, _ in regular}
        need(entries and regular and sum(s for _, s in regular) <= e.size and e.size % 512 == 0 and
             all(0 <= a <= b <= e.size and b + ((s + 511) // 512) * 512 <= e.size
                 for _name, a, b, s, _mode in geometry), "TAR geometry")
        need(not any("/".join(p.split("/")[:i]) in files for p in names
                     for i in range(1, len(p.split("/")))), "file ancestor collision")
        return {"name": n, "version": v, "compressed_bytes": compressed,
                "expanded_bytes": e.size, "logical_members": len(entries),
                "regular_files": len(regular), "regular_bytes": sum(s for _, s in regular),
                "relative_path_size_pin": pin(canonical(sorted(regular)))}
    finally:
        os.close(fd)

def verify_cache(manifest, path):
    roster = crate_roster(manifest)
    d = directory_fd(path)
    try:
        root = stamp(os.fstat(d))
        files = {n + "-" + v + ".crate" for n, v in roster}
        need(set(os.listdir(d)) == files, "cache must contain exactly the candidate archives")
        budget = [0]
        result = []
        for (n, v), (digest, size) in sorted(roster.items()):
            result.append(archive_metadata(d, n, v, digest, size, budget, manifest["limits"]))
            need(sum(r["logical_members"] for r in result) <= manifest["limits"]["total_members"], "aggregate member cap")
        need(root == stamp(os.fstat(d)) == stamp(os.lstat(path)) and set(os.listdir(d)) == files, "cache changed")
    finally:
        os.close(d)
    observed = manifest["observed_cache"]
    need(sum(r["logical_members"] for r in result) == observed["logical_members"] and
         sum(r["expanded_bytes"] for r in result) == observed["expanded_bytes"] and
         sum(r["regular_bytes"] for r in result) == observed["regular_bytes"], "cache aggregate inventory")
    return {"status": "GO", "archives": len(result), "compressed_bytes": observed["compressed_bytes"],
            "expanded_bytes": budget[0], "logical_members": observed["logical_members"],
            "regular_bytes": observed["regular_bytes"], "source_extraction": False,
            "cargo_or_compiler_execution": False, "runtime_verified": False,
            "archive_metadata": result}

def source_relative(path, root):
    need(isinstance(path, str) and path.startswith(root + "/") and
         posixpath.normpath(path) == path, "source location outside caller root")
    rel = path[len(root) + 1:]
    need(all(x not in ("", ".", "..") for x in rel.split("/")), "unsafe relative source")
    return rel

def lock_table(raw):
    packages = tomllib.loads(raw.decode("utf-8"))["package"]
    table = {(p["name"], p["version"], p.get("source", "")): p for p in packages}
    need(len(table) == len(packages), "duplicate lock identity")
    return table

def normalize_graph(raw, lock_raw, workspace, cargo_home, manifest):
    workspace, cargo_home = absolute_path(workspace), absolute_path(cargo_home)
    need(pin(lock_raw) == manifest["alternate_lock"]["pin"], "alternate lock pin")
    table = lock_table(lock_raw)
    need(len(table) == manifest["alternate_lock"]["packages"], "alternate lock package count")
    roster = crate_roster(manifest)
    registry_lock = {(n, v): p["checksum"] for (n, v, s), p in table.items() if s == REGISTRY}
    need(len(registry_lock) == manifest["alternate_lock"]["registry_packages"] and
         all(registry_lock.get(k) == h for k, (h, _size) in roster.items()), "candidate checksum lock join")
    graph = unique_json(raw)
    need(graph["version"] == 1 and isinstance(graph["units"], list) and
         0 < len(graph["units"]) <= 3000 and len(graph["roots"]) == 1, "unit graph shape")
    units = graph["units"]
    n_units = len(units)
    bases, dep_rows, unit_ids = [], [], []
    registry, git, local = set(), set(), set()
    platform_counts, mode_counts = collections.Counter(), collections.Counter()
    for unit in units:
        m = re.fullmatch(r"([A-Za-z0-9_-]+) ([^ ]+) \((.*)\)", unit["pkg_id"])
        need(m, "serialized package identity")
        n, v, source = m.groups()
        if source in (REGISTRY, SPARSE):
            need((n, v) in roster and (n, v, REGISTRY) in table, "active registry source not in candidate")
            package = [n, v, "registry", REGISTRY]
            registry.add((n, v))
        elif source.startswith("git+"):
            need((n, v, source) in table, "active Git source not in fixed lock")
            package = [n, v, "git", source]
            git.add((n, v, source))
        elif source.startswith("path+file://"):
            path = urllib.parse.unquote(urllib.parse.urlsplit(source[5:]).path)
            rel = "." if path == workspace else source_relative(path, workspace)
            need((n, v, "") in table, "active local source not in fixed lock")
            package = [n, v, "local", rel]
            local.add((n, v, rel))
        else:
            raise Hold("unknown unit source identity")
        target = unit["target"]
        src = target["src_path"]
        if package[2] == "registry":
            rel = source_relative(src, cargo_home + "/registry/src")
            parts = rel.split("/")
            need(len(parts) >= 3 and parts[0] == "index.crates.io-1949cf8c6b5b557f" and
                 parts[1] == n + "-" + v, "registry source package role")
            role = ["registry", rel]
        elif package[2] == "git":
            role = ["git", source_relative(src, cargo_home + "/git/checkouts")]
        else:
            rel = source_relative(src, workspace)
            need(package[3] == "." or rel.startswith(package[3] + "/"), "local source package role")
            role = ["workspace", rel]
        platform = unit["platform"]
        mode = unit["mode"]
        features = unit["features"]
        need(platform in (None, TARGET, HOST) and isinstance(mode, str) and
             isinstance(features, list) and all(isinstance(f, str) for f in features) and
             len(set(features)) == len(features), "unit target/mode/features")
        base = {"package": package, "target": {"name": target["name"], "kind": target["kind"],
                "crate_types": target["crate_types"], "source_role": role},
                "platform": platform, "mode": mode, "profile": unit["profile"], "features": sorted(features)}
        identifier = pin(canonical(base))[1]
        bases.append(base)
        unit_ids.append(identifier)
        dep_rows.append(unit["dependencies"])
        platform_counts["host" if platform in (None, HOST) else TARGET] += 1
        mode_counts[mode] += 1
    need(len(set(unit_ids)) == n_units, "ambiguous canonical unit identity")
    roots = graph["roots"]
    need(all(type(i) is int and 0 <= i < n_units for i in roots), "root index")
    root = bases[roots[0]]
    need(root["package"] == ["py-polars", "1.30.0", "local", "py-polars"] and
         root["target"]["name"] == "polars" and root["target"]["crate_types"] == ["staticlib"] and
         root["platform"] == TARGET and root["mode"] == "build" and
         root["features"] == ["object"] and root["profile"]["name"] == "release", "root profile")
    edges = 0
    reachable_edges = []
    rows = []
    for i, deps in enumerate(dep_rows):
        de = []
        rr = []
        for d in deps:
            j = d["index"]
            need(type(j) is int and 0 <= j < n_units and isinstance(d["extern_crate_name"], str), "dependency index")
            rr.append(j)
            de.append([unit_ids[j], d["extern_crate_name"], d.get("public"), d.get("noprelude")])
        reachable_edges.append(rr)
        rows.append({"id": unit_ids[i], "unit": bases[i], "dependencies": sorted(de, key=canonical)})
        edges += len(de)
    reachable, pending = set(), list(roots)
    while pending:
        j = pending.pop()
        if j not in reachable:
            reachable.add(j)
            pending.extend(reachable_edges[j])
    need(len(reachable) == n_units, "unreachable unit")
    normalized = {"schema": "lx.polars130.staticlib-unit-graph/v1",
                  "roots": sorted(unit_ids[i] for i in roots), "units": sorted(rows, key=lambda r: r["id"])}
    summary = {"units": n_units, "edges": edges, "registry_packages": len(registry),
               "git_packages": len(git), "local_packages": len(local),
               "unused_candidate_registry": len(set(roster) - registry),
               "platform_counts": dict(platform_counts), "mode_counts": dict(mode_counts)}
    return normalized, summary

def verify_graph(raw, lock_raw, workspace, cargo_home, manifest):
    normalized, summary = normalize_graph(raw, lock_raw, workspace, cargo_home, manifest)
    expected = manifest["observed_unit_graph"]
    need(summary == expected["counts"] and pin(canonical(normalized)) == expected["semantic_pin"],
         "actual unit graph differs from measured staticlib candidate")
    return {"status": "GO", "unit_graph_semantic_pin": expected["semantic_pin"], **summary,
            "runtime_verified": False, "source_compilation": False,
            "build_scripts_executed": False, "strict_link_verified": False}

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    a = sub.add_parser("cache", help="authenticate an exact isolated candidate .crate directory without extracting")
    a.add_argument("--cache-dir", required=True)
    g = sub.add_parser("unit-graph", help="verify a previously captured Cargo unit-graph JSON without invoking Cargo")
    g.add_argument("--graph", required=True, help="absolute path or '-' for stdin")
    g.add_argument("--alternate-lock", required=True)
    g.add_argument("--published-lock", help="optional absolute path to separately verify original sdist lock")
    g.add_argument("--workspace", required=True, help="absolute workspace path appearing in captured graph")
    g.add_argument("--cargo-home", required=True, help="absolute Cargo home path appearing in captured graph")
    args = parser.parse_args(argv)
    try:
        manifest = unique_json(read_small(os.path.abspath(MANIFEST), MAX_MANIFEST_BYTES))
        if args.command == "cache":
            output = verify_cache(manifest, absolute_path(args.cache_dir))
        else:
            raw = sys.stdin.buffer.read(2000001) if args.graph == "-" else read_small(args.graph, 2000000)
            need(len(raw) <= 2000000, "unit graph size cap")
            lock = read_small(args.alternate_lock, 1000000)
            output = verify_graph(raw, lock, args.workspace, args.cargo_home, manifest)
            if args.published_lock:
                need(pin(read_small(args.published_lock, 1000000)) == manifest["published_lock"]["pin"], "published lock pin")
            output["published_lock_checked"] = args.published_lock is not None
        print(json.dumps(output, sort_keys=True, separators=(",", ":")))
    except (Hold, OSError, ValueError, KeyError, TypeError, tarfile.TarError, EOFError, zlib.error) as exc:
        print("HOLD: " + str(exc), file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
