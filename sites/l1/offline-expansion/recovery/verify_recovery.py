"""Verify exact LX Git source and separately supplied archived inputs; never run them."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import re
import stat

SHA = re.compile(r"[a-f0-9]{64}")
COMMIT = re.compile(r"[a-f0-9]{40}")
GROUP = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
SEGMENT = re.compile(r"[A-Za-z0-9_.+-]+")
MAX_MANIFEST = 2 * 1024 * 1024
MAX_FILE_BYTES = 2 * 1024**3


def rows_valid(rows):
    if not isinstance(rows, list) or not 1 <= len(rows) <= 512:
        raise ValueError("file list must be bounded and nonempty")
    seen = set()
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("invalid file pin")
        path, length, checksum = (row.get(k) for k in ("path", "bytes", "sha256"))
        if not isinstance(path, str):
            raise ValueError("invalid file path")
        p = PurePosixPath(path)
        if (p.is_absolute() or path != p.as_posix() or not p.parts or len(path) > 240
                or any(x in {".", ".."} or not SEGMENT.fullmatch(x) for x in p.parts)
                or path in seen or type(length) is not int or not 0 <= length <= MAX_FILE_BYTES
                or not isinstance(checksum, str) or not SHA.fullmatch(checksum)):
            raise ValueError("invalid path, size or hash pin")
        seen.add(path)


def unique_keys(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def read_manifest(path):
    with path.open("rb") as f:
        raw = f.read(MAX_MANIFEST + 1)
    if len(raw) > MAX_MANIFEST:
        raise ValueError("manifest exceeds size bound")
    m = json.loads(raw, object_pairs_hook=unique_keys)
    if (not isinstance(m, dict) or m.get("schema") != "lx.offline_recovery/v1"
            or m.get("repository") != "Unjuno/Lx" or not isinstance(m.get("commit"), str)
            or not COMMIT.fullmatch(m["commit"]) or not isinstance(m.get("external"), dict)):
        raise ValueError("unexpected recovery manifest identity")
    rows_valid(m.get("source"))
    if len(m["external"]) > 32:
        raise ValueError("too many groups")
    for name, group in m["external"].items():
        if not GROUP.fullmatch(name) or not isinstance(group, dict) or not isinstance(group.get("kind"), str):
            raise ValueError("invalid external group")
        rows_valid(group.get("files"))
    return m, sha256(raw).hexdigest()


def file_status(root, row):
    path = root
    for segment in PurePosixPath(row["path"]).parts:
        path = path / segment
        try:
            meta = path.lstat()
        except (FileNotFoundError, NotADirectoryError):
            return "missing"
        if stat.S_ISLNK(meta.st_mode):
            return "non_regular_or_symlink"
    if not stat.S_ISREG(meta.st_mode):
        return "non_regular_or_symlink"
    if meta.st_size != row["bytes"]:
        return "size_mismatch"
    digest = sha256()
    read_bytes = 0
    try:
        with path.open("rb") as f:
            while block := f.read(256 * 1024):
                read_bytes += len(block)
                if read_bytes > row["bytes"]:
                    return "size_mismatch"
                digest.update(block)
    except (FileNotFoundError, NotADirectoryError):
        return "missing"
    if read_bytes != row["bytes"]:
        return "size_mismatch"
    return "verified" if digest.hexdigest() == row["sha256"] else "sha256_mismatch"


def check_files(root, rows):
    return [{"path": row["path"], "status": file_status(root, row)} for row in rows]


def check(m, manifest_hash, repo, aliases):
    dirs = {}
    for value in aliases:
        name, sep, directory = value.partition("=")
        if not sep or not directory or name not in m["external"] or name in dirs:
            raise ValueError("unknown, missing or repeated --assets alias")
        dirs[name] = Path(directory).resolve()
    source = check_files(repo.resolve(), m["source"])
    ext = {}
    for name, group in m["external"].items():
        if name not in dirs:
            ext[name] = {"status": "not_supplied", "kind": group["kind"],
                         "expected_file_count": len(group["files"])}
            continue
        files = check_files(dirs[name], group["files"])
        verified = all(row["status"] == "verified" for row in files)
        ext[name] = {"status": "verified" if verified else "not_verified",
                     "kind": group["kind"], "files": files}
    report = {
        "schema": "lx.offline_recovery_check/v1", "candidate_source_commit": m["commit"],
        "manifest_sha256": manifest_hash, "source": source,
        "source_counts": dict(Counter(r["status"] for r in source)),
        "external": ext,
        "unverified_external_groups": sorted(k for k, v in ext.items() if v["status"] != "verified"),
        "upstream_source_checkouts_not_checked_here": sorted(m.get("upstream_source_refs_not_vendored", {})),
        "execution": "not_performed", "hosted": "not_performed",
    }
    passed = (all(r["status"] == "verified" for r in source)
              and all(ext[name]["status"] == "verified" for name in dirs))
    return report, 0 if passed else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--repo", required=True, type=Path, help="local detached checkout/export")
    parser.add_argument("--assets", action="append", default=[], metavar="ALIAS=PATH")
    opts = parser.parse_args()
    try:
        manifest, checksum = read_manifest(opts.manifest)
        report, code = check(manifest, checksum, opts.repo, opts.assets)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"recovery verification blocked: {exc}\n")
    print(json.dumps(report, indent=2, sort_keys=True))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
