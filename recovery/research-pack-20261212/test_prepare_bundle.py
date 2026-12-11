import hashlib
from pathlib import Path
import sys
import tempfile
import unittest
from zipfile import ZipFile
from prepare_bundle import CATALOG, make_bundle

class BundleTests(unittest.TestCase):
    def test_original_wheels_repack_without_changing_python(self):
        with tempfile.TemporaryDirectory() as d:
            for name in CATALOG:
                src = Path(f'{name}.whl')
                a,b = (Path(d) / p for p in ('a.zip','b.zip'))
                make_bundle(name, src, a)
                make_bundle(name, src, b)
                self.assertEqual(a.read_bytes(), b.read_bytes())
                with ZipFile(src) as wheel, ZipFile(a) as z:
                    self.assertTrue(any(n.startswith('licenses/') for n in z.namelist()))
                    self.assertTrue(all(n.endswith(('.py','.txt')) for n in z.namelist()))
                    for n in z.namelist():
                        if n.endswith('.py'):
                            self.assertEqual(z.read(n), wheel.read(n))
                a.unlink()
                b.unlink()

    def test_rejects_modified_wheel_and_does_not_create_output(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/'invalid.zip'
            tampered=Path(d)/'modified.whl'
            tampered.write_bytes(b'not the pinned wheel')
            with self.assertRaisesRegex(ValueError,'SHA-256'):
                make_bundle(next(iter(CATALOG)),tampered,out)
            self.assertFalse(out.exists())

if __name__ == '__main__':
    unittest.main()
