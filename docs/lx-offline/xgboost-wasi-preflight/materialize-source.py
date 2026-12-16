"""Materialize the exact public GitHub CPU source closure; no native build."""
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import sys

PINS = {"xgboost": "2ddf6aefe6cd334e7639a68d1b811503c5fbe084",
        "dmlc-core": "8986b0598df709117570984571476c3614f55724"}
TOP = {"CMakeLists.txt", "LICENSE", "README.md", ".gitmodules", "plugin/CMakeLists.txt"}
PREFIX = {"xgboost": Path("."), "dmlc-core": Path("dmlc-core")}

def git_blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()

def unpack(where):
    expected = [where / f"{i:03}.part" for i in range(26)]
    if sorted(where.glob("*.part")) != expected:
        raise ValueError("missing, extra, or duplicate transfer part")
    packed = b"".join(p.read_bytes() for p in expected)
    if len(packed) != 1470374:
        raise ValueError("transfer input length")
    data = bytearray()
    p = 0
    while p < len(packed):
        tag = packed[p]
        p += 1
        if tag < 128:
            n = tag + 1
            if p+n > len(packed):
                raise ValueError("truncated literal")
            data.extend(packed[p:p+n])
            p += n
        else:
            if p+2 > len(packed):
                raise ValueError("truncated match")
            distance = int.from_bytes(packed[p:p+2], "big")
            p += 2
            if not 0 < distance <= len(data):
                raise ValueError("invalid match distance")
            for _ in range(tag-128+3):
                data.append(data[-distance])
        if len(data) > 3728862:
            raise ValueError("oversized source bundle")
    if len(data) != 3728862:
        raise ValueError("incomplete source bundle")
    return json.loads(data)

def resolve(repo, ref, path, mode, sha, size):
    if PINS.get(repo) != ref or mode not in {"100644", "100755"}:
        raise ValueError((repo, ref, mode))
    if not re.fullmatch(r"[A-Za-z0-9_+./-]+", path):
        raise ValueError(path)
    where = PurePosixPath(path)
    if where.is_absolute() or ".." in where.parts or where.as_posix() != path:
        raise ValueError(path)
    if path not in TOP and where.parts[0] not in {"src", "include", "cmake"}:
        raise ValueError(path)
    if not re.fullmatch(r"[0-9a-f]{40}", sha) or not 0 < size <= 250000:
        raise ValueError((sha, size))
    return PREFIX[repo] / path

def verify(root, records):
    seen = set()
    counts = dict.fromkeys(PINS, 0)
    for row in records:
        path = resolve(*row)
        if path in seen:
            raise ValueError(f"duplicate: {path}")
        seen.add(path)
        location = root / path
        if location.is_symlink() or any(p.is_symlink() for p in location.parents if p != root.parent):
            raise ValueError(f"source symlink: {path}")
        data = location.read_bytes()
        if len(data) != row[-1] or git_blob(data) != row[-2]:
            raise ValueError(f"changed source: {path}")
        if location.stat().st_mode & 0o777 != int(row[3][-3:], 8):
            raise ValueError(f"changed mode: {path}")
        counts[row[0]] += 1
    if sum(counts.values()) != 425 or not all(counts.values()):
        raise ValueError("wrong closure record count")
    actual = {x.relative_to(root) for x in root.rglob("*") if x.is_file() or x.is_symlink()}
    if seen != actual:
        raise ValueError("unlisted sources")
    return counts

if __name__ == "__main__":
    work = Path(__file__).resolve().parent
    mode, root, manifest = sys.argv[1:]
    root, manifest = Path(root), Path(manifest)
    if mode == "materialize":
        rows = unpack(work / "connector-es")
        records = [x[:6] for x in rows]
        seen = set()
        staged = []
        for row, item in zip(records, rows, strict=True):
            name = resolve(*row)
            content = item[6].encode("utf-8")
            if name in seen or len(content) != row[-1] or git_blob(content) != row[-2]:
                raise ValueError(f"bad original source object: {name}")
            staged.append((name, content, int(row[3][-3:], 8)))
            seen.add(name)
        if len(staged) != 425 or manifest.exists():
            raise ValueError("bad source staging count or existing manifest")
        root.mkdir()
        for name, content, mode_bits in staged:
            out = root / name
            out.parent.mkdir(parents=True, exist_ok=True)
            with out.open("xb") as sink:
                sink.write(content)
            out.chmod(mode_bits)
        manifest.write_text(json.dumps(records, indent=1, ensure_ascii=True) + "\n")
    elif mode == "verify":
        records = json.loads(manifest.read_bytes())
    else:
        raise SystemExit("materialize or verify")
    print(json.dumps(verify(root, records), sort_keys=True))
