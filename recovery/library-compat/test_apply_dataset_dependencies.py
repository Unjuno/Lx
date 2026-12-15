import tempfile
import unittest
from pathlib import Path
from apply_dataset_dependencies import PATCHES, apply


class DatasetOverlay(unittest.TestCase):
    def test_source_guard_and_all_files(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            originals = {}
            for name, replacements in PATCHES.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                content = "\n".join(old for old, _ in replacements)
                path.write_text(content)
                originals[path] = content
            last = root / "runner-diagnostics.mjs"
            last.write_text("unexpected")
            with self.assertRaises(ValueError):
                apply(root)
            for path, value in originals.items():
                if path != last:
                    self.assertEqual(path.read_text(), value)
            last.write_text(originals[last])
            apply(root, True)
            self.assertEqual({p:p.read_text() for p in originals}, originals)
            apply(root)
            for name, pairs in PATCHES.items():
                s=(root/name).read_text()
                for _, new in pairs:
                    self.assertIn(new, s)
            with self.assertRaises(ValueError):
                apply(root)


if __name__ == "__main__":
    unittest.main()
