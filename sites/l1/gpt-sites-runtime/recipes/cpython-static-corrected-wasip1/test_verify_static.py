"""Tiny synthetic checks for the source-only companion, no real build."""
import copy
import hashlib
import tempfile
from pathlib import Path
import unittest
import verify_static as v


def header(name, size):
    return (f"{name:<16}{0:<12}{0:<6}{0:<6}{644:<8}{size:<10}`\n").encode("ascii")


def tiny_archive(path, wrong_offset=False):
    magic = b"\0asm\x01\0\0\0"
    names = b"a\0b\0"
    idx_size = 4 + 8 + len(names)
    first = 8 + 60 + idx_size
    second = first + 60 + len(magic)
    idx = (2).to_bytes(4, "big") + first.to_bytes(4, "big")
    idx += (999 if wrong_offset else second).to_bytes(4, "big") + names
    data = b"!<arch>\n" + header("/", len(idx)) + idx
    data += header("same.o/", len(magic)) + magic
    data += header("same.o/", len(magic)) + magic
    path.write_bytes(data)
    return data


def synthetic_config(p):
    rows = {k: "" for k in p["build"]["objectVars"]}
    rows.update(p["configure"]["makefile"])
    for k, names in p["build"]["objectRoles"].items():
        rows[k] = " ".join(names)
    make = "\n".join(k + " = " + x for k, x in rows.items()) + "\n"
    cfg = p["configure"]
    py = "\n".join("#define " + k + " " + x for k, x in cfg["macros"]["defined"].items())
    py += "\n" + "\n".join("/* #undef " + k + " */" for k in cfg["macros"]["undefined"]) + "\n"
    log = "\n".join(k + "=" + x for k, x in cfg["cache"].items()) + "\n"
    return make, py, log


class SourceOnlyTests(unittest.TestCase):
    def setUp(self):
        self.p = v.read_profile()

    def test_exact_public_profile(self):
        self.assertEqual(len(self.p["build"]["objectRoles"]["LIBRARY_OBJS"]), 289)
        self.assertFalse(self.p["measured"]["targetInterpreterLink"])
        self.assertFalse(self.p["measured"]["guest"])

    def test_plan_exact_four_targets(self):
        out = v.plan(self.p)
        self.assertEqual(out["configureEnv"]["ac_cv_func_dlopen"], "no")
        self.assertEqual(out["configureEnv"]["ac_cv_lib_dl_dlopen"], "no")
        self.assertNotIn("ac_cv_func_dlopen", out["buildEnv"])
        self.assertEqual(len(out["buildArgv"]), 6)
        self.assertEqual(out["guest"], 0)

    def test_literal_make_expansion(self):
        rows = v.assignments("A = one.o \\\n two.o\nB = X/$(C) $(A)\nC = three.o\n", {"A", "B", "C"})
        self.assertEqual(v.expand_objects(rows, "B", {"A", "B", "C"}).split(),
                         ["X/three.o", "one.o", "two.o"])

    def test_reject_make_functions_cycles(self):
        with self.assertRaises(ValueError):
            v.expand_objects({"A": "$(shell echo x)"}, "A", {"A"})
        with self.assertRaises(ValueError):
            v.expand_objects({"A": "$(B)", "B": "$(A)"}, "A", {"A", "B"})
        with self.assertRaises(ValueError):
            v.assignments("A = a.o\nA = b.o\n", {"A"})

    def test_configured_synthetic(self):
        make, py, log = synthetic_config(self.p)
        with tempfile.TemporaryDirectory() as d:
            p = Path(d).resolve()
            for n, s in (("Makefile", make), ("pyconfig.h", py), ("config.log", log)):
                (p / n).write_text(s, encoding="utf-8")
            self.assertEqual(v.verify_configured(self.p, p)["stockObjectRoles"], 308)
            self.assertEqual((p / "Makefile").read_text(), make)

    def test_reject_dynamic_cache_and_wrong_order(self):
        make, py, log = synthetic_config(self.p)
        with self.assertRaises(ValueError):
            v.verify_config_text(self.p, make, py, log.replace("dlopen=no", "dlopen=yes", 1))
        with self.assertRaises(ValueError):
            v.verify_config_text(self.p, make.replace("dynload_stub.o", "dynload_shlib.o"), py, log)
        with self.assertRaises(ValueError):
            v.verify_config_text(self.p, make, py.replace("/* #undef HAVE_DLOPEN */", "#define HAVE_DLOPEN 1"), log)

    def test_duplicate_basename_archive_structural(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d).resolve() / "fixture.a"
            b = tiny_archive(p)
            r = v.inspect_archive(p, ["same.o", "same.o"], 2, 1024)
            self.assertEqual(r["duplicateBasenames"], 1)
            self.assertFalse(r["typedABI"])
            self.assertEqual(p.read_bytes(), b)

    def test_reject_wrong_archive_index(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d).resolve() / "fixture.a"
            tiny_archive(p, True)
            with self.assertRaises(ValueError):
                v.inspect_archive(p, ["same.o", "same.o"], 2, 1024)

    def test_selected_anchor_readonly(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d).resolve()
            src = root / "source"
            sdk = root / "sdk"
            src.mkdir()
            sdk.mkdir()
            data = b"fixture"
            (src / "a").write_bytes(data)
            (sdk / "b").write_bytes(data)
            pin = {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
            p = {"source": {"anchors": {"a": pin}}, "toolchain": {"anchors": {"b": pin}}}
            self.assertEqual(v.verify_anchors(p, src, sdk)["selectedPublicAnchors"], 2)
            (sdk / "b").write_bytes(b"changed")
            with self.assertRaises(ValueError):
                v.verify_anchors(p, src, sdk)

    def test_reject_symlink_and_overclaim(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d).resolve()
            tiny_archive(p / "real.a")
            (p / "alias.a").symlink_to(p / "real.a")
            with self.assertRaises(ValueError):
                v.inspect_archive(p / "alias.a", ["same.o", "same.o"], 2, 1024)
        other = copy.deepcopy(self.p)
        other["measured"]["guest"] = True
        with self.assertRaises(ValueError):
            v.validate_profile(other)


if __name__ == "__main__":
    unittest.main()
