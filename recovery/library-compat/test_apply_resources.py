import tempfile
import unittest
from pathlib import Path
from apply_resources import OLD, NEW, CAP, CAP_NEW, apply


class Overlay(unittest.TestCase):
    def test_exact_source_and_no_partial_write_on_mismatch(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            project = root / 'project-bundle.mjs'
            diagnostics = root / 'runner-diagnostics.mjs'
            project.write_text(OLD)
            diagnostics.write_text('mismatch')
            with self.assertRaises(ValueError):
                apply(root)
            self.assertEqual(project.read_text(), OLD)
            diagnostics.write_text(CAP)
            apply(root, True)
            self.assertEqual(project.read_text(), OLD)
            apply(root)
            self.assertEqual(project.read_text(), NEW)
            self.assertEqual(diagnostics.read_text(), CAP_NEW)
            with self.assertRaises(ValueError):
                apply(root)


if __name__ == '__main__':
    unittest.main()
