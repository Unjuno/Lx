import importlib.util,json,pathlib,subprocess,sys,unittest
HERE=pathlib.Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("provider_corrections",HERE/"provider_corrections.py")
C=importlib.util.module_from_spec(spec);spec.loader.exec_module(C)
M=json.loads((HERE/"provider-corrections.json").read_text());F=json.loads((HERE/"family-candidates.json").read_text())
class ProviderCorrections(unittest.TestCase):
    def test_manifest(self):self.assertTrue(C.validate(M,F))
    def test_isolated_cli(self):
        p=subprocess.run([sys.executable,"-IB",str(HERE/"provider_corrections.py"),"check-manifest"],capture_output=True,text=True,timeout=15)
        self.assertEqual(p.returncode,0,p.stderr);self.assertIn("71",p.stdout)
    def test_partition(self):
        self.assertEqual(len(C.choose(M,"ARPACK")),41);self.assertEqual(len(C.choose(M,"PROPACK")),30)
    def test_measured_void(self):
        b=b"extern int saxpy_(integer *, real *, real *, integer *, real *, integer *);\nsaxpy_(n,a,x,ix,y,iy);\n"
        a=b.replace(b"extern int",b"extern void")
        r={"priorSource":C.pin(b),"newSource":C.pin(a),"sCopyMid":None,"providers":{"saxpy_":[6,0,"void","int"]}}
        self.assertEqual(C.corrected_source(b,r),a)
    def test_measured_double_promotion(self):
        b=b"extern doublereal snrm2_(integer *, real *, integer *);\na=snrm2_(n,x,ix);\n"
        a=b.replace(b"extern doublereal",b"extern real").replace(b"a=snrm2_(n,x,ix)",b"a=(doublereal)(snrm2_(n,x,ix))")
        r={"priorSource":C.pin(b),"newSource":C.pin(a),"sCopyMid":None,"providers":{"snrm2_":[3,0,"real","doublereal"]}}
        self.assertEqual(C.corrected_source(b,r),a)
    def test_builtin_copy(self):
        b=(C.SCOPY_OLD+"\ns_copy(a,b,(ftnlen)1,(ftnlen)1);\n").encode()
        a=b.replace(C.SCOPY_OLD.encode(),C.SCOPY_NEW.encode())
        r={"priorSource":C.pin(b),"newSource":C.pin(a),"sCopyMid":C.pin(a),"providers":{"s_copy":[4,0,"void","int"]}}
        self.assertEqual(C.corrected_source(b,r),a)
    def test_used_void_result_holds(self):
        b=(C.SCOPY_OLD+"\nx=s_copy(a,b,(ftnlen)1,(ftnlen)1);\n").encode()
        with self.assertRaises(ValueError):C.scopy_calls(b.decode(),C.SCOPY_OLD)
    def test_wrong_prior_source(self):
        with self.assertRaises(ValueError):C.corrected_source(b"",M["rows"][0])
    def test_bad_provider_structure(self):
        with self.assertRaises((ValueError,IndexError,AssertionError)):C.decode_provider_structure(b"bad")
if __name__=="__main__":unittest.main()
