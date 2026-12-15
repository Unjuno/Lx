from io import BytesIO
from pathlib import Path
import sys
import tempfile
import unittest
from zipfile import ZipFile
sys.path.insert(0,str(Path(__file__).resolve().parent))
from prepare_candidate import checked_wheel,record,prepare,signature,DIST,WHEEL_SHA
ROOT=Path(__file__).resolve().parent
REPO=None
WHEEL=None
LICENSE=ROOT/"Apache-2.0.txt"
EXPECTED="1cc38ec21dd68f923aa7c519a42abf80c8ceb7bd4f2c372bb416a173d1a2bf60"

class PackageAcceptance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if REPO is None or WHEEL is None:
            raise unittest.SkipTest('provide the pinned repo and wheel via the documented offline command')

    def test_real_wheel_upstream_and_record(self):
        raw=WHEEL.read_bytes()
        self.assertEqual(signature(raw),WHEEL_SHA)
        files=checked_wheel(raw)
        self.assertEqual(len(files),9)
        record(files)

    def test_corruption_detected_by_both_pins_and_record(self):
        raw=WHEEL.read_bytes()
        with self.assertRaisesRegex(ValueError,"official wheel pin"):
            checked_wheel(raw[:-1]+bytes([raw[-1]^1]))
        checked=checked_wheel(raw)
        file="sortedcontainers/sortedlist.py"
        altered=dict(checked)
        altered[file]=altered[file][:-1]+b"X"
        with self.assertRaisesRegex(ValueError,"RECORD digest"):
            record(altered)
        altered=dict(checked)
        altered[DIST+"RECORD"]+=b"faked,sha256=abc,1\n"
        with self.assertRaisesRegex(ValueError,"RECORD"):
            record(altered)

    def test_reproducible_zip_has_full_license_no_dependencies(self):
        raw,proof=prepare(REPO,WHEEL,LICENSE)
        twin,other=prepare(REPO,WHEEL,LICENSE)
        self.assertEqual(raw,twin)
        self.assertEqual(proof,other)
        self.assertEqual(signature(raw),EXPECTED)
        self.assertEqual(proof["requires_dist"],[])
        self.assertFalse(proof["hosted_verified"])
        with ZipFile(BytesIO(raw)) as z:
            self.assertEqual(len(z.namelist()),6)
            self.assertEqual(z.read("licenses/"+DIST+"Apache-2.0.txt"),LICENSE.read_bytes())
            self.assertIn(b"Grant Jenks",z.read("licenses/"+DIST+"LICENSE.txt"))

    def test_altered_license_refused(self):
        with tempfile.TemporaryDirectory() as p:
            wrong=Path(p)/"Apache-2.0.txt"
            wrong.write_bytes(LICENSE.read_bytes()+b"\n")
            with self.assertRaisesRegex(ValueError,"license text"):
                prepare(REPO,WHEEL,wrong)

if __name__=="__main__":
    if len(sys.argv)!=3:
        raise SystemExit('usage: test_candidate.py LX_REPO PINNED_WHEEL')
    REPO,WHEEL=map(Path,sys.argv[1:])
    unittest.main(argv=[sys.argv[0]],verbosity=2)
