import collections, hashlib, importlib.util, json, pathlib, subprocess, sys, unittest
HERE=pathlib.Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("family_candidates",HERE/"family_candidates.py")
F=importlib.util.module_from_spec(spec);spec.loader.exec_module(F)
M=json.loads((HERE/"family-candidates.json").read_text())
class FamilyCandidates(unittest.TestCase):
    def test_manifest(self):
        self.assertTrue(F.validate(M))
    def test_isolated_cli(self):
        p=subprocess.run([sys.executable,"-IB",str(HERE/"family_candidates.py"),"check-manifest"],capture_output=True,text=True,timeout=15)
        self.assertEqual(p.returncode,0,p.stderr);self.assertIn("136",p.stdout)
    def test_family_partition(self):
        self.assertEqual(len(F.choose(M,"ARPACK")),82);self.assertEqual(len(F.choose(M,"PROPACK")),54)
    def test_wrapper_pins(self):
        self.assertTrue(all(F.pin(F.wrapper(r))==r["wrapperPin"] for r in M["rows"]))
    def test_namespace_exact_token(self):
        b=b"/* foo_ */\nint foo_(void){return foo_();}\n"
        a=F.scope_generated_source(b,"ARPACK","foo",[],[],{"foo_":["ARPACK","PROPACK-s"]})
        self.assertEqual(a,b"/* foo_ */\nint lxsp1153_arpack_foo_(void){return lxsp1153_arpack_foo_();}\n")
    def test_namespace_other_family_holds(self):
        with self.assertRaises(ValueError):F.scope_generated_source(b"foo_();\n","ARPACK","bar",[],[],{"foo_":["PROPACK-s","PROPACK-d"]})
    def test_numeric_discarded(self):
        b=b"extern int scopy_(integer *, real *, integer *, real *, integer *);\nscopy_(n,x,ix,y,iy);\n"
        a,*_=F.adapt_provider_source(b,{"scopy_":2},F.NUMERIC)
        self.assertEqual(a,b.replace(b"extern int",b"extern void"))
    def test_numeric_result_holds(self):
        b=b"extern int scopy_(integer *, real *, integer *, real *, integer *);\na=scopy_(n,x,ix,y,iy);\n"
        with self.assertRaises(ValueError):F.adapt_provider_source(b,{"scopy_":2},F.NUMERIC)
    def test_wrong_stock_holds(self):
        with self.assertRaises(ValueError):F.adapt_one(b"",M["rows"][0],M)
    def test_duplicate_lsame_same_type(self):
        b=b"extern logical lsame_(char *, char *, ftnlen, ftnlen);\nlsame_(a,b,(ftnlen)1,(ftnlen)1);\nextern logical lsame_(char *, char *, ftnlen, ftnlen);\nlsame_(a,b,(ftnlen)1,(ftnlen)1);\n"
        a,*_=F.adapt_provider_source(b,{"lsame_":4},F.NUMERIC)
        self.assertEqual(a.count(b"ftnlen"),0);self.assertEqual(a.count(b"lsame_(a,b)"),2)
    def test_duplicate_type_mismatch_holds(self):
        b=b"extern logical lsame_(char *, char *, ftnlen, ftnlen);\nextern logical lsame_(integer *, char *, ftnlen, ftnlen);\n"
        with self.assertRaises(ValueError):F.adapt_provider_source(b,{"lsame_":2},F.NUMERIC)
if __name__=="__main__":unittest.main()
