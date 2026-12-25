import gzip
import hashlib
import importlib.util
import io
import json
import os
import pathlib
import tarfile
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("verify_target_preflight", HERE / "verify-target-preflight.py")
V = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(V)

def fixture_archive(names=None, special=None):
    names = names if names is not None else ["demo-1.0.0/src/lib.rs"]
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w") as tf:
        for name in names:
            m = tarfile.TarInfo(name)
            m.mode = 0o644
            if special:
                m.type = special
                m.linkname = "../outside"
                tf.addfile(m)
            else:
                m.size = 3
                tf.addfile(m, io.BytesIO(b"abc"))
    raw = out.getvalue()
    return gzip.compress(raw, mtime=0), len(raw)

def manifest_for(body, expanded, count=1, regular=3):
    h = hashlib.sha256(body).hexdigest()
    return {"candidate_registry": [["demo", "1.0.0", h, len(body)]],
            "candidate_registry_checksum_roster_pin": V.pin(V.canonical([["demo", "1.0.0", V.REGISTRY, h]])),
            "limits": {"per_archive_bytes": 20000000, "expanded_bytes": 1500000000,
                       "members_per_archive": 100000, "total_members": 1000000},
            "observed_cache": {"archives": 1, "compressed_bytes": len(body), "expanded_bytes": expanded,
                               "logical_members": count, "regular_bytes": regular}}

def fixture_graph():
    body, expanded = fixture_archive()
    manifest = manifest_for(body, expanded)
    h = manifest["candidate_registry"][0][2]
    raw_lock = ('version = 4\n\n[[package]]\nname = "demo"\nversion = "1.0.0"\n'
                'source = "' + V.REGISTRY + '"\nchecksum = "' + h + '"\n'
                '\n[[package]]\nname = "py-polars"\nversion = "1.30.0"\n').encode()
    manifest["alternate_lock"] = {"pin": V.pin(raw_lock), "packages": 2, "registry_packages": 1}
    profile = {"name": "release", "opt_level": "3", "panic": "unwind"}
    child = {"pkg_id": "demo 1.0.0 (" + V.REGISTRY + ")",
             "target": {"name": "demo", "kind": ["lib"], "crate_types": ["lib"],
                        "src_path": "/cargo-fixture/registry/src/index.crates.io-1949cf8c6b5b557f/demo-1.0.0/src/lib.rs"},
             "platform": V.TARGET, "mode": "build", "profile": profile, "features": [], "dependencies": []}
    root = {"pkg_id": "py-polars 1.30.0 (path+file:///workspace-fixture/py-polars)",
            "target": {"name": "polars", "kind": ["staticlib"], "crate_types": ["staticlib"],
                       "src_path": "/workspace-fixture/py-polars/src/lib.rs"},
            "platform": V.TARGET, "mode": "build", "profile": profile, "features": ["object"],
            "dependencies": [{"index": 0, "extern_crate_name": "demo", "public": False, "noprelude": False}]}
    data = {"version": 1, "roots": [1], "units": [child, root]}
    normalized, counts = V.normalize_graph(V.canonical(data), raw_lock, "/workspace-fixture", "/cargo-fixture", manifest)
    manifest["observed_unit_graph"] = {"counts": counts, "semantic_pin": V.pin(V.canonical(normalized))}
    return data, raw_lock, manifest

