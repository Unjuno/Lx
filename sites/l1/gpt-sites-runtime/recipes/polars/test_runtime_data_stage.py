"""Synthetic offline tests: genuine runtime-source selection, not a wheel or import."""

from pathlib import Path
import importlib.util
import json
import stat
import tempfile
import unittest
import tarfile

import test_verify_source as src

_SPEC = importlib.util.spec_from_file_location("lx_polars_runtime_stage", Path(__file__).with_name("stage-inputs.py"))
STAGE = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(STAGE)


def runtime_fixture(*, override="", omit_alias=False, alias_size=False, wrong_info=False, src_layout=False,
                    native=False, symlink=False, wrong_module=False, duplicate=False):
    project = (b'[build-system]\nbuild-backend = "maturin"\n[project]\nname = "polars"\ndynamic = ["version"]\n'
               b'[tool.maturin]\nmanifest-path = "py-polars/Cargo.toml"\n') + override.encode()
    cargo = ('[lib]\nname = "' + ("other" if wrong_module else "polars") + '"\ncrate-type = ["cdylib"]\n').encode()
    canonical = {
        "polars/__init__.py": b"raise RuntimeError('must not import')\n",
        "polars/py.typed": b"",
        "polars/util.py": b"value = 1\n",
    }
    aliases = { "py-polars/" + path: body for path, body in canonical.items() }
    aliases["py-polars/polars/util.py"] = b"value = 2\n"  # Same size; distinct raw alias.
    if omit_alias:
        del aliases["py-polars/polars/py.typed"]
    if alias_size:
        aliases["py-polars/polars/util.py"] += b"#"
    provenance = {"LICENSE": b"synthetic license\n", "PKG-INFO": b"Name: polars\nVersion: " + (b"0.0" if wrong_info else b"1.30.0") + b"\n\n"}
    files = {"pyproject.toml": project, "py-polars/Cargo.toml": cargo, **canonical, **aliases, **provenance, "docs/manual": b"not runtime"}
    if src_layout:
        files["rust/Cargo.toml"] = b"unexpected"
    if native:
        files["polars/native.so"] = b"not genuine"
    entries = [("fixture/" + p, b, tarfile.REGTYPE) for p, b in files.items()]
    if symlink:
        entries.append(("fixture/polars/escape.py", b"", tarfile.SYMTYPE))
    if duplicate:
        entries.append(("fixture/polars/util.py", b"value = 1\n", tarfile.REGTYPE))
    data, m = src.fixture(entries, ["fixture/pyproject.toml", "fixture/py-polars/Cargo.toml", "fixture/py-polars/polars/util.py"])
    m["package"].update(name="polars", version="1.30.0")
    m["runtime_data_stage"] = {
        "schema": "lx.polars.python-source-data.v1", "package_root": "polars/",
        "alternate_sdist_alias": "py-polars/polars/", "cargo_manifest": "py-polars/Cargo.toml",
        "pyproject": "pyproject.toml", "module_name": "polars",
        "members": [[p, len(b), 0o644] for p, b in sorted(canonical.items())],
        "regular_files": len(canonical), "regular_file_bytes": sum(map(len, canonical.values())),
        "provenance": [[p, len(b), 0o644] for p, b in provenance.items()],
        "omitted_alias_regular_files": len(canonical),
    }
    return data, m


class RuntimeDataStageTests(unittest.TestCase):
    def test_canonical_selection_without_source_execution(self):
        data, m = runtime_fixture()
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "new"
            result = STAGE.stage_runtime_data(data, m, out)
            self.assertTrue(result["stage_verified"])
            self.assertEqual(result["runtime_source_files"], 3)
            self.assertEqual(result["selected_source_bodies"], 7)
            self.assertEqual(result["alternate_alias_raw_bodies_read"], 0)
            self.assertEqual(result["known_alias_comparisons"], [["polars/util.py", "py-polars/polars/util.py", False]])
            self.assertEqual((out / "site-packages/polars/util.py").read_bytes(), b"value = 1\n")
            self.assertEqual((out / "site-packages/polars/py.typed").read_bytes(), b"")
            self.assertTrue((out / "provenance/PKG-INFO").is_file())
            self.assertTrue((out / "provenance/LICENSE").is_file())
            self.assertFalse((out / "site-packages/py-polars").exists())
            self.assertFalse((out / "site-packages/polars-1.30.0.dist-info").exists())
            self.assertFalse((out / "docs").exists())
            self.assertFalse(result["source_execution"])
            self.assertFalse(result["native_extension_present"])
            self.assertFalse(result["wheel_install"])
            self.assertEqual(stat.S_IMODE((out / "site-packages/polars/py.typed").stat().st_mode), 0o600)
            self.assertEqual(stat.S_IMODE(out.stat().st_mode), 0o700)
            self.assertEqual(json.loads((out / "receipt.json").read_text()), result)
            with self.assertRaises(FileExistsError):
                STAGE.stage_runtime_data(data, m, out)

    def reject(self, data, m, message):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "new"
            with self.assertRaisesRegex(STAGE.VERIFY.VerificationError, message):
                STAGE.stage_runtime_data(data, m, out)
            self.assertFalse(out.exists())

    def test_archive_tamper(self):
        data, m = runtime_fixture()
        self.reject(data[:-1] + bytes([data[-1] ^ 1]), m, "SHA-256")

    def test_no_alias_size_assumption(self):
        self.reject(*runtime_fixture(alias_size=True), "alternate alias logical roster")

    def test_missing_alias_member(self):
        self.reject(*runtime_fixture(omit_alias=True), "alternate alias logical roster")

    def test_python_source_override_rejected(self):
        self.reject(*runtime_fixture(override='python-source = "py-polars"\n'), "package path override")

    def test_unexpected_src_layout(self):
        self.reject(*runtime_fixture(src_layout=True), "src-layout marker")

    def test_wrong_native_module(self):
        self.reject(*runtime_fixture(wrong_module=True), "native module identity")

    def test_pkg_info_mismatch(self):
        self.reject(*runtime_fixture(wrong_info=True), "PKG-INFO identity")

    def test_native_member_never_selected(self):
        self.reject(*runtime_fixture(native=True), "canonical runtime member extent")

    def test_symlink_member(self):
        self.reject(*runtime_fixture(symlink=True), "non-regular")

    def test_duplicate_member(self):
        self.reject(*runtime_fixture(duplicate=True), "duplicate TAR member")

    def test_manifest_path_traversal(self):
        data, m = runtime_fixture()
        m["runtime_data_stage"]["members"][0][0] = "polars/../escape.py"
        self.reject(data, m, "runtime member path")

