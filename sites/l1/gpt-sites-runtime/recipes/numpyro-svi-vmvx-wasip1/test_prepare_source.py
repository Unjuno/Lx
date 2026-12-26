"""Tiny stdlib-only tests. No actual scientific package import or compiler."""
import ast
import base64
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
import warnings
import zipfile

PACKAGE = Path(__file__).parent
SPEC = importlib.util.spec_from_file_location("numpyro_preflight", PACKAGE / "prepare_source.py")
preflight = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(preflight)

LIMITS = {"entryCount": 32, "expandedBytes": 65536,
          "memberBytes": 65536, "metadataBytes": 16384}


def pin(b):
    return hashlib.sha256(b).hexdigest()


def record_hash(b):
    return "sha256=" + base64.urlsafe_b64encode(hashlib.sha256(b).digest()).rstrip(b"=").decode()


def source_fixture(root):
    data = {"numpyro/__init__.py": b"# public fixture\n",
            "numpyro/infer/svi.py": b"def fixture(): return 1\n"}
    rows = []
    for name, body in sorted(data.items()):
        p = root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(body)
        rows.append({"path": name, "git": preflight.git_blob(body),
                     "bytes": len(body), "mode": "100644"})
    spec = {"rows": rows, "sourceFiles": len(rows),
            "sourceBytes": sum(len(x) for x in data.values()),
            "packageTree": preflight.git_tree({r["path"]: r["git"] for r in rows}),
            "selectedSHA": [{"path": rows[0]["path"], "git": rows[0]["git"],
                             "pin": [rows[0]["bytes"], pin(data[rows[0]["path"]])]}]}
    return spec, data


def wheel_fixture(root, mutation=None):
    name = "fixture_pkg-1.0-py3-none-any.whl"
    dist = "fixture_pkg-1.0.dist-info"
    files = {
        "fixture_pkg/__init__.py": b"# never import this wheel\n",
        dist + "/METADATA": b"Metadata-Version: 2.1\nName: fixture-pkg\nVersion: 1.0\n\n",
        dist + "/WHEEL": b"Wheel-Version: 1.0\nRoot-Is-Purelib: true\nTag: py3-none-any\n",
    }
    record = "".join(f"{n},{record_hash(b)},{len(b)}\n" for n, b in sorted(files.items()))
    record += dist + "/RECORD,,\n"
    if mutation == "record":
        record = record.replace(record_hash(files["fixture_pkg/__init__.py"]),
                                "sha256=" + "A" * 43)
    files[dist + "/RECORD"] = record.encode()
    archive = io.BytesIO()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as z:
            for n, b in files.items():
                z.writestr(n, b)
            if mutation == "duplicate":
                z.writestr("fixture_pkg/__init__.py", b"duplicate")
            elif mutation == "traversal":
                z.writestr("../outside", b"unsafe")
            elif mutation == "symlink":
                info = zipfile.ZipInfo("link")
                info.create_system = 3
                info.external_attr = (0o120777 << 16)
                z.writestr(info, b"../outside")
    raw = archive.getvalue()
    p = root / name
    p.write_bytes(raw)
    row = {"name": "fixture-pkg", "version": "1.0", "filename": name,
           "bytes": len(raw), "sha256": pin(raw),
           "url": "https://files.pythonhosted.org/packages/fixture/" + name,
           "coreMetadataSha256": pin(files[dist + "/METADATA"]),
           "module": "fixture_pkg", "kind": "pure"}
    return p, row, raw


