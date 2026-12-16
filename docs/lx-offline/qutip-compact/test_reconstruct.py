"""Pure fixtures only. No Cython, clang, nm, link or guest is launched."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from unittest.mock import patch

import reconstruct as q


def nm_fixture():
    return {m: f"PyInit_{m} T 01 0\nshared U 0 0\nweak W 1 0\n" for m in q.MODULES}


def wasm_fixture():
    return b"\0asm\x01\0\0\0\0\x08\x07linking\0\x0b\x0areloc.CODE"


class CompactTests(TestCase):
    def setUp(self):
        wd = TemporaryDirectory()
        self.addCleanup(wd.cleanup)
        self.root = Path(wd.name).resolve()
        self.ledger = self.root / "ledger"
        self.ledger.mkdir()
        self.pins = q.read_pins()
        self.clearance = {"status": "cleared_for_new_compact_session", "manifest_sha256": q.MANIFEST,
                          "terminal_objects": self.pins["receipts"], "active": [], "unresolved": []}

    def test_no_compiler_by_default(self):
        with patch.object(q, "verify", return_value={}), patch.object(q, "session") as session, \
             patch("sys.argv", ["reconstruct.py", ".", "."]), patch("builtins.print"):
            self.assertEqual(q.main(), 0)
            session.assert_not_called()

    def test_reject_uncleared_active_or_uncertain(self):
        with self.assertRaises(FileNotFoundError):
            q.check_clearance(self.ledger, self.pins)
        for key in ("active", "unresolved"):
            (self.ledger / "clearance.json").write_text(q.json.dumps({**self.clearance, key: ["old"]}))
            with self.assertRaisesRegex(ValueError, "uncleared"):
                q.check_clearance(self.ledger, self.pins)

    def test_lost_terminal_stays_blocked(self):
        q.record(self.ledger / "clearance.json", self.clearance)
        (self.ledger / "compact-session").mkdir()
        with self.assertRaisesRegex(ValueError, "never replay"):
            q.check_clearance(self.ledger, self.pins)

    def test_real_section_boundaries(self):
        self.assertEqual(q.sections(wasm_fixture()), ["linking", "reloc.CODE"])
        for malformed in (wasm_fixture()[:-1], b"\0asm\x01\0\0\0\x01\x11linkingreloc.CODE",
                          wasm_fixture() + b"\0\x80"):
            with self.assertRaises(ValueError):
                q.sections(malformed)

    def test_weak_common_and_undefined_are_not_strong(self):
        values = {k: v + "common C 0 0\nv V a 0\n" for k, v in nm_fixture().items()}
        self.assertEqual(q.strong_check(values)["status"], "objects_scanned")

    def test_all_strong_symbols_checked(self):
        values = {k: v + "_idxint_size D 0 0\n" for k, v in nm_fixture().items()}
        values["base"] += "other B 1 0\n"
        values["dispatch"] += "other T 2 3\n"
        report = q.strong_check(values)
        self.assertEqual(report["status"], "strong_collision")
        self.assertEqual(report["strong_duplicates"],
                         {"_idxint_size": list(q.MODULES), "other": ["base", "dispatch"]})

    def test_invalid_initializer_or_nm_format(self):
        for case in ("", "PyInit_base W 0 0", "PyInit_wrong T 0 0", "PyInit_base T 0 0\nx ? 1 1",
                     "PyInit_base T 0 0\nPyInit_base T 0 0", "PyInit_base T 0 0\nbad"):
            with self.assertRaises(ValueError):
                q.strong_check({**nm_fixture(), "base": case})
        with self.assertRaises(ValueError):
            q.strong_check({})

    def test_dependency_boundary(self):
        (self.root / "outside.pxd").touch()
        (self.ledger / "a.pyx").touch()
        depfile = self.ledger / "a.cpp.dep"
        depfile.write_text("a.cpp: \\\n  a.pyx \\\n  ../outside.pxd\n")
        with self.assertRaisesRegex(ValueError, "unapproved"):
            q.deps(self.ledger, depfile, "a.cpp", [self.ledger], [])
        depfile.write_text("a.cpp: a.pyx\n")
        with self.assertRaisesRegex(ValueError, "missing"):
            q.deps(self.ledger, depfile, "a.cpp", [self.ledger], [self.ledger / "absent"])

    def test_mock_session_nonlinking_and_one_shot(self):
        q.record(self.ledger / "clearance.json", self.clearance)
        calls = []

        def fixture_run(cmd, state, job, env, step, timeout):
            self.assertTrue((job / "started.json").exists())
            calls.append((step, timeout))
            m, stage = step.split(".")
            if stage == "cython":
                (job / (m + ".cpp")).write_bytes(b"fixture")
            elif stage == "clang":
                self.assertIn("-c", cmd)
                self.assertIn("--target=wasm32-wasip1", cmd)
                (job / (m + ".o")).write_bytes(wasm_fixture())
            else:
                self.assertEqual(stage, "nm")
                self.assertIn("--extern-only", cmd)
                return nm_fixture()[m] + "_idxint_size D 0 0\n"

        with patch.object(q, "run", fixture_run), patch.object(q, "deps", return_value={}), \
             patch.object(q, "verify", return_value={}):
            state = q.session(self.root, {}, self.ledger, self.pins)
            self.assertEqual(state["status"], "strong_collision")
            saved = q.json.loads((self.ledger / "compact-session"/"terminal.json").read_bytes())
            self.assertEqual(state, saved)
            with self.assertRaisesRegex(ValueError, "never replay"):
                q.session(self.root, {}, self.ledger, self.pins)
        self.assertEqual(calls, [(m + "." + stage, t) for m in q.MODULES
                                 for stage, t in [("cython", 45), ("clang", 45), ("nm", 5)]])


if __name__ == "__main__":
    main()
