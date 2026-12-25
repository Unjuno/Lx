#!/usr/bin/env python3
"""Stage exact public Polars and Rust inputs privately. No tool or installer execution."""

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import stat
import sys
import tarfile

_SPEC = importlib.util.spec_from_file_location("lx_polars_source", Path(__file__).with_name("verify-source.py"))
VERIFY = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(VERIFY)
require = VERIFY.require
safe_relative = VERIFY.safe_relative
check_pin = VERIFY.check_pin
sha256 = VERIFY.sha256
MANIFEST = Path(__file__).with_name("source-manifest.json")
PAYLOAD = Path(__file__).with_name("rust-payload-manifest.json")
DIR = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
FILE = os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW


def identity(st):
    return (st.st_dev, st.st_ino, st.st_mode, st.st_uid, st.st_gid)


def stable(st):
    return identity(st) + (st.st_nlink, st.st_size, st.st_mtime_ns, st.st_ctime_ns)


def fresh_root(output: Path):
    absolute = output.absolute()
    require(absolute.parent.resolve() == absolute.parent and safe_relative(absolute.name), "unsafe output parent")
    parent = os.open(absolute.parent, DIR)
    try:
        require(identity(os.fstat(parent)) == identity(os.lstat(absolute.parent)), "output parent identity")
        os.mkdir(absolute.name, 0o700, dir_fd=parent)
        root = os.open(absolute.name, DIR, dir_fd=parent)
        st = os.fstat(root)
        require(stat.S_IMODE(st.st_mode) == 0o700 and identity(st) == identity(os.stat(absolute.name, dir_fd=parent, follow_symlinks=False)), "output root identity/mode")
        return parent, root, absolute.name, absolute.parent
    except BaseException:
        os.close(parent)
        raise


def directory(parent, name):
    try:
        os.mkdir(name, 0o700, dir_fd=parent)
    except FileExistsError:
        pass
    d = os.open(name, DIR, dir_fd=parent)
    require(stat.S_IMODE(os.fstat(d).st_mode) == 0o700, "nonprivate output directory")
    require(identity(os.fstat(d)) == identity(os.stat(name, dir_fd=parent, follow_symlinks=False)), "output directory identity")
    return d


def put(root, relative, body, mode=0o600):
    require(safe_relative(relative) and mode in (0o600, 0o700), "unsafe output path/mode")
    names = relative.split("/")
    d = os.dup(root)
    try:
        for name in names[:-1]:
            next_dir = directory(d, name)
            os.close(d)
            d = next_dir
        f = os.open(names[-1], FILE, mode, dir_fd=d)
        try:
            v = memoryview(body)
            while v:
                n = os.write(f, v)
                require(n > 0, "short output write")
                v = v[n:]
            os.fsync(f)
            st = os.fstat(f)
            require(stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode) == mode and st.st_size == len(body) and st.st_nlink == 1, "output file mode/size")
            # Verify the written file from the same descriptor, without executing it.
            digest = hashlib.sha256()
            off = 0
            while off < st.st_size:
                b = os.pread(f, min(1024 * 1024, st.st_size - off), off)
                require(bool(b), "short output readback")
                digest.update(b)
                off += len(b)
            require(digest.hexdigest() == sha256(body) and stable(os.fstat(f)) == stable(st) == stable(os.stat(names[-1], dir_fd=d, follow_symlinks=False)), "output changed or digest mismatch")
        finally:
            os.close(f)
    finally:
        os.close(d)


def close_receipt(parent, root, name, parent_path, receipt):
    require(parent_path.resolve() == parent_path and identity(os.fstat(parent)) == identity(os.lstat(parent_path)), "output parent replaced")
    body = (json.dumps(receipt, sort_keys=True, indent=2) + "\n").encode()
    put(root, "receipt.json", body)
    require(identity(os.fstat(root)) == identity(os.stat(name, dir_fd=parent, follow_symlinks=False)), "output root replaced")
    require(parent_path.resolve() == parent_path and identity(os.fstat(parent)) == identity(os.lstat(parent_path)), "output parent replaced")
    return receipt