class SourcePreflightTests(unittest.TestCase):
    def test_exact_public_profile_and_dormant_source(self):
        p = preflight.read_profile()
        self.assertEqual(p["numpyro"]["sourceFiles"], 87)
        self.assertEqual(p["numpyro"]["sourceBytes"], 1366075)
        self.assertEqual(len(p["host"]["wheels"]), 10)
        self.assertEqual(p["host"]["selectedWheelBytes"], 166363626)
        self.assertEqual(p["export"]["hostOutputs"], 27)
        self.assertFalse(p["host"]["historicalNumericParity"])
        self.assertIn("--iree-opt-const-eval=false", p["iree"]["targetFlags"])
        text = (PACKAGE / "original_svi.py").read_text(encoding="utf-8")
        tree = ast.parse(text)
        self.assertFalse(any(isinstance(n, (ast.Import, ast.ImportFrom)) for n in tree.body))
        self.assertIn("ACTIVE = False", text)
        self.assertIn("svi.init(key)", text)
        self.assertIn("for _ in range(10):", text)
        self.assertIn("state, loss = svi.update(state)", text)
        self.assertIn("jax.random.PRNGKey(3)", text)
        self.assertIn("AutoNormal(model), Adam(.05), Trace_ELBO()", text)

    def test_git_blob_tree_and_profile(self):
        raw = b"# fixture\n"
        expected = hashlib.sha1(b"blob 10\0" + raw).hexdigest()
        self.assertEqual(preflight.git_blob(raw), expected)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            spec, data = source_fixture(root)
            measured = preflight.verify_source(root, spec)
            self.assertEqual(measured["sourceFiles"], 2)
            self.assertEqual(measured["packageTree"], spec["packageTree"])
            self.assertTrue(all((root / n).read_bytes() == b for n, b in data.items()))

    def test_source_mismatch_and_extra(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            spec, data = source_fixture(root)
            n = "numpyro/__init__.py"
            (root / n).write_bytes(b"x" * len(data[n]))
            with self.assertRaises(ValueError):
                preflight.verify_source(root, spec)
            (root / n).write_bytes(data[n])
            (root / "numpyro/extra.py").write_bytes(b"")
            with self.assertRaises(ValueError):
                preflight.verify_source(root, spec)

    def test_source_symlink(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            spec, _ = source_fixture(root)
            p = root / "numpyro/__init__.py"
            p.unlink()
            (root / "other").write_bytes(b"outside")
            p.symlink_to(root / "other")
            with self.assertRaises(ValueError):
                preflight.verify_source(root, spec)

    def test_wheel_sha_record_and_no_extraction(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            p, row, raw = wheel_fixture(root)
            result = preflight.verify_wheel(p, row, LIMITS)
            self.assertTrue(result["allRecordSHA"])
            self.assertTrue(result["noExtraction"])
            self.assertEqual(result["files"], 4)
            self.assertEqual(p.read_bytes(), raw)
            self.assertEqual([x.name for x in root.iterdir()], [p.name])

    def test_wheel_wrong_archive_pin(self):
        with tempfile.TemporaryDirectory() as directory:
            p, row, _ = wheel_fixture(Path(directory).resolve())
            row["sha256"] = "0" * 64
            with self.assertRaises(ValueError):
                preflight.verify_wheel(p, row, LIMITS)

    def test_wheel_wrong_record_pin(self):
        with tempfile.TemporaryDirectory() as directory:
            p, row, _ = wheel_fixture(Path(directory).resolve(), "record")
            with self.assertRaises(ValueError):
                preflight.verify_wheel(p, row, LIMITS)

    def test_wheel_duplicate_traversal_symlink(self):
        for mutation in ("duplicate", "traversal", "symlink"):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as directory:
                root = Path(directory).resolve()
                p, row, _ = wheel_fixture(root, mutation)
                with self.assertRaises(ValueError):
                    preflight.verify_wheel(p, row, LIMITS)
                self.assertEqual([x.name for x in root.iterdir()], [p.name])

    def test_wheel_expanded_cap(self):
        with tempfile.TemporaryDirectory() as directory:
            p, row, _ = wheel_fixture(Path(directory).resolve())
            with self.assertRaises(ValueError):
                preflight.verify_wheel(p, row, dict(LIMITS, expandedBytes=16))

    def test_profile_nonactivation(self):
        r = json.loads((PACKAGE / "recipe.json").read_text(encoding="utf-8"))
        self.assertEqual(r["stage"], "source-preflight")
        self.assertEqual(r["entrypoints"], ["prepare_source.py"])
        self.assertFalse(r["runnable"])
        self.assertFalse(r["siteActivation"])


if __name__ == "__main__":
    unittest.main()
