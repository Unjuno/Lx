"""Synthetic offline tests for private staging; no real toolchain or downloads."""

import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import stat
import tarfile
import tempfile
import unittest

import test_verify_source as src

_SPEC = importlib.util.spec_from_file_location("lx_polars_stage", Path(__file__).with_name("stage-inputs.py"))
STAGE = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(STAGE)


def workspace_fixture():
    data, contract = src.fixture([
        ("fixture/Cargo.toml", b"root", tarfile.REGTYPE),
        ("fixture/crates/a/Cargo.toml", b"member", tarfile.REGTYPE),
        ("fixture/crates/a/src/lib.rs", b"genuine synthetic test", tarfile.REGTYPE),
        ("fixture/docs/manual", b"excluded", tarfile.REGTYPE),
    ], ["fixture/Cargo.toml", "fixture/crates/a/Cargo.toml"])
    contract["workspace_stage"] = {
        "prefixes": ["crates/"], "exact": ["Cargo.toml"],
        "regular_files": 3, "regular_file_bytes": 32,
        "omitted_regular_files": 1,
    }
    # Derive synthetic byte total rather than declaring it for real Polars.
    contract["workspace_stage"]["regular_file_bytes"] = sum(map(len, (b"root", b"member", b"genuine synthetic test")))
    return data, contract


def rust_fixture(*, manifest_path="bin/compiler", duplicate=False, link=False):
    root, component = "fixture-rust", "rust"
    names = [(root + "/components", b"rust\n", 0o644),
             (root + "/rust/manifest.in", ("file:" + manifest_path + "\n").encode(), 0o644),
             (root + "/rust/bin/compiler", b"synthetic not executable code", 0o755)]
    b = io.BytesIO()
    with tarfile.open(fileobj=b, mode="w:xz") as t:
        d = tarfile.TarInfo(root)
        d.type, d.mode = tarfile.DIRTYPE, 0o755
        t.addfile(d)
        for filename, body, mode in names:
            h = tarfile.TarInfo(filename)
            h.size, h.mode = len(body), mode
            t.addfile(h, io.BytesIO(body))
        if duplicate:
            h = tarfile.TarInfo(names[-1][0])
            h.size, h.mode = len(names[-1][1]), 0o755
            t.addfile(h, io.BytesIO(names[-1][1]))
        if link:
            h = tarfile.TarInfo(root + "/bad")
            h.type, h.linkname = tarfile.SYMTYPE, "../../outside"
            t.addfile(h)
    data = b.getvalue()
    archive_name = "fixture.tar.xz"
    manifest = {"rust_toolchain": {"components": [{
        "required": True, "package_url": "https://example.invalid/" + archive_name,
        "archive_sha256": hashlib.sha256(data).hexdigest(), "compressed_size_bytes": len(data),
    }]}}
    pin = lambda x: [len(x), hashlib.sha256(x).hexdigest()]
    payload = {
        "schema": "lx.polars.rust-payload.v1",
        "selectedFiles": 1, "selectedBytes": len(names[-1][1]), "executableFiles": 1,
        "archives": [{"name": archive_name, "root": root, "components": [component],
            "types": {"dir": 1, "file": 3}, "memberCount": 4,
            "expandedRegularBytes": sum(len(x[1]) for x in names),
            "controls": [[x[0], pin(x[1])] for x in names[:2]]}],
        "roleFields": ["archive", "member", "destination", "source_mode", "size_bytes", "sha256"],
        "roles": [[archive_name, names[-1][0], "bin/compiler", 0o755, *pin(names[-1][1])]],
    }
    return archive_name, data, manifest, payload


