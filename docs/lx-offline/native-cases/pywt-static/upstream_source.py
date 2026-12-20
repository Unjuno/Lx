"""Verify the fixed Wasiverse Git source independently of its generated tar envelope."""

import argparse
from collections import Counter
import gzip
from hashlib import file_digest, sha1, sha256
import importlib.util
import io
import json
from pathlib import Path
import re
import stat
import tarfile
from urllib.parse import urlsplit

COMMIT = "7fbabcec286837441dfa7a4ea160ee4bba7777b8"
TREE = "b3dfc6c778332600195d89d37017637e8c920551"
REPO = "ClayGendron/wasiverse"
NAME = "wasiverse-upstream-commit.tgz"
RECEIPT = "wasiverse-source-ingress.json"
COMMIT_MTIME = 1796461859
URL = f"https://api.github.com/repos/{REPO}/tarball/{COMMIT}"
EXPECTED_MODES = {"100644": 4506, "100755": 61, "120000": 2}
DIRS = 727
FILE_BYTES = 47538412
LINK_PREFIX = "context/reviews/0.1.0-security-audit-2026-10-25/agents/h09-cli/scratch/work/"
LINKS = {
    LINK_PREFIX + "link-to-ab": (3, "1c6a1a9e8f5b3acacf965361367e196cf65a0abc"),
    LINK_PREFIX + "rootlink": (7, "f9ae73de3c5b714bd6dd0e578c18c1b773c472d9"),
}
MAX_COMPRESSED = 22_862_096  # shared allowance; Qhull consumes part of it too.
ARCHIVE_CAP = 80 * (1 << 20)
LOCK_SHA = "301ec5e88e402f7408ce62789b74fdaa1d98a7da06102616e9cb8dd39d48a34e"
STAGE_GIT_BLOB = "4afbf6e5392e70fd09861f6ed56edf8e4ab7964c"
RECOVER_REL = Path("docs/lx-offline/scipy-ode-bdf/recover_v38.py")
HISTORICAL_RECOVER_SHA = "24b41bd4c2c6a1295e109661ce453a14e600e663f4b755bc7dd992694d965446"
ODE_RECOVERY_VIEW = "checked-public-ode"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(p):
    with p.open("rb") as fp:
        return file_digest(fp, "sha256").hexdigest()


def endpoint(url):
    if url == URL:
        return True
    p = urlsplit(url)
    return (p.scheme == "https" and p.netloc == "codeload.github.com" and not p.query and not p.fragment
            and p.path in {f"/{REPO}/legacy.tar.gz/{COMMIT}", f"/{REPO}/tar.gz/{COMMIT}"})


def git_hash(kind, data):
    # Canonical Git object encoding, used only to verify the already published object.
    return sha1(kind + b" " + str(len(data)).encode("ascii") + b"\0" + data).digest()


def tree_hash(leaves, present_dirs):
    subtrees = {"": []}
    for path in leaves:
        base, _, _ = path.rpartition("/")
        while base not in subtrees:
            require(base not in leaves, "archive leaf is also a directory")
            subtrees[base] = []
            base, _, _ = base.rpartition("/")
    require(present_dirs <= subtrees.keys(), "untracked directory in source archive")
    for path, (mode, data) in leaves.items():
        base, _, name = path.rpartition("/")
        subtrees[base].append((name.encode("utf-8"), mode, git_hash(b"blob", data)))
    for path in sorted((p for p in subtrees if p), key=lambda p: p.count("/"), reverse=True):
        base, _, name = path.rpartition("/")
        subtrees[base].append((name.encode("utf-8"), b"40000", hash_tree_rows(subtrees[path])))
    return hash_tree_rows(subtrees[""]).hex(), len(subtrees) - 1


def hash_tree_rows(rows):
    ordered = sorted(rows, key=lambda row: row[0] + (b"/" if row[1] == b"40000" else b""))
    return git_hash(b"tree", b"".join(mode + b" " + name + b"\0" + digest for name, mode, digest in ordered))


