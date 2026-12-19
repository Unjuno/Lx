import hashlib,io,json,runpy,unittest
from base64 import b64decode
from pathlib import Path
from zipfile import ZipFile
HERE=Path(__file__).resolve().parent
PREP=HERE/"prepare_integral.py"
RAW=b'{"schema":"lx.sympy.rational-integral/v1","coefficients":[[0,1],[0,1],[1,1]],"lower":[0,1],"upper":[1,1]}'
def sha(x):return hashlib.sha256(x).hexdigest()
class Prepare(unittest.TestCase):
    def test_existing_project_requests_bind_exact_bytes_and_output(self):
        self.assertTrue(PREP.is_file(),"bounded integral request preparation is missing")
        prep=runpy.run_path(str(PREP))["prepare"]
        staged=prep(RAW,"integral-original-one")
        self.assertEqual(staged,prep(RAW,"integral-original-one"))
        self.assertEqual(set(staged),{"project.zip","input-integral.json","manifest.json","01-project-put.json","02-integral-put.json","03-project-run.json"})
        manifest=json.loads(staged["manifest.json"]); job=json.loads(staged["03-project-run.json"])
        for filename,alias in (("project.zip","01-project-put.json"),("input-integral.json","02-integral-put.json")):
            step=json.loads(staged[alias])
            self.assertEqual(b64decode(step["base64"],validate=True),staged[filename])
            self.assertEqual(step["expected_sha256"],sha(staged[filename]))
        self.assertEqual(job["project_id"],sha(staged["project.zip"]))
        self.assertEqual(job["request_id"],"integral-original-one")
        self.assertEqual(job["entry_module"],"lx_sympy_integral")
        want=staged["input-integral.json"]
        self.assertEqual(job["inputs"]["datasets"],[{"name":"integral","dataset_id":sha(want),"offset":0,"length":len(want),"sha256":sha(want)}])
        self.assertEqual(job["inputs"]["outputs"],[{"name":"integral-result","max_bytes":4096}])
        self.assertIs(job["inputs"]["retain_result"],True)
        self.assertEqual(manifest["input_sha256"],sha(want))
        self.assertLessEqual(max(manifest["mcp_wire_bytes"].values()),104*1024)
        with ZipFile(io.BytesIO(staged["project.zip"])) as archive:
            self.assertIsNone(archive.testzip())
            self.assertEqual(archive.namelist(),["lx_sympy_integral.py"])
            self.assertEqual(archive.read("lx_sympy_integral.py"),(HERE/"lx_sympy_integral.py").read_bytes())
        changed=prep(RAW.replace(b"[[0,1],[0,1],[1,1]]",b"[[1,2],[-3,2],[1,3]]"),"integral-changed-two")
        self.assertEqual(changed["project.zip"],staged["project.zip"])
        self.assertNotEqual(sha(changed["input-integral.json"]),sha(want))
        with self.assertRaises(ValueError):prep(RAW+b" "*4096,"over-cap")
        with self.assertRaises(ValueError):prep(RAW,"invalid.period")
        with self.assertRaises(ValueError):prep(b'{"schema":"different"}',"valid")
if __name__=="__main__":unittest.main()