class WorkspaceStageTests(unittest.TestCase):
    def test_real_selector_and_private_output(self):
        data, contract = workspace_fixture()
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / "fresh"
            receipt = STAGE.stage_workspace(data, contract, out)
            self.assertEqual(receipt["workspace_files"], 3)
            self.assertEqual(stat.S_IMODE(out.stat().st_mode), 0o700)
            self.assertEqual(stat.S_IMODE((out / "workspace/Cargo.toml").stat().st_mode), 0o600)
            self.assertEqual((out / "workspace/crates/a/src/lib.rs").read_bytes(), b"genuine synthetic test")
            self.assertFalse((out / "workspace/docs").exists())
            self.assertEqual(json.loads((out / "receipt.json").read_text()), receipt)
            self.assertFalse(receipt["native_build"])
            with self.assertRaises(FileExistsError):
                STAGE.stage_workspace(data, contract, out)

    def test_tamper_before_output(self):
        data, contract = workspace_fixture()
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / "fresh"
            with self.assertRaises(STAGE.VERIFY.VerificationError):
                STAGE.stage_workspace(data[:-1] + bytes([data[-1] ^ 1]), contract, out)
            self.assertFalse(out.exists())

    def test_bad_workspace_count(self):
        data, contract = workspace_fixture()
        contract["workspace_stage"]["regular_files"] = 4
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / "fresh"
            with self.assertRaisesRegex(STAGE.VERIFY.VerificationError, "workspace file count"):
                STAGE.stage_workspace(data, contract, out)
            self.assertFalse(out.exists())

    def test_symlink_output_parent_rejected(self):
        data, contract = workspace_fixture()
        with tempfile.TemporaryDirectory() as temp:
            t = Path(temp)
            (t / "real").mkdir()
            (t / "link").symlink_to(t / "real", target_is_directory=True)
            with self.assertRaisesRegex(STAGE.VERIFY.VerificationError, "unsafe output parent"):
                STAGE.stage_workspace(data, contract, t / "link" / "fresh")


class RustStageTests(unittest.TestCase):
    def stage(self, fixture, bad_regex=None):
        name, data, manifest, payload = fixture
        with tempfile.TemporaryDirectory() as temp:
            t = Path(temp)
            (t / name).write_bytes(data)
            out = t / "fresh"
            if bad_regex:
                with self.assertRaisesRegex(STAGE.VERIFY.VerificationError, bad_regex):
                    STAGE.stage_toolchain(t, manifest, payload, out)
                self.assertFalse((out / "receipt.json").exists())
            else:
                receipt = STAGE.stage_toolchain(t, manifest, payload, out)
                self.assertEqual((out / "prefix/bin/compiler").read_bytes(), b"synthetic not executable code")
                self.assertEqual(stat.S_IMODE((out / "prefix/bin/compiler").stat().st_mode), 0o700)
                self.assertFalse(receipt["tool_execution"])
                self.assertFalse(receipt["global_install"])
                self.assertEqual(receipt["selected_files"], 1)
                self.assertEqual(json.loads((out / "receipt.json").read_text()), receipt)

    def test_exact_component(self):
        self.stage(rust_fixture())

    def test_manifest_role_mismatch(self):
        self.stage(rust_fixture(manifest_path="bin/other"), "installer manifest role mismatch")

    def test_duplicate_member(self):
        self.stage(rust_fixture(duplicate=True), "unsafe or duplicate")

    def test_symlink_rejected(self):
        self.stage(rust_fixture(link=True), "unsupported Rust TAR entry")

    def test_member_digest_mismatch(self):
        name, data, manifest, payload = rust_fixture()
        payload["roles"][0][-1] = "0" * 64
        self.stage((name, data, manifest, payload), "SHA-256 mismatch")

    def test_fifo_input_rejected_without_blocking(self):
        name, data, manifest, payload = rust_fixture()
        with tempfile.TemporaryDirectory() as temp:
            t = Path(temp)
            os.mkfifo(t / name)
            with self.assertRaisesRegex(STAGE.VERIFY.VerificationError, "input file size/type"):
                STAGE.stage_toolchain(t, manifest, payload, t / "fresh")
            self.assertFalse((t / "fresh/receipt.json").exists())

    def test_no_overwrite_symlink_archive(self):
        name, data, manifest, payload = rust_fixture()
        with tempfile.TemporaryDirectory() as temp:
            t = Path(temp)
            (t / "source").write_bytes(data)
            (t / name).symlink_to(t / "source")
            with self.assertRaises(OSError):
                STAGE.stage_toolchain(t, manifest, payload, t / "fresh")
            self.assertFalse((t / "fresh/receipt.json").exists())


if __name__ == "__main__":
    unittest.main()
