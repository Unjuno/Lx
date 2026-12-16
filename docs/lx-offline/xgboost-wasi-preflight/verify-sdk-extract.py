"""Verify the bytes and links of a pinned SDK extraction, without writing it."""
import hashlib
import json
from pathlib import Path
import sys
import tarfile

archive, root = map(Path, sys.argv[1:])
files = set()
counts = {"regular": 0, "symlink": 0, "hardlink": 0, "directory": 0}
with tarfile.open(archive, mode="r|gz") as tar:
    for member in tar:
        path = Path(member.name)
        if path.is_absolute() or ".." in path.parts or path.parts[0] != "wasi-sdk-34.0-x86_64-linux":
            raise ValueError(f"unexpected SDK member path: {path}")
        if len(path.parts) == 1:
            if not member.isdir(): raise ValueError("archive root not a directory")
            continue
        relative = Path(*path.parts[1:])
        p = root / relative
        if relative in files:
            raise ValueError(f"duplicated SDK member: {relative}")
        files.add(relative)
        if member.isdir():
            if p.is_symlink() or not p.is_dir(): raise ValueError(f"not SDK directory: {relative}")
            counts["directory"] += 1
        elif member.issym():
            if not p.is_symlink() or str(p.readlink()) != member.linkname:
                raise ValueError(f"SDK symlink differs: {relative}")
            counts["symlink"] += 1
        elif member.islnk():
            target = Path(member.linkname)
            expected = root.joinpath(*target.parts[1:])
            if p.is_symlink() or not p.samefile(expected):
                raise ValueError(f"SDK hardlink differs: {relative}")
            counts["hardlink"] += 1
        elif member.isfile():
            if p.is_symlink() or p.stat().st_size != member.size or p.stat().st_mode & 0o777 != member.mode & 0o777:
                raise ValueError(f"SDK file metadata differs: {relative}")
            with p.open("rb") as existing:
                if hashlib.file_digest(existing,"sha256").digest() != hashlib.file_digest(tar.extractfile(member),"sha256").digest():
                    raise ValueError(f"SDK file bytes differ: {relative}")
            counts["regular"] += 1
        else:
            raise ValueError(f"unexpected SDK file type: {relative}")
actual = {p.relative_to(root) for p in root.rglob("*")}
if files != actual:
    raise ValueError("unexpected or missing SDK paths")
print(json.dumps(counts, sort_keys=True))