def stage_workspace(data: bytes, manifest: dict, output: Path):
    contract = manifest["workspace_stage"]
    workspace = {}
    proof, _ = VERIFY.verify_archive(data, manifest, workspace=workspace)
    require(len(workspace) == contract["regular_files"], "workspace file count")
    require(sum(map(len, workspace.values())) == contract["regular_file_bytes"], "workspace byte count")
    require(set(contract["exact"]) <= set(workspace), "workspace required roots missing")
    require(proof["regular_files"] - len(workspace) == contract["omitted_regular_files"], "workspace omitted count")
    parent, root, name, parent_path = fresh_root(output)
    try:
        d = directory(root, "workspace")
        try:
            for relative, body in sorted(workspace.items()):
                put(d, relative, body)
        finally:
            os.close(d)
        return close_receipt(parent, root, name, parent_path, {
            "schema": "lx.polars.workspace-stage.v1",
            "stage_verified": True, "source_proof": proof,
            "workspace_files": len(workspace),
            "workspace_bytes": sum(map(len, workspace.values())),
            "omitted_archive_files": contract["omitted_regular_files"],
            "members": [[p, len(b), sha256(b), VERIFY.git_blob_sha1(b)] for p, b in sorted(workspace.items())],
            "source_execution": False, "cargo_resolution": False,
            "native_build": False, "guest": False,
        })
    finally:
        os.close(root)
        os.close(parent)


def read_exact(path: Path, count: int):
    require(path.parent.resolve() == path.parent.absolute(), "unsafe input parent")
    f = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        before = os.fstat(f)
        require(stat.S_ISREG(before.st_mode) and before.st_size == count and stable(before) == stable(os.lstat(path)), "input file size/type")
        with os.fdopen(os.dup(f), "rb") as stream:
            raw = stream.read(count + 1)
        after = os.fstat(f)
        require(len(raw) == count and stable(before) == stable(after) == stable(os.lstat(path)), "input changed")
        return raw
    finally:
        os.close(f)


def validate_payload(manifest, payload):
    require(payload["schema"] == "lx.polars.rust-payload.v1", "payload schema")
    arcs = {a["name"]: a for a in payload["archives"]}
    components = {c["package_url"].rsplit("/", 1)[-1]: c for c in manifest["rust_toolchain"]["components"] if c["required"]}
    require(set(arcs) == set(components) and len(arcs) == len(payload["archives"]), "required component archive roster")
    fields = ["archive", "member", "destination", "source_mode", "size_bytes", "sha256"]
    require(payload["roleFields"] == fields and all(isinstance(r, list) and len(r) == len(fields) for r in payload["roles"]), "payload role row schema")
    roles = [dict(zip(fields, row)) for row in payload["roles"]]
    require(len(roles) == payload["selectedFiles"] and len({r["destination"] for r in roles}) == len(roles), "payload role count or destination collision")
    require(len({(r["archive"], r["member"]) for r in roles}) == len(roles), "duplicate payload source")
    require(sum(r["size_bytes"] for r in roles) == payload["selectedBytes"], "payload bytes")
    require(sum(r["source_mode"] == 0o755 for r in roles) == payload["executableFiles"], "payload executable count")
    for row in roles:
        require(row["archive"] in arcs and safe_relative(row["member"]) and safe_relative(row["destination"]), "unsafe payload role")
        require(row["source_mode"] in (0o644, 0o755) and 0 <= row["size_bytes"] <= arcs[row["archive"]]["expandedRegularBytes"], "invalid payload role mode or size")
        require(row["member"].startswith(arcs[row["archive"]]["root"] + "/"), "payload member outside component root")
    return arcs, components, roles


