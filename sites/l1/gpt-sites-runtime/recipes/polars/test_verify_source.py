"""Offline unit tests for the portable source verifier (synthetic fixtures)."""

import gzip
import hashlib
import importlib.util
import io
from pathlib import Path
import tarfile
import unittest


SPEC = importlib.util.spec_from_file_location("verify_polars_source", Path(__file__).with_name("verify-source.py"))
VERIFY = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VERIFY)


def fixture(entries, selected=None):
    """Build a small, explicitly synthetic TAR and matching test contract."""
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w", format=tarfile.USTAR_FORMAT) as archive:
        for name, body, kind in entries:
            item = tarfile.TarInfo(name)
            item.mode = 0o644
            item.type = kind
            if kind == tarfile.REGTYPE:
                item.size = len(body)
                archive.addfile(item, io.BytesIO(body))
            else:
                item.linkname = "target"
                archive.addfile(item)
    expanded = buffer.getvalue()
    compressed = gzip.compress(expanded, mtime=0)
    if selected is None:
        selected = [name for name, body, kind in entries if kind == tarfile.REGTYPE]
    roles = [
        {
            "path": name.split("/", 1)[1],
            "size_bytes": len(body),
            "sha256": hashlib.sha256(body).hexdigest(),
            "git_blob_sha1": VERIFY.git_blob_sha1(body),
            "normalized_mode": 0o644,
        }
        for name, body, kind in entries
        if name in selected and kind == tarfile.REGTYPE
    ]
    contract = {
        "schema": "lx.polars.source-provenance.v1",
        "package": {"archive_root": "fixture"},
        "archive": {
            "size_bytes": len(compressed),
            "sha256": hashlib.sha256(compressed).hexdigest(),
            "sha512": hashlib.sha512(compressed).hexdigest(),
            "blake2b_256": hashlib.blake2b(compressed, digest_size=32).hexdigest(),
            "expanded_size_bytes": len(expanded),
            "expanded_sha256": hashlib.sha256(expanded).hexdigest(),
            "regular_files": len(entries),
            "regular_file_bytes": sum(len(body) for _, body, kind in entries if kind == tarfile.REGTYPE),
        },
        "selected_sources": roles,
    }
    return compressed, contract


class SourceVerifierTests(unittest.TestCase):
    def test_exact_small_archive(self):
        data, contract = fixture([
            ("fixture/a", b"alpha", tarfile.REGTYPE),
            ("fixture/b", b"beta", tarfile.REGTYPE),
        ], ["fixture/a"])
        out, selected = VERIFY.verify_archive(data, contract)
        self.assertEqual(out["selected_sources_verified"], 1)
        self.assertEqual(out["regular_files"], 2)
        self.assertEqual(selected, {"a": b"alpha"})
        self.assertFalse(out["extracted"])

    def test_reject_compressed_tamper(self):
        data, contract = fixture([("fixture/a", b"alpha", tarfile.REGTYPE)])
        changed = data[:-1] + bytes([data[-1] ^ 1])
        with self.assertRaisesRegex(VERIFY.VerificationError, "SHA-256"):
            VERIFY.verify_archive(changed, contract)

    def test_reject_wrong_selected_git_identity(self):
        data, contract = fixture([("fixture/a", b"alpha", tarfile.REGTYPE)])
        contract["selected_sources"][0]["git_blob_sha1"] = "0" * 40
        with self.assertRaisesRegex(VERIFY.VerificationError, "Git blob"):
            VERIFY.verify_archive(data, contract)

    def test_reject_duplicate_tar_path(self):
        data, contract = fixture([
            ("fixture/a", b"alpha", tarfile.REGTYPE),
            ("fixture/a", b"alpha", tarfile.REGTYPE),
        ])
        contract["selected_sources"] = contract["selected_sources"][:1]
        with self.assertRaisesRegex(VERIFY.VerificationError, "duplicate TAR member"):
            VERIFY.verify_archive(data, contract)

    def test_reject_traversal_even_when_archive_hash_is_correct(self):
        data, contract = fixture([
            ("fixture/a", b"alpha", tarfile.REGTYPE),
            ("fixture/../outside", b"beta", tarfile.REGTYPE),
        ], ["fixture/a"])
        with self.assertRaisesRegex(VERIFY.VerificationError, "unexpected TAR member path"):
            VERIFY.verify_archive(data, contract)

    def test_reject_symlink_even_when_archive_hash_is_correct(self):
        data, contract = fixture([
            ("fixture/a", b"alpha", tarfile.REGTYPE),
            ("fixture/link", b"", tarfile.SYMTYPE),
        ], ["fixture/a"])
        with self.assertRaisesRegex(VERIFY.VerificationError, "non-regular TAR member"):
            VERIFY.verify_archive(data, contract)

    def test_reject_wrong_expanded_pin(self):
        data, contract = fixture([("fixture/a", b"alpha", tarfile.REGTYPE)])
        contract["archive"]["expanded_sha256"] = "0" * 64
        with self.assertRaisesRegex(VERIFY.VerificationError, "expanded TAR"):
            VERIFY.verify_archive(data, contract)

    def test_reject_wrong_mode(self):
        data, contract = fixture([("fixture/a", b"alpha", tarfile.REGTYPE)])
        contract["selected_sources"][0]["normalized_mode"] = 0o755
        with self.assertRaisesRegex(VERIFY.VerificationError, "normalized TAR mode"):
            VERIFY.verify_archive(data, contract)

    def test_reject_missing_selected_member(self):
        data, contract = fixture([("fixture/a", b"alpha", tarfile.REGTYPE)])
        contract["selected_sources"][0]["path"] = "missing"
        with self.assertRaisesRegex(VERIFY.VerificationError, "missing selected source"):
            VERIFY.verify_archive(data, contract)

    def test_fixed_rust_manifest_metadata(self):
        body = b'''date = "2025-04-19"
[pkg.rustc]
version = "example"
[pkg.rustc.target.x86_64-unknown-linux-gnu]
available = true
xz_url = "https://static.rust-lang.org/example.tar.xz"
xz_hash = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
'''
        contract = {
            "rust_toolchain": {
                "manifest_size_bytes": len(body),
                "manifest_sha256": hashlib.sha256(body).hexdigest(),
                "date": "2025-04-19",
                "required_compressed_bytes": 42,
                "components": [{
                    "package": "rustc",
                    "target": "x86_64-unknown-linux-gnu",
                    "version": "example",
                    "package_url": "https://static.rust-lang.org/example.tar.xz",
                    "archive_sha256": "a" * 64,
                    "compressed_size_bytes": 42,
                    "required": True,
                }],
            },
        }
        out = VERIFY.verify_rust_manifest(body, contract)
        self.assertTrue(out["official_rust_distribution_metadata_verified"])
        self.assertFalse(out["toolchain_archives_downloaded"])
        contract["rust_toolchain"]["components"][0]["archive_sha256"] = "b" * 64
        with self.assertRaisesRegex(VERIFY.VerificationError, "component metadata"):
            VERIFY.verify_rust_manifest(body, contract)


if __name__ == "__main__":
    unittest.main()
