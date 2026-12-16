"""Rebuild two source-only ZIPs from verified Git checkouts, without installing."""
import argparse
from hashlib import sha1, sha256
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent
MANIFEST = json.loads((ROOT / "sources.json").read_bytes())


def package(name, checkout):
    root = checkout.resolve(strict=True)
    members = {}
    for rel, digest in MANIFEST[name]["files"].items():
        path = root / rel
        if path.is_symlink() or not path.resolve(strict=True).is_relative_to(root) or not path.is_file():
            raise ValueError(f"unsafe member: {name}/{rel}")
        data = path.read_bytes()
        if sha1(f"blob {len(data)}\0".encode() + data).hexdigest() != digest:
            raise ValueError(f"Git blob mismatch: {name}/{rel}")
        if rel == "pyproject.toml":
            continue
        target = f"licenses/{name}/{rel}" if rel.startswith("LICENSE") else rel.removeprefix("src/")
        if target in members or target.startswith("/") or ".." in Path(target).parts:
            raise ValueError("invalid member")
        members[target] = data
    return members


def write(path, items):
    with ZipFile(path, "x") as z:
        for name, contents in sorted(items.items()):
            info = ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100444 << 16
            z.writestr(info, contents, compress_type=ZIP_DEFLATED, compresslevel=9)
    data = path.read_bytes()
    if not 0 < len(data) <= 262144:
        raise ValueError("mount size")
    print(path.name, len(data), sha256(data).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for key in ("tifffile", "affine", "attrs"):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    write(Path("project.zip"), package("tifffile", args.tifffile))
    write(Path("dependencies.zip"), package("affine", args.affine) | package("attrs", args.attrs))