def scan(path, *, commit, tree, prefix):
    """Hash every complete Git entry; do not untar, follow links, or run these bytes."""
    with path.open("rb") as stream:
        encoded = stream.read(MAX_COMPRESSED + 1)
    require(0 < len(encoded) <= MAX_COMPRESSED, "upstream compressed archive limit")
    # Derive both the envelope identity and canonical tree from the same bytes,
    # not from two separately read versions of the input pathname.
    with gzip.GzipFile(fileobj=io.BytesIO(encoded), mode="rb") as stream:
        raw = stream.read(ARCHIVE_CAP + 1)
    require(0 < len(raw) <= ARCHIVE_CAP, "upstream tar expansion limit")
    prefixes = (prefix,) if isinstance(prefix, str) else prefix
    leaves, dirs, seen = {}, set(), set()
    root = None
    mode_counts = Counter()
    file_bytes = 0
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:", encoding="utf-8", errors="strict",
                      errorlevel=2) as tar:
        require(tar.pax_headers.get("comment") == commit, "different upstream archive commit")
        for member in tar:
            name = member.name.rstrip("/") if member.isdir() else member.name
            parts = name.split("/")
            require(len(parts) <= 50 and all(p and p not in {".", ".."} and p.casefold() != ".git"
                    and not any(ord(c) < 32 or c == "\\" for c in p) for p in parts),
                    "invalid Git archive entry path")
            require(name not in seen and len(seen) < 8000, "duplicate archive path or excessive entries")
            seen.add(name)
            top, *rest = parts
            if root is None:
                m = re.fullmatch(r"(?:" + "|".join(map(re.escape, prefixes)) + r")-([0-9a-f]{7,40})", top)
                require(member.isdir() and not rest and m and commit.startswith(m[1]),
                        "unexpected official archive root")
                root = top
                continue
            require(top == root and rest, "unexpected second archive root")
            relative = "/".join(rest)
            require(not member.issparse() and not member.mode & (stat.S_ISUID | stat.S_ISGID | stat.S_ISVTX)
                    and member.pax_headers.get("comment", commit) == commit,
                    "unsupported archive entry metadata")
            if member.isdir():
                dirs.add(relative)
                continue
            if member.type in (tarfile.REGTYPE, tarfile.AREGTYPE):
                require(member.mode in {0o644, 0o664, 0o666, 0o755, 0o775, 0o777},
                        "noncanonical Git file mode")
                mode = b"100755" if member.mode & 0o100 else b"100644"
                with tar.extractfile(member) as fp:
                    body = fp.read()
                require(len(body) == member.size, "truncated Git file body")
                file_bytes += len(body)
            elif member.issym():
                require(member.size == 0, "unexpected data on Git symlink header")
                mode, body = b"120000", member.linkname.encode("utf-8")
                require(0 < len(body) <= 4096, "unsupported Git link text size")
            else:
                raise ValueError("unsupported archive entry type")
            leaves[relative] = (mode, body)
            mode_counts[mode.decode("ascii")] += 1
        require(not any(memoryview(raw)[tar.offset:]), "nonzero data after final archive tree")
    require(root is not None and leaves, "missing upstream Git source")
    actual, directory_count = tree_hash(leaves, dirs)
    require(actual == tree, f"entire Git tree differs: expected {tree}, got {actual}")
    return {"state": "official_source_content_and_modes_verified", "commit": commit, "git_tree": actual,
            "files_by_git_mode": dict(mode_counts), "tree_directories": directory_count,
            "regular_file_bytes": file_bytes, "archive_root": root,
            "archive_bytes": len(encoded), "archive_sha256": sha256(encoded).hexdigest()}, leaves


def official(path):
    result, leaves = scan(path, commit=COMMIT, tree=TREE, prefix=("ClayGendron-wasiverse", "wasiverse"))
    require(result["files_by_git_mode"] == EXPECTED_MODES and result["tree_directories"] == DIRS
            and result["regular_file_bytes"] == FILE_BYTES, "unexpected official inventory")
    symlinks = {n:(len(data), git_hash(b"blob", data).hex())
                for n, (mode, data) in leaves.items() if mode == b"120000"}
    require(symlinks == LINKS, "unexpected official tracked symlink inventory")
    return result, leaves


def repack_verified(output, leaves, commit):
    """Build a local transport for the retained compiler recipe; never materialize a symlink."""
    root = f"ClayGendron-wasi-python-{commit[:7]}"
    with output.open("xb") as stored:
        with gzip.GzipFile(filename="", fileobj=stored, mode="wb", mtime=0) as gz:
            with tarfile.open(fileobj=gz, mode="w|", format=tarfile.PAX_FORMAT,
                              pax_headers={"comment": commit}) as archive:
                for name, (mode, data) in sorted(leaves.items()):
                    if mode == b"120000":
                        continue
                    info = tarfile.TarInfo(root + "/" + name)
                    info.mode = 0o755 if mode == b"100755" else 0o644
                    info.size = len(data)
                    info.mtime = COMMIT_MTIME
                    archive.addfile(info, io.BytesIO(data))


def stage(archive, cache, lx, output, *, public_recovery_view):
    # Run this second, consumer-side gate offline, before unpacking or calling any
    # compiler. Keep the historical raw-SHA CLI in stage_cold_native.py unchanged.
    result, leaves = official(archive)
    require(result == json.loads((cache / RECEIPT).read_bytes()),
            "cold consumer did not receive the same gated archive envelope")
    require(public_recovery_view == output.parent / ODE_RECOVERY_VIEW
            and not public_recovery_view.is_symlink()
            and sha(public_recovery_view / RECOVER_REL) == HISTORICAL_RECOVER_SHA,
            "cold consumer lacks the exact preflight ODE view")
    high = lx / "docs/lx-offline/scipy-highs-milp"
    lock_source = high / "public-downloads.json"
    require(sha(lock_source) == LOCK_SHA, "changed historical public download lock")
    lock = json.loads(lock_source.read_bytes())
    require(lock["upstream_commit"] == COMMIT and len(lock["archives"]) == 18,
            "changed dependency inventory")
    for name, pin in lock["archives"].items():
        require(sha(cache / name) == pin["sha256"], f"changed locked dependency in cold consumer: {name}")
    recipe = high / "stage_cold_native.py"
    require(git_hash(b"blob", recipe.read_bytes()).hex() == STAGE_GIT_BLOB, "changed historical cold recipe")
    spec = importlib.util.spec_from_file_location("cold_stage_pinned", recipe)
    original = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(original)
    portable = output.with_name(output.name + ".verified-source.tgz")
    repack_verified(portable, leaves, COMMIT)
    print(json.dumps({**result, "consumer_reverified": True, "staging_sha256": sha(portable),
                      "staged_tracked_regular_files": sum(EXPECTED_MODES[m] for m in ("100644", "100755")),
                      "tracked_links_not_materialized": len(LINKS)}, sort_keys=True), flush=True)
    # Only this transport is new. Dependencies, compile flags, and the subsequent
    # bit-for-bit reference admission in cold_old1d_ci.py remain unchanged.
    original.compile_workbench(portable, cache, public_recovery_view, output, lock["archives"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("archive", "downloads", "public_lx", "workbench"):
        p.add_argument(name, type=Path)
    p.add_argument("--public-recovery-view", type=Path, required=True)
    a = p.parse_args()
    stage(*(x.resolve() for x in (a.archive, a.downloads, a.public_lx, a.workbench)),
          public_recovery_view=a.public_recovery_view.resolve())
