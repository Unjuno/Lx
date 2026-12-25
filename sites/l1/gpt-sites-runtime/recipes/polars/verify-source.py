#!/usr/bin/env python3
"""Verify the pinned Polars source release without extraction or execution."""

from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import re
import stat
import sys
import tarfile
import tomllib
import urllib.parse
import urllib.request


MANIFEST_PATH = Path(__file__).with_name("source-manifest.json")


class VerificationError(ValueError):
    """An input does not meet the pinned source-only contract."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise VerificationError(message)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def git_blob_sha1(data: bytes) -> str:
    return hashlib.sha1(f"blob {len(data)}\0".encode("ascii") + data).hexdigest()


def check_pin(data: bytes, size: int, digest: str, label: str) -> None:
    require(len(data) == size, f"{label}: size mismatch")
    require(sha256(data) == digest, f"{label}: SHA-256 mismatch")


def safe_relative(name: str) -> bool:
    # Never extract names. This still rejects ambiguous or escaping paths.
    return (
        isinstance(name, str)
        and "\\" not in name
        and "\0" not in name
        and all(part not in ("", ".", "..") for part in name.split("/"))
    )


def validate_source_manifest(manifest: dict) -> None:
    require(manifest["schema"] == "lx.polars.source-provenance.v1", "source manifest schema")
    archive = manifest["archive"]
    require(0 < archive["size_bytes"] < 10_000_000, "compressed size bound")
    require(0 < archive["expanded_size_bytes"] < 40_000_000, "expanded size bound")
    require(0 < archive["regular_files"] < 10_000, "archive file count bound")
    require(0 < archive["regular_file_bytes"] <= archive["expanded_size_bytes"], "archive file bytes bound")
    require(safe_relative(manifest["package"]["archive_root"]) and "/" not in manifest["package"]["archive_root"], "archive root")
    roles = manifest["selected_sources"]
    require(0 < len(roles) <= archive["regular_files"], "selected source count")
    paths = [row["path"] for row in roles]
    require(len(set(paths)) == len(paths) and all(safe_relative(path) for path in paths), "selected source paths")
    for row in roles:
        require(0 < row["size_bytes"] <= archive["expanded_size_bytes"], "selected source size")
        require(bool(re.fullmatch("[0-9a-f]{64}", row["sha256"])), "selected SHA-256 format")
        require(bool(re.fullmatch("[0-9a-f]{40}", row["git_blob_sha1"])), "selected Git blob SHA-1 format")
    require(sum(row["size_bytes"] for row in roles) <= archive["regular_file_bytes"], "selected source bytes bound")


def read_local(path: Path, expected_size: int) -> bytes:
    with path.open("rb") as stream:
        before = os.fstat(stream.fileno())
        require(stat.S_ISREG(before.st_mode) and before.st_size == expected_size, "local input must be exact-size regular file")
        data = stream.read(expected_size + 1)
        after = os.fstat(stream.fileno())
        require(
            (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns)
            == (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns),
            "local input changed during read",
        )
    require(len(data) == expected_size, "local input size mismatch")
    return data


class RejectRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise VerificationError("redirect refused for pinned public input")


def fetch_public(url: str, host: str, expected_size: int) -> bytes:
    parsed = urllib.parse.urlsplit(url)
    require(
        parsed.scheme == "https"
        and parsed.hostname == host
        and parsed.netloc == host
        and not parsed.query
        and not parsed.fragment,
        "invalid pinned public URL",
    )
    opener = urllib.request.build_opener(RejectRedirect())
    req = urllib.request.Request(
        url, headers={"User-Agent": "LX-source-provenance-verifier/1", "Accept-Encoding": "identity"}
    )
    with opener.open(req, timeout=60) as response:
        require(response.status == 200 and response.geturl() == url, "unexpected public response")
        length = response.headers.get("Content-Length")
        if length is not None:
            require(length.isdecimal() and int(length) == expected_size, "public content length mismatch")
        data = response.read(expected_size + 1)
    require(len(data) == expected_size, "public input size mismatch")
    return data


def verify_archive(data: bytes, manifest: dict, *, workspace: dict[str, bytes] | None = None) -> tuple[dict, dict[str, bytes]]:
    validate_source_manifest(manifest)
    contract = manifest["archive"]
    check_pin(data, contract["size_bytes"], contract["sha256"], "published sdist")
    require(hashlib.sha512(data).hexdigest() == contract["sha512"], "published sdist SHA-512 mismatch")
    require(hashlib.blake2b(data, digest_size=32).hexdigest() == contract["blake2b_256"], "published sdist BLAKE2b-256 mismatch")
    with gzip.GzipFile(fileobj=io.BytesIO(data), mode="rb") as compressed:
        expanded = compressed.read(contract["expanded_size_bytes"] + 1)
    check_pin(expanded, contract["expanded_size_bytes"], contract["expanded_sha256"], "expanded TAR")

    prefix = manifest["package"]["archive_root"] + "/"
    expected = {prefix + row["path"]: row for row in manifest["selected_sources"]}
    seen: set[str] = set()
    selected: dict[str, bytes] = {}
    file_bytes = 0
    modes: dict[str, int] = {}
    with tarfile.open(fileobj=io.BytesIO(expanded), mode="r:") as archive:
        for member in archive:
            name = member.name
            require(safe_relative(name) and name.startswith(prefix), "unexpected TAR member path")
            require(name not in seen, f"duplicate TAR member: {name}")
            seen.add(name)
            # This particular published inventory consists of regular files only.
            require(member.isfile() and not member.linkname, f"non-regular TAR member: {name}")
            require(0 <= member.size <= contract["expanded_size_bytes"], "TAR member size bound")
            file_bytes += member.size
            require(file_bytes <= contract["regular_file_bytes"], "TAR regular-file bytes exceeded")
            require(len(seen) <= contract["regular_files"], "TAR file count exceeded")
            row = expected.get(name)
            relative = name[len(prefix):]
            stage = manifest.get('workspace_stage', {})
            included = workspace is not None and (relative in stage.get('exact', []) or any(relative.startswith(p) for p in stage.get('prefixes', [])))
            if row is None and not included:
                continue
            if row is not None:
                require(member.size == row["size_bytes"], f"selected member size mismatch: {row['path']}")
            stream = archive.extractfile(member)
            require(stream is not None, f"cannot read selected member: {relative}")
            with stream:
                body = stream.read(member.size + 1)
            require(len(body) == member.size, f"member extent mismatch: {relative}")
            if included:
                workspace[relative] = body
            if row is None:
                continue
            check_pin(body, row["size_bytes"], row["sha256"], row["path"])
            require(git_blob_sha1(body) == row["git_blob_sha1"], f"Git blob mismatch: {row['path']}")
            mode = stat.S_IMODE(member.mode)
            if "normalized_mode" in row:
                require(mode == row["normalized_mode"], f"normalized TAR mode mismatch: {row['path']}")
            modes[row["path"]] = mode
            selected[row["path"]] = body
    require(len(seen) == contract["regular_files"], "TAR regular file count mismatch")
    require(file_bytes == contract["regular_file_bytes"], "TAR regular file byte count mismatch")
    require(set(selected) == {row["path"] for row in manifest["selected_sources"]}, "missing selected source")
    return {
        "source_archive_verified": True,
        "compressed_sha256": contract["sha256"],
        "expanded_sha256": contract["expanded_sha256"],
        "regular_files": len(seen),
        "regular_file_bytes": file_bytes,
        "selected_sources_verified": len(selected),
        "selected_source_bytes": sum(map(len, selected.values())),
        "selected_mode_counts": {oct(mode): sum(actual == mode for actual in modes.values()) for mode in sorted(set(modes.values()))},
        "extracted": False,
    }, selected


def verify_feature_facts(selected: dict[str, bytes], manifest: dict) -> dict:
    """Recheck fixed manifest/lock facts, not Cargo resolution or execution."""
    def toml(path: str) -> dict:
        return tomllib.loads(selected[path].decode("utf-8"))

    root = toml("py-polars/Cargo.toml")
    workspace = toml("Cargo.toml")["workspace"]["dependencies"]
    binding = toml("crates/polars-python/Cargo.toml")
    rust_toolchain = toml("py-polars/rust-toolchain.toml")
    lock = toml("Cargo.lock")["package"]
    target = manifest["target"]
    require(root["lib"]["crate-type"] == ["cdylib"], "published crate type differs")
    require(root["features"]["default"] == target["root_features_default"], "source default feature list differs")
    require(binding["features"]["default"] == target["polars_python_features_default"], "binding default feature list differs")
    require(len(binding["dependencies"]["polars"]["features"]) == target["base_polars_dependency_feature_count"], "binding base feature count differs")
    for name in ("polars", "polars-python", "polars-lazy", "polars-mem-engine"):
        require(workspace[name]["default-features"] is False, f"workspace feature default differs: {name}")
    require(rust_toolchain["toolchain"]["channel"] == "nightly-" + manifest["rust_toolchain"]["date"], "fixed nightly differs")
    by_key = {(row["name"], row["version"]): row for row in lock}
    for row in manifest["locked_dependencies"]:
        original = by_key.get((row["name"], row["version"]))
        require(original is not None and original["source"] == row["source"], f"locked dependency differs: {row['name']}")
        if "sha256" in row:
            require(original["checksum"] == row["sha256"], f"locked dependency checksum differs: {row['name']}")
    diff = manifest["release_tree_difference"]
    body = selected[diff["path"]]
    require(len(body) == diff["published_sdist_size_bytes"] != diff["release_tree_size_bytes"], "published/official release-tree distinction differs")
    require(git_blob_sha1(body) != diff["release_tree_git_blob_sha1"], "unexpected release-tree blob identity")
    return {
        "fixed_manifest_and_lock_facts_verified": True,
        "target": target["triple"],
        "stock_root_features": root["features"]["default"],
        "binding_base_polars_features": len(binding["dependencies"]["polars"]["features"]),
        "active_cargo_feature_resolution_verified": False,
        "native_build_verified": False,
        "strict_link_verified": False,
        "guest_original_verified": False,
    }


def verify_rust_manifest(data: bytes, manifest: dict) -> dict:
    contract = manifest["rust_toolchain"]
    check_pin(data, contract["manifest_size_bytes"], contract["manifest_sha256"], "official dated Rust distribution manifest")
    actual = tomllib.loads(data.decode("utf-8"))
    require(actual["date"] == contract["date"], "Rust distribution date differs")
    for row in contract["components"]:
        pkg = actual["pkg"][row["package"]]
        target = pkg["target"][row["target"]]
        require(pkg["version"] == row["version"], "Rust component version differs")
        require(target["available"] is True and target["xz_url"] == row["package_url"] and target["xz_hash"] == row["archive_sha256"], "Rust component metadata differs")
    require(sum(row["compressed_size_bytes"] for row in contract["components"] if row["required"]) == contract["required_compressed_bytes"], "required component size total differs")
    return {
        "official_rust_distribution_metadata_verified": True,
        "date": actual["date"],
        "selected_components": len(contract["components"]),
        "required_compressed_bytes": contract["required_compressed_bytes"],
        "toolchain_archives_downloaded": False,
        "toolchain_installed": False,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--archive", type=Path, help="verify an existing official sdist; use - for a bounded stdin stream")
    group.add_argument("--download", action="store_true", help="fetch only the exact public sdist, then verify")
    group.add_argument("--rust-manifest", type=Path, help="verify existing official dated Rust TOML metadata")
    group.add_argument("--download-rust-manifest", action="store_true", help="fetch only the dated Rust TOML, not component archives")
    args = parser.parse_args(argv)
    try:
        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        if args.rust_manifest or args.download_rust_manifest:
            contract = manifest["rust_toolchain"]
            body = (
                read_local(args.rust_manifest, contract["manifest_size_bytes"])
                if args.rust_manifest
                else fetch_public(contract["manifest_url"], "static.rust-lang.org", contract["manifest_size_bytes"])
            )
            result = verify_rust_manifest(body, manifest)
        else:
            contract = manifest["archive"]
            body = (
                (sys.stdin.buffer.read(contract["size_bytes"] + 1) if str(args.archive) == "-" else read_local(args.archive, contract["size_bytes"]))
                if args.archive
                else fetch_public(manifest["package"]["source_url"], "files.pythonhosted.org", contract["size_bytes"])
            )
            result, selected = verify_archive(body, manifest)
            result.update(verify_feature_facts(selected, manifest))
        print(json.dumps(result, sort_keys=True, separators=(",", ":")))
        return 0
    except (VerificationError, OSError, EOFError, tarfile.TarError, ValueError, KeyError) as exc:
        print(json.dumps({"verified": False, "error": str(exc)}, sort_keys=True), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