def stage_component(data, arc, component, roles, dest_fd):
    check_pin(data, component["compressed_size_bytes"], component["archive_sha256"], arc["name"])
    expected = {r["member"]: r for r in roles}
    ctrl = dict(arc["controls"])
    chosen = set()
    control = {}
    names = set()
    types = Counter()
    regular = 0
    with tarfile.open(fileobj=io.BytesIO(data), mode="r|xz") as tar:
        for member in tar:
            n = member.name
            require(safe_relative(n) and (n == arc["root"] or n.startswith(arc["root"] + "/")) and n not in names, "unsafe or duplicate Rust TAR member")
            names.add(n)
            require(len(names) <= arc["memberCount"] and not member.linkname and (member.isfile() or member.isdir()), "unsupported Rust TAR entry")
            if member.isdir():
                types["dir"] += 1
                require(member.size == 0 and n not in expected and n not in ctrl, "invalid Rust directory")
                continue
            require(n != arc["root"] and member.size >= 0, "invalid Rust regular member")
            types["file"] += 1
            regular += member.size
            require(regular <= arc["expandedRegularBytes"], "Rust TAR byte bound")
            if n not in expected and n not in ctrl:
                continue
            if n in expected:
                role = expected[n]
                require(member.size == role["size_bytes"] and stat.S_IMODE(member.mode) == role["source_mode"], "Rust payload size/mode mismatch")
            else:
                require(member.size == ctrl[n][0], "Rust control size mismatch")
            stream = tar.extractfile(member)
            require(stream is not None, "missing Rust TAR member body")
            with stream:
                b = stream.read(member.size + 1)
            if n in ctrl:
                check_pin(b, *ctrl[n], n)
                control[n] = b.decode("utf-8")
            if n in expected:
                check_pin(b, role["size_bytes"], role["sha256"], n)
                put(dest_fd, role["destination"], b, 0o700 if role["source_mode"] == 0o755 else 0o600)
                chosen.add(n)
    require(len(names) == arc["memberCount"] and dict(types) == arc["types"] and regular == arc["expandedRegularBytes"], "Rust TAR inventory mismatch")
    require(set(control) == set(ctrl) and chosen == set(expected), "Rust component selection incomplete")
    root = arc["root"]
    components = control[root + "/components"].splitlines()
    require(components == arc["components"], "component names mismatch")
    declared = set()
    for c in components:
        require(safe_relative(c) and "/" not in c, "invalid component name")
        for line in control[root + "/" + c + "/manifest.in"].splitlines():
            kind, path = line.split(":", 1)
            require(kind == "file" and safe_relative(path) and (root + "/" + c + "/" + path, path) not in declared, "unsupported or duplicate install role")
            declared.add((root + "/" + c + "/" + path, path))
    require(declared == {(r["member"], r["destination"]) for r in roles}, "installer manifest role mismatch")
    return {"archive": arc["name"], "selected": len(chosen), "regular_bytes": regular, "archive_sha256": component["archive_sha256"]}


def stage_toolchain(archive_dir: Path, manifest: dict, payload: dict, output: Path):
    arcs, components, roles = validate_payload(manifest, payload)
    parent, root, name, parent_path = fresh_root(output)
    try:
        prefix = directory(root, "prefix")
        try:
            results = []
            for arc_name in sorted(arcs):
                c = components[arc_name]
                require(safe_relative(arc_name) and "/" not in arc_name, "unsafe archive name")
                data = read_exact(archive_dir / arc_name, c["compressed_size_bytes"])
                results.append(stage_component(data, arcs[arc_name], c, [r for r in roles if r["archive"] == arc_name], prefix))
        finally:
            os.close(prefix)
        return close_receipt(parent, root, name, parent_path, {
            "schema": "lx.polars.rust-payload-stage.v1",
            "stage_verified": True, "archive_results": results,
            "selected_files": payload["selectedFiles"], "selected_bytes": payload["selectedBytes"],
            "executables": payload["executableFiles"], "payload_roles": payload["roles"],
            "installer_execution": False, "tool_execution": False, "global_install": False,
            "cargo_resolution": False, "native_build": False, "guest": False,
        })
    finally:
        os.close(root)
        os.close(parent)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="stage", required=True)
    workspace = subs.add_parser("workspace")
    workspace.add_argument("--archive", type=Path, required=True)
    workspace.add_argument("--output", type=Path, required=True)
    rust = subs.add_parser("toolchain")
    rust.add_argument("--archive-dir", type=Path, required=True)
    rust.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    previous = os.umask(0o077)
    try:
        manifest = json.loads(MANIFEST.read_text())
        if args.stage == "workspace":
            receipt = stage_workspace(read_exact(args.archive, manifest["archive"]["size_bytes"]), manifest, args.output)
        else:
            receipt = stage_toolchain(args.archive_dir, manifest, json.loads(PAYLOAD.read_text()), args.output)
        print(json.dumps({k: v for k, v in receipt.items() if k not in ("members", "payload_roles")}, sort_keys=True))
        return 0
    except (OSError, ValueError, tarfile.TarError, EOFError) as exc:
        print("Stage HOLD: " + str(exc), file=sys.stderr)
        return 1
    finally:
        os.umask(previous)


if __name__ == "__main__":
    sys.exit(main())
