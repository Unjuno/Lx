"""Local source-integrity tests using real Git objects and no network/build."""
import gzip
import io
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile
import unittest
from unittest.mock import patch

try:
    import upstream_source as source
except ModuleNotFoundError as error:
    if error.name != "upstream_source":
        raise
    source = None


class FullTreeTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(source, "official Git tree verifier is not implemented")
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.base = Path(t.name)
        self.git = self.base / "tree"
        self.git.mkdir()
        self.cmd("init", "-q", "--object-format=sha1")
        (self.git / "dir").mkdir()
        (self.git / "dir=a,b").mkdir()
        long = self.git / ("p" * 110)
        long.mkdir()
        (long / "empty.txt").write_bytes(b"")
        (self.git / "dira").write_bytes(b"\x00\xce\xbd\n")
        (self.git / "dir" / "source").write_bytes(b"abc\n")
        x = self.git / "dir=a,b" / "tool"
        x.write_bytes(b"#!/bin/sh\n")
        x.chmod(0o755)
        (self.git / "dir" / "alias").symlink_to("../dira")
        self.cmd("add", "--all")
        self.cmd("-c", "user.name=fixture", "-c", "user.email=fixture@localhost",
                 "commit", "--quiet", "--no-gpg-sign", "-m", "fixed tree")
        self.commit = self.cmd("rev-parse", "HEAD").decode().strip()
        self.tree = self.cmd("rev-parse", "HEAD^{tree}").decode().strip()
        self.prefix = "Owner-project"
        self.raw = self.cmd("archive", "--format=tar", "--prefix="+self.prefix+"-"+self.commit[:7]+"/", "HEAD")

    def cmd(self, *args):
        return subprocess.check_output(["git", "-C", str(self.git), "-c", "core.autocrlf=false",
                                        "-c", "core.filemode=true", *args],
            env={**os.environ, "GIT_CONFIG_NOSYSTEM":"1", "GIT_CONFIG_GLOBAL":os.devnull},
            stdin=subprocess.DEVNULL)

    def pack(self, raw):
        p = self.base / "source.tar.gz"
        p.write_bytes(gzip.compress(raw, mtime=0))
        return p

    def transform(self, selector):
        out = io.BytesIO()
        with tarfile.open(fileobj=io.BytesIO(self.raw), mode="r:") as a:
            with tarfile.open(fileobj=out, mode="w", format=tarfile.PAX_FORMAT,
                              pax_headers={"comment": self.commit}) as b:
                for item in a:
                    f = a.extractfile(item) if item.isreg() else None
                    data = f.read() if f else None
                    for member, payload in selector(item, data):
                        b.addfile(member, io.BytesIO(payload) if payload is not None else None)
        return out.getvalue()

    def scan(self, raw=None, **kwargs):
        return source.scan(self.pack(self.raw if raw is None else raw),
             commit=kwargs.get("commit", self.commit),
             tree=kwargs.get("tree", self.tree), prefix=self.prefix)

    def test_git_archive_matches_independent_git_root_and_preserves_modes(self):
        receipt, leaves = self.scan()
        self.assertEqual(receipt["git_tree"], self.tree)
        self.assertEqual(receipt["files_by_git_mode"], {"100644":3,"100755":1,"120000":1})
        self.assertEqual(receipt["tree_directories"], 3)
        self.assertEqual(leaves["dir/alias"], (b"120000", b"../dira"))
        snap = self.base / "staged.tgz"
        source.repack_verified(snap, leaves, self.commit)
        with tarfile.open(snap) as tar:
            self.assertEqual(tar.pax_headers["comment"], self.commit)
            members = [x for x in tar if not x.isdir()]
            self.assertEqual(len(members),4)
            self.assertFalse(any(x.issym() or x.islnk() for x in members))
            tool = next(x for x in members if x.name.endswith("/dir=a,b/tool"))
            self.assertTrue(tool.mode & 0o100)
            self.assertEqual(tar.extractfile(tool).read(),b"#!/bin/sh\n")

    def test_same_commit_name_cannot_hide_wrong_bytes_or_wrong_blob_mode(self):
        def alter_data(item, data):
            return [(item, b"xyz\n" if item.name.endswith("/dir/source") else data)]
        def alter_mode(item, data):
            if item.name.endswith("/dir=a,b/tool"):
                item.mode = 0o644
            return [(item,data)]
        for attack in (alter_data, alter_mode):
            with self.assertRaisesRegex(ValueError, "entire Git tree"):
                self.scan(self.transform(attack))

    def test_missing_and_duplicate_paths_do_not_pass_even_if_commit_metadata_matches(self):
        def missing(item, data):
            return [] if item.name.endswith("/dir/source") else [(item,data)]
        def duplicate(item, data):
            return [(item,data)] * (2 if item.name.endswith("/dir/source") else 1)
        with self.assertRaisesRegex(ValueError, "entire Git tree"):
            self.scan(self.transform(missing))
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.scan(self.transform(duplicate))

    def test_empty_directory_and_wrong_commit_refuse_before_repack(self):
        def extra(item, data):
            if item.name.endswith("/dir/source"):
                empty = tarfile.TarInfo(item.name + "-untracked-dir")
                empty.type = tarfile.DIRTYPE
                empty.mode = 0o755
                return [(item,data),(empty,None)]
            return [(item,data)]
        with self.assertRaisesRegex(ValueError, "untracked directory"):
            self.scan(self.transform(extra))
        with self.assertRaisesRegex(ValueError, "archive commit"):
            self.scan(commit="0"*40)

    def test_source_chain_is_bound_to_official_repo_and_full_commit(self):
        self.assertTrue(source.endpoint(source.URL))
        canonical = f"https://codeload.github.com/{source.REPO}/legacy.tar.gz/{source.COMMIT}"
        self.assertTrue(source.endpoint(canonical))
        for wrong in (canonical.replace(source.COMMIT, "v0.1.7"),
                      canonical.replace("/wasiverse/", "/wasi-python/"),
                      canonical.replace("codeload.github.com", "github.com"), canonical+"?x=1"):
            self.assertFalse(source.endpoint(wrong))

    def test_changed_envelope_refused_by_cold_consumer_even_with_same_git_tree(self):
        submitted = self.pack(self.raw)
        first, _ = source.scan(submitted, commit=self.commit, tree=self.tree, prefix=self.prefix)
        import json
        (self.base / source.RECEIPT).write_text(json.dumps(first))
        submitted.write_bytes(gzip.compress(self.raw, mtime=1))
        second, leaves = source.scan(submitted, commit=self.commit, tree=self.tree, prefix=self.prefix)
        self.assertEqual(first["git_tree"], second["git_tree"])
        self.assertNotEqual(first["archive_sha256"], second["archive_sha256"])
        with patch.object(source, "official", return_value=(second, leaves)):
            with self.assertRaisesRegex(ValueError, "same gated archive envelope"):
                source.stage(submitted, self.base, self.base / "unavailable", self.base / "workbench",
                             public_recovery_view=self.base / source.ODE_RECOVERY_VIEW)
        self.assertFalse((self.base / "workbench").exists())

    def test_symlink_is_hashed_as_literal_text_not_dereferenced(self):
        def altered_link(item, data):
            if item.issym():
                item.linkname = "../alternate"
            return [(item,data)]
        with self.assertRaisesRegex(ValueError, "entire Git tree"):
            self.scan(self.transform(altered_link))


if __name__ == "__main__":
    unittest.main()
