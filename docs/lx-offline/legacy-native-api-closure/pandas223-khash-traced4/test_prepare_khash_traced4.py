#!/usr/bin/env python3
"""Standalone source-only checks for the pinned four-definition overlay."""
import importlib.util
import os
from pathlib import Path
import tempfile
import unittest

SCRIPT = Path(__file__).with_name("prepare_khash_traced4.py")
SPEC = importlib.util.spec_from_file_location("prepare_khash_traced4", SCRIPT)
recipe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(recipe)


class SyntheticGuards(unittest.TestCase):
    def test_four_complete_lines_and_inverse(self):
        # This is a deliberately synthetic lexical control, not the stock header.
        sample = b"\n" + b"\n\n".join(recipe.ANCHORS) + b"\n"
        result = recipe._rewrite(sample)
        self.assertEqual(len(result) - len(sample), 4 * len(b"static "))
        self.assertEqual(recipe._rewrite(result, reverse=True), sample)
        self.assertEqual(len(recipe.ANCHORS), 4)
        self.assertEqual(recipe.DERIVATIVE_PIN[0] - recipe.STOCK_PIN[0], 28)

    def test_missing_or_duplicate_line_rejected(self):
        sample = b"\n" + b"\n\n".join(recipe.ANCHORS) + b"\n"
        with self.assertRaisesRegex(ValueError, "complete definition line"):
            recipe._rewrite(sample.replace(recipe.ANCHORS[0], b"unmatched"))
        with self.assertRaisesRegex(ValueError, "complete definition line"):
            recipe._rewrite(sample + b"\n" + recipe.ANCHORS[0] + b"\n")

    def test_wrong_blob_rejected_even_with_matching_anchors(self):
        fake = b"\n" + b"\n\n".join(recipe.ANCHORS) + b"\n"
        fake += b" " * (recipe.STOCK_PIN[0] - len(fake))
        with self.assertRaisesRegex(ValueError, "pinned original"):
            recipe.derive_header(fake)
        with self.assertRaisesRegex(ValueError, "pinned derivative"):
            recipe.recover_stock(b"x" * recipe.DERIVATIVE_PIN[0])


@unittest.skipUnless(os.environ.get("LX_PANDAS223_STOCK_ROOT"),
                     "actual stock test requires an exact official Pandas checkout")
class ExactStock(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stock_root = os.environ["LX_PANDAS223_STOCK_ROOT"]
        # One exact bounded stock read for all these tests; no package execution.
        cls.stock = recipe.read_stock(cls.stock_root)
        cls.derived = recipe.derive_header(cls.stock)

    def test_actual_stock_and_derivative_pins_and_inverse(self):
        self.assertEqual(recipe.pin(self.stock), recipe.STOCK_PIN)
        self.assertEqual(recipe.pin(self.derived), recipe.DERIVATIVE_PIN)
        self.assertEqual(recipe.recover_stock(self.derived), self.stock)
        self.assertEqual(len(self.derived) - len(self.stock), 28)

    def test_one_byte_corruption_and_double_adaptation_rejected(self):
        changed = bytearray(self.stock)
        changed[0] ^= 1
        with self.assertRaisesRegex(ValueError, "pinned original"):
            recipe.derive_header(bytes(changed))
        with self.assertRaisesRegex(ValueError, "pinned original"):
            recipe.derive_header(self.derived)
        changed = bytearray(self.derived)
        changed[-1] ^= 1
        with self.assertRaisesRegex(ValueError, "pinned derivative"):
            recipe.recover_stock(bytes(changed))

    def test_fresh_output_and_existing_destination_rejected(self):
        # The temporary directory belongs only to this test, outside the stock tree.
        parent = os.environ.get("LX_PANDAS223_TEST_PARENT")
        recipe.require(parent is not None, "LX_PANDAS223_TEST_PARENT is required for the write test")
        parent = recipe._canonical_dir(parent)
        stock = recipe._canonical_dir(self.stock_root)
        recipe.require(os.path.commonpath((stock, parent)) != stock,
                       "test parent must be outside the original stock tree")
        with tempfile.TemporaryDirectory(dir=parent) as tmp:
            overlay = Path(tmp) / "fresh-overlay"
            dest = recipe.write_verified_overlay(self.stock_root, overlay, self.derived)
            self.assertEqual(dest, overlay.joinpath(*recipe.HEADER))
            self.assertEqual(dest.read_bytes(), self.derived)
            with self.assertRaises(FileExistsError):
                recipe.write_verified_overlay(self.stock_root, overlay, self.derived)
            self.assertEqual(dest.read_bytes(), self.derived)

    def test_overlapping_overlay_rejected_before_creation(self):
        inside = Path(self.stock_root) / "must-not-write-stock-tree"
        with self.assertRaisesRegex(ValueError, "outside the original"):
            recipe.write_verified_overlay(self.stock_root, inside, self.derived)


if __name__ == "__main__":
    unittest.main()
