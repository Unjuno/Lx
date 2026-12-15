"""Create the tiny, archived-runner-only attrs snapshot from the exact upstream tag.

This archive is not a wheel and is not the site's historical Affine bundle.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from zipfile import ZIP_STORED, ZipFile, ZipInfo

COMMIT = "7bfc49e9b22d5ba25b6e429524c3d49fee27cb36"
DIST = "attrs-26.1.0.dist-info"
METADATA = b"Metadata-Version: 2.1\nName: attrs\nVersion: 26.1.0\n\n"


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args])


def build(repo, dest):
    if git(repo, "rev-parse", "HEAD").decode().strip() != COMMIT:
        raise ValueError("wrong upstream checkout")
    entries = {}
    for line in git(repo, "ls-tree", "-r", "--full-tree", COMMIT,
                    "--", "src/attr", "src/attrs", "LICENSE").decode().splitlines():
        blob_info, p = line.split("\t", 1)
        mode, kind, oid = blob_info.split()
        if mode != "100644" or kind != "blob":
            raise ValueError("unexpected nonregular upstream source entry")
        if p == "LICENSE":
            k = DIST + "/licenses/LICENSE"
        elif p.startswith(("src/attr/", "src/attrs/")) and (
                p.endswith((".py", ".pyi")) or p.endswith("/py.typed")):
            k = p[4:]
        else:
            raise ValueError("unexpected upstream package entry")
        if k in entries:
            raise ValueError("duplicate entry")
        raw = git(repo, "cat-file", "blob", oid)
        entries[k] = raw
    if not all(k in entries for k in ("attr/__init__.py", "attrs/__init__.py",
                                        DIST + "/licenses/LICENSE")):
        raise ValueError("upstream source closure incomplete")
    entries[DIST + "/METADATA"] = METADATA
    with ZipFile(dest, "x") as archive:
        for k, raw in sorted(entries.items()):
            header = ZipInfo(k)
            header.create_system = 3
            header.external_attr = 0o100644 << 16
            archive.writestr(header, raw, compress_type=ZIP_STORED)
    with ZipFile(dest) as archive:
        if (set(archive.namelist()) != set(entries) or archive.testzip() is not None
                or any(archive.read(k) != raw for k, raw in entries.items())):
            raise ValueError("archive readback mismatch")
    b = dest.read_bytes()
    if not 0 < len(b) <= 256 * 1024:
        raise ValueError("archive exceeds historical project limit")
    return {"upstream_commit": COMMIT, "scope": "tracked source plus synthetic minimal metadata; not a PyPI wheel",
            "bytes": len(b), "sha256": sha256(b).hexdigest(),
            "tracked_files": len(entries) - 1,
            "files": {k: {"bytes":len(v),"sha256":sha256(v).hexdigest()} for k,v in sorted(entries.items())}}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("upstream_checkout", type=Path)
    p.add_argument("output", type=Path)
    cfg = p.parse_args()
    print(json.dumps(build(cfg.upstream_checkout, cfg.output), indent=2, sort_keys=True))