class TargetPreflightTests(unittest.TestCase):
    def cache(self, archive, manifest, extra=None):
        with tempfile.TemporaryDirectory() as p:
            p = pathlib.Path(p)
            (p / "demo-1.0.0.crate").write_bytes(archive)
            if extra:
                (p / extra).write_bytes(b"")
            return V.verify_cache(manifest, str(p))

    def test_valid_cache(self):
        body, expanded = fixture_archive()
        out = self.cache(body, manifest_for(body, expanded))
        self.assertEqual(out["status"], "GO")
        self.assertEqual(out["archives"], 1)
        self.assertFalse(out["source_extraction"])

    def test_wrong_checksum(self):
        body, expanded = fixture_archive()
        manifest = manifest_for(body, expanded)
        manifest["candidate_registry"][0][2] = "0" * 64
        manifest["candidate_registry_checksum_roster_pin"] = V.pin(V.canonical([["demo", "1.0.0", V.REGISTRY, "0" * 64]]))
        with self.assertRaises(V.Hold):
            self.cache(body, manifest)

    def test_path_traversal(self):
        body, expanded = fixture_archive(["demo-1.0.0/../escape"])
        with self.assertRaises(V.Hold):
            self.cache(body, manifest_for(body, expanded))

    def test_symlink_member(self):
        body, expanded = fixture_archive(special=tarfile.SYMTYPE)
        with self.assertRaises(V.Hold):
            self.cache(body, manifest_for(body, expanded, regular=0))

    def test_duplicate_member(self):
        body, expanded = fixture_archive(["demo-1.0.0/x", "demo-1.0.0/x"])
        with self.assertRaises(V.Hold):
            self.cache(body, manifest_for(body, expanded, count=2, regular=6))

    def test_aggregate_expansion(self):
        body, expanded = fixture_archive()
        manifest = manifest_for(body, expanded)
        manifest["limits"]["expanded_bytes"] = 512
        with self.assertRaises(V.Hold):
            self.cache(body, manifest)

    def test_member_limit(self):
        body, expanded = fixture_archive(["demo-1.0.0/x", "demo-1.0.0/y"])
        manifest = manifest_for(body, expanded, count=2, regular=6)
        manifest["limits"]["total_members"] = 1
        with self.assertRaises(V.Hold):
            self.cache(body, manifest)

    def test_extra_archive(self):
        body, expanded = fixture_archive()
        with self.assertRaises(V.Hold):
            self.cache(body, manifest_for(body, expanded), "extra.crate")

    def test_roster_tamper(self):
        body, expanded = fixture_archive()
        manifest = manifest_for(body, expanded)
        manifest["candidate_registry_checksum_roster_pin"] = [0, "0" * 64]
        with self.assertRaises(V.Hold):
            self.cache(body, manifest)

    def test_absolute_manifest_ceiling(self):
        body, expanded = fixture_archive()
        manifest = manifest_for(body, expanded)
        manifest["limits"]["expanded_bytes"] = 1500000001
        with self.assertRaises(V.Hold):
            self.cache(body, manifest)

    def test_boolean_manifest_cap(self):
        body, expanded = fixture_archive()
        manifest = manifest_for(body, expanded)
        manifest["limits"]["members_per_archive"] = True
        with self.assertRaises(V.Hold):
            self.cache(body, manifest)

    def test_fifo_and_symlink(self):
        with tempfile.TemporaryDirectory() as root:
            p = pathlib.Path(root)
            (p / "regular").write_bytes(b"ok")
            (p / "link").symlink_to(p / "regular")
            os.mkfifo(p / "fifo")
            self.assertEqual(V.read_small(str(p / "regular"), 10), b"ok")
            for role in ("link", "fifo"):
                with self.assertRaises((V.Hold, OSError)):
                    V.read_small(str(p / role), 10)

    def graph(self, data, lock, manifest):
        return V.verify_graph(V.canonical(data), lock, "/workspace-fixture", "/cargo-fixture", manifest)

    def test_valid_graph(self):
        data, lock, manifest = fixture_graph()
        out = self.graph(data, lock, manifest)
        self.assertEqual(out["units"], 2)
        self.assertEqual(out["registry_packages"], 1)
        self.assertFalse(out["source_compilation"])

    def test_reordered_graph_semantic(self):
        data, lock, manifest = fixture_graph()
        data["units"].reverse()
        data["roots"] = [0]
        data["units"][0]["dependencies"][0]["index"] = 1
        self.assertEqual(self.graph(data, lock, manifest)["status"], "GO")

    def test_root_wrong_type(self):
        data, lock, manifest = fixture_graph()
        data["units"][1]["target"]["crate_types"] = ["cdylib"]
        with self.assertRaises(V.Hold):
            self.graph(data, lock, manifest)

    def test_edge_index_out_of_bounds(self):
        data, lock, manifest = fixture_graph()
        data["units"][1]["dependencies"][0]["index"] = 2
        with self.assertRaises(V.Hold):
            self.graph(data, lock, manifest)

    def test_wrong_registry(self):
        data, lock, manifest = fixture_graph()
        data["units"][0]["pkg_id"] = "demo 1.0.0 (registry+https://example.invalid/index)"
        with self.assertRaises(V.Hold):
            self.graph(data, lock, manifest)

    def test_wrong_source_role(self):
        data, lock, manifest = fixture_graph()
        data["units"][0]["target"]["src_path"] = "/cargo-fixture/registry/src/index.crates.io-1949cf8c6b5b557f/other/src.rs"
        with self.assertRaises(V.Hold):
            self.graph(data, lock, manifest)

    def test_unsafe_source_path(self):
        data, lock, manifest = fixture_graph()
        data["units"][1]["target"]["src_path"] = "/workspace-fixture/py-polars/../outside.rs"
        with self.assertRaises(V.Hold):
            self.graph(data, lock, manifest)

    def test_lock_changed(self):
        data, lock, manifest = fixture_graph()
        with self.assertRaises(V.Hold):
            self.graph(data, lock + b"\n", manifest)

    def test_feature_changed(self):
        data, lock, manifest = fixture_graph()
        data["units"][0]["features"] = ["extra"]
        with self.assertRaises(V.Hold):
            self.graph(data, lock, manifest)

    def test_duplicate_json_key(self):
        with self.assertRaises(V.Hold):
            V.unique_json(b'{"same": 1, "same": 2}')

if __name__ == "__main__":
    unittest.main()
