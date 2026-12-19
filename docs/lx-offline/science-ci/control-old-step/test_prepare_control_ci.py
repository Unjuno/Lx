"""Test fixed source surgery: normal formulas never change."""
import ast
import importlib.util
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parent

class TestFixedProfiles(unittest.TestCase):
    def setUp(self):
        source=ROOT/'prepare_control_ci.py'
        self.assertTrue(source.is_file(),'fixed Control import relocation not yet implemented')
        spec=importlib.util.spec_from_file_location('candidate',source)
        self.m=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.m)

    def test_real_use_sites_keep_numerical_ast(self):
        # Synthetic fixture exercises editing machinery, not a substitute solver.
        src=b"from scipy.interpolate import splev, splprep\n\ndef already_real(w):\n    return splev(w)\n\ndef another_real(w):\n    return splprep(w)\n"
        plan={"from scipy.interpolate import splev, splprep":{
            "splev":("from scipy.interpolate import splev",{"already_real"}),
            "splprep":("from scipy.interpolate import splprep",{"another_real"})}}
        dst,changes=self.m.defer(src,"example",plan)
        self.assertEqual(changes,2)
        self.assertIn(b"    from scipy.interpolate import splev\n    return splev(w)",dst)
        self.assertIn(b"    from scipy.interpolate import splprep\n    return splprep(w)",dst)
        self.assertEqual(self.m.numerical_ast(src),self.m.numerical_ast(dst))

    def test_wrong_import_use_site_stops(self):
        src=b"from scipy.interpolate import splev\n\ndef elsewhere(w):\n    return splev(w)\n"
        with self.assertRaises(ValueError):
            self.m.defer(src,"example",{"from scipy.interpolate import splev":{
                "splev":("from scipy.interpolate import splev",{"must_match"})}})

    def test_top_level_uses_are_not_erased(self):
        src=b"from scipy.interpolate import splev\nx=splev(1)\n"
        with self.assertRaises(ValueError):
            self.m.defer(src,"example",{"from scipy.interpolate import splev":{
                "splev":("from scipy.interpolate import splev",set())}})

if __name__=='__main__':
    unittest.main()
