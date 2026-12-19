"""The pure tests don't run a guest, import SciPy, or claim a Control result."""
from io import BytesIO
import json
import os
from pathlib import Path
import runpy
import unittest
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent


def candidate():
    p = HERE/"candidate.py"
    if not p.is_file():
        raise AssertionError("the pinned tf2ss sidecar builder/verifier is not implemented")
    return runpy.run_path(str(p))


def observation():
    return {"schema":"lx.control-tf2ss-sidecar/v1", "platform":"wasi",
            "scipy":"1.18.1", "numpy":"2.5.4", "scope":"v59-sidecar-export",
            "signal_windows_preserved":True, "baseline_tf2ss_missing":True,
            "origin":"scipy.signal._lti_conversion",
            "origin_path":"/work/project.zip/scipy/signal/_lti_conversion.py",
            "normalize_calls":2,
            "rows":{"original":[-1,1,1,0],"changed":[-2,1,-0.6666666666666666,0]}}


def check(o):
    return candidate()["verify"]((json.dumps(o)+"\n").encode())


class SidecarTests(unittest.TestCase):
    def test_legacy_and_changed_are_scoped_not_control(self):
        v=check(observation())
        self.assertTrue(v["tf2ss_samples_verified"])
        self.assertFalse(v["control_case_passed"])
        self.assertFalse(v["fitpack_dierckx_tested"])
        self.assertEqual(v["legacy_scientific_cases_added"],0)

    def test_changed_numeric_value_cannot_pass(self):
        o=observation()
        o["rows"]["changed"][2]=1
        with self.assertRaisesRegex(ValueError,"num"):
            check(o)

    def test_must_not_replace_original_windows_or_use_non_wasi(self):
        for k,v in (("signal_windows_preserved",False),("platform","linux"),
                    ("scipy","1.17.0"),("origin_path","/stdlib/other.py"),
                    ("normalize_calls",0),("baseline_tf2ss_missing",False)):
            with self.subTest(k=k):
                o=observation()
                o[k]=v
                with self.assertRaises(ValueError):
                    check(o)

    def test_wrong_type_and_missing_changed_case(self):
        o=observation()
        o["rows"]["original"][2]=True
        with self.assertRaises(ValueError):
            check(o)
        o=observation()
        del o["rows"]["changed"]
        with self.assertRaises(ValueError):
            check(o)

    def test_selected_fft_import_relocation_is_reversible(self):
        a=candidate()
        before=a["FFT_TOP"]+b"\n"+a["FFT_BRANCH"]+b"            fft_func = sp_fft.rfft\n"
        after=a["defer_fft"](before)
        self.assertNotIn(a["FFT_TOP"],after)
        self.assertEqual(a["restore_fft"](after),before)
        with self.assertRaises(ValueError):
            a["defer_fft"](before+before)

    @unittest.skipUnless(os.environ.get("TF2SS_SEALED_SOURCE"), "optional pinned source tree not supplied")
    def test_actual_pinned_sources_build_and_readback(self):
        a=candidate()
        root=Path(os.environ["TF2SS_SEALED_SOURCE"])
        built=a["build"](root)
        self.assertEqual(built,a["build"](root))
        report=a["inspect"](built)
        self.assertEqual(report["source_and_license_members"],5)
        self.assertEqual(report["scope"],"source-only-sidecar")
        self.assertLessEqual(len(built),256*1024)
        # Container magic alone is not provenance or closure.
        with self.assertRaises(ValueError):
            a["inspect"](built[:500])
        # Every genuine member still matches, but transport bytes changed.
        changed=BytesIO(built)
        with ZipFile(changed,"a") as z:
            z.comment=b"not the canonical profile"
        with self.assertRaises(ValueError):
            a["inspect"](changed.getvalue())


if __name__=="__main__":
    unittest.main()
