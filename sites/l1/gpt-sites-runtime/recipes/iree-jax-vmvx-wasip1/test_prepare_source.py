"""Deterministic source-profile tests only; no compiler, runtime, or guest."""
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import prepare_source as m

ROOT = Path(__file__).resolve().parent


def fixture():
    old = b"header\nold-one\nold-two\nfooter\n"
    one = b"header\nnew-one\nold-two\nfooter\n"
    final = b"header\nnew-one\nnew-two\nfooter\n"
    row = {
        "path": "tools/CMakeLists.txt",
        "stockPin": m.pin(old),
        "stockGit": m.git_blob(old),
        "steps": [
            {"id": "one", "before": m.pin(old), "after": m.pin(one),
             "anchors": [["old-one", "new-one"]]},
            {"id": "two", "before": m.pin(one), "after": m.pin(final),
             "anchors": [["old-two", "new-two"]]},
        ],
    }
    return old, final, row


class SourceProfileTests(unittest.TestCase):
    def test_exact_public_profile_pin_and_roster(self):
        doc = json.loads((ROOT / "source-profile.json").read_text())
        rows = m.load_profile()
        self.assertEqual(m.pin((ROOT / "source-profile.json").read_bytes()),
                         m.PROFILE_PIN)
        self.assertEqual(doc["sourceCommit"], m.SOURCE_COMMIT)
        self.assertEqual({r["path"] for r in rows}, m.PATHS)
        self.assertEqual(sum(r["stockPin"][0] for r in rows), 232808)
        self.assertEqual(sum(r["steps"][-1]["after"][0] for r in rows), 235538)
        self.assertEqual(sum(len(r["steps"]) for r in rows), 9)
        self.assertEqual(sum(len(s["anchors"]) for r in rows
                             for s in r["steps"]), 34)
        self.assertEqual(doc["wasiSdk"]["target"], "wasm32-wasip1")
        self.assertEqual(doc["wasiSdk"]["cxxMode"], "noeh")
        self.assertEqual(doc["wasiSdk"]["upstreamDefaultVersion"], "30.0")
        self.assertTrue(doc["wasiSdk"]["offlineExplicitRootRequired"])
        self.assertEqual(doc["upstreamLicensePin"],
                         m.pin((ROOT / "LICENSE-iree.txt").read_bytes()))

    def test_exact_patch_chain_and_inverse_on_fixture(self):
        old, final, row = fixture()
        self.assertEqual(m.apply_role(old, row), final)
        self.assertEqual(m.invert_role(final, row), old)

    def test_reject_ambiguous_or_missing_anchor(self):
        for bad in (b"old old", b"nothing"):
            with self.assertRaises(ValueError):
                m.replace_unique(bad, [["old", "new"]])
        with self.assertRaises(ValueError):
            m.replace_unique(b"new new", [["old", "new"]], True)

    def test_reject_wrong_stock_git_and_output(self):
        old, final, row = fixture()
        bad = copy.deepcopy(row)
        bad["stockGit"] = "0" * 40
        with self.assertRaises(ValueError):
            m.apply_role(old, bad)
        bad = copy.deepcopy(row)
        bad["steps"][0]["after"] = m.pin(b"wrong")
        with self.assertRaises(ValueError):
            m.apply_role(old, bad)
        with self.assertRaises(ValueError):
            m.invert_role(final + b"x", row)

    def test_real_capability_guards_are_present_in_patch_plan(self):
        rows = {r["path"]: r for r in m.load_profile()}
        def new_text(path):
            return "\n".join(pair[1] for step in rows[path]["steps"]
                             for pair in step["anchors"])
        tc = new_text("build_tools/cmake/wasm32_wasi.cmake")
        self.assertIn("--no-default-config", tc)
        self.assertIn("--target=wasm32-wasip1", tc)
        self.assertIn("wasm32-wasip1/noeh", tc)
        self.assertIn("IREE_HAL_EXECUTABLE_LOADER_VMVX_MODULE ON", tc)
        self.assertIn("IREE_BUILD_TESTS OFF", tc)
        self.assertIn("iree-run-module", new_text("tools/CMakeLists.txt"))
        self.assertIn("WASI static VMVX does not support configured MPI",
                      new_text("runtime/src/iree/tooling/device_util.c"))
        self.assertIn("does not support periodic profiling flush",
                      new_text("runtime/src/iree/tooling/device_util.c"))
        self.assertIn("IREE_FILE_IO_ENABLE || defined(__wasi__)",
                      new_text("runtime/src/iree/io/file_contents.c"))
        pool = new_text("runtime/src/iree/hal/drivers/local_sync/sync_device.c")
        self.assertIn("IREE_STATUS_UNAVAILABLE", pool)
        self.assertIn("WASIp1 local-sync custom pools require notifications", pool)
        self.assertIn("iree_hal_allocator_trim(device->device_allocator)", pool)

    def test_profile_tamper_shape_fails_closed(self):
        doc = json.loads((ROOT / "source-profile.json").read_text())
        for transform in (
                lambda d: d["files"].pop(),
                lambda d: d["files"][0].update(path="../escape"),
                lambda d: d["files"][0]["steps"][0].update(before=[1, "0" * 64]),
                lambda d: d.update(sourceCommit="0" * 40)):
            bad = copy.deepcopy(doc)
            transform(bad)
            with self.assertRaises(ValueError):
                m.validate_profile(bad)

    def test_bounded_exact_regular_file_and_symlink(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            leaf = root / "body"
            leaf.write_bytes(b"abc")
            self.assertEqual(m.regular_read(leaf, 3, m.pin(b"abc")), b"abc")
            with self.assertRaises(ValueError):
                m.regular_read(leaf, 2)
            with self.assertRaises(ValueError):
                m.regular_read(leaf, 3, m.pin(b"xyz"))
            link = root / "alias"
            try:
                link.symlink_to(leaf)
            except (OSError, NotImplementedError):
                return
            with self.assertRaises(ValueError):
                m.selected_path(root, "alias")
            with self.assertRaises(ValueError):
                m.regular_read(link, 3)
            with self.assertRaises(ValueError):
                m.selected_path(root, "../escape")

    def test_missing_selected_source_creates_no_stage(self):
        with tempfile.TemporaryDirectory() as temp:
            parent = Path(temp).resolve()
            src = parent / "src"
            src.mkdir()
            out = parent / "fresh"
            with self.assertRaises((ValueError, OSError)):
                m.stage(src, out, m.load_profile())
            self.assertFalse(out.exists())
            with self.assertRaises(ValueError):
                m.stage(src, src / "fresh", m.load_profile())
            self.assertFalse((src / "fresh").exists())

    def test_wrapper_propagates_exact_root_without_adding_download(self):
        result = m.render_wrapper("/operator/sdk34",
                                  "/operator/derivative/build_tools/cmake/wasm32_wasi.cmake")
        self.assertIn(b"CMAKE_TRY_COMPILE_PLATFORM_VARIABLES IREE_WASI_SDK_ROOT", result)
        self.assertIn(b"STREQUAL \"/operator/sdk34\"", result)
        self.assertIn(b"FATAL_ERROR", result)
        self.assertNotIn(b"file(DOWNLOAD", result)
        for bad in ("relative", "/operator/../elsewhere",
                    "/operator/evil;message", "/operator/$VAR",
                    '/operator/"quote'):
            with self.assertRaises(ValueError):
                m.render_wrapper(bad, "/operator/toolchain.cmake")

    def test_recipe_cannot_claim_activation_or_full_runtime(self):
        recipe = json.loads((ROOT / "recipe.json").read_text())
        self.assertEqual(recipe["schema"], "lx.portable-recipe/v1")
        self.assertEqual(recipe["id"], "iree-jax-vmvx-wasip1")
        self.assertEqual(recipe["target"], "wasm32-wasip1")
        self.assertEqual(recipe["stage"], "source-preflight")
        self.assertEqual(recipe["entrypoints"], ["prepare_source.py"])
        self.assertIs(recipe["runnable"], False)
        self.assertIs(recipe["siteActivation"], False)
        self.assertNotIn("runtimeArtifact", recipe)
        self.assertNotIn("vmfbPin", recipe)


if __name__ == "__main__":
    unittest.main()
