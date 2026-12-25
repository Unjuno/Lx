import gzip
import hashlib
import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest
import verify_source as v

def fixture(names=None, symlink=False):
    names = names if names is not None else ["sample/source.cc"]
    source = b"exact synthetic fixture\n"
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w", format=tarfile.USTAR_FORMAT) as tar:
        root = tarfile.TarInfo("sample")
        root.type = tarfile.DIRTYPE
        tar.addfile(root)
        for name in names:
            i = tarfile.TarInfo(name)
            i.size = len(source)
            tar.addfile(i, io.BytesIO(source))
        if symlink:
            i = tarfile.TarInfo("sample/link")
            i.type = tarfile.SYMTYPE
            i.linkname = "source.cc"
            tar.addfile(i)
    raw = out.getvalue()
    payload = gzip.compress(raw, mtime=0)
    lock = {"schema":"lx.duckdb130.source-preflight/v1",
            "archive":{"name":"sample.tar.gz","size":len(payload),"sha256":v.sha(payload),
                       "sha512":hashlib.sha512(payload).hexdigest(),"tarBytes":len(raw),
                       "tarSHA256":v.sha(raw),"root":"sample","regularFiles":len(names),
                       "regularBytes":len(names)*len(source),"reportedDirectories":1},
            "anchors":[{"path":"source.cc","bytes":len(source),"sha256":v.sha(source),
                        "gitBlob":v.git_blob(source)}]}
    return payload, lock

class SourceVerifierTests(unittest.TestCase):
    def test_exact_fixture(self):
        b,l=fixture()
        r=v.verify_bytes(b,l)
        self.assertTrue(r["GO"])
        self.assertFalse(r["guest"])
        self.assertEqual(len(r["anchors"]),1)
    def test_archive_change(self):
        b,l=fixture()
        with self.assertRaises(ValueError):v.verify_bytes(b[:-1]+b"x",l)
    def test_anchor_change(self):
        b,l=fixture();l["anchors"][0]["gitBlob"]="0"*40
        with self.assertRaises(ValueError):v.verify_bytes(b,l)
    def test_traversal(self):
        b,l=fixture(["sample/../source.cc"])
        with self.assertRaises(ValueError):v.verify_bytes(b,l)
    def test_duplicate(self):
        b,l=fixture(["sample/source.cc","sample/source.cc"])
        with self.assertRaises(ValueError):v.verify_bytes(b,l)
    def test_symlink(self):
        b,l=fixture(symlink=True)
        with self.assertRaises(ValueError):v.verify_bytes(b,l)
    def test_extra_gzip(self):
        b,l=fixture()
        with self.assertRaises(ValueError):v.expand(b+b,l["archive"]["tarBytes"])
    def test_stable_file_and_symlink(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d).resolve()/"file"
            p.write_bytes(b"fixture")
            self.assertEqual(v.read_named(p,9),b"fixture")
            link=p.with_name("link")
            link.symlink_to(p)
            with self.assertRaises(ValueError):v.read_named(link,9)
    def test_public_lock(self):
        l=json.loads(v.LOCK.read_text())
        self.assertEqual(l["archive"]["size"],11617648)
        self.assertEqual(l["archive"]["regularFiles"],4895)
        self.assertEqual(len(l["anchors"]),7)
        self.assertEqual(len({r["path"] for r in l["anchors"]}),7)

if __name__ == "__main__":
    unittest.main()
