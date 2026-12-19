"""Offline preparation contract; no transport and no guest."""
import io
import json
from base64 import b64decode
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import os
import unittest
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
PREP = HERE / "prepare_heat.py"
SOURCE = HERE / "lx_poisson_heat.py"
DIRECTORY = os.environ.get("LX_HEAT_DIRECTORY")

def input_bytes(col):
    q = [[0]*8 for _ in range(8)]
    q[3][col] = 12
    return json.dumps({"schema":"lx.poisson-heat/v1","heat":q,"boundary":[1,2,-1]}).encode()

def digest(raw):
    return sha256(raw).hexdigest()

class TestPrepareHeat(unittest.TestCase):
    def test_exact_input_project_and_verified_dependency_are_required(self):
        self.assertTrue(PREP.is_file(),"variable heat Project preparation is missing")
        if not DIRECTORY:
            self.skipTest("set LX_HEAT_DIRECTORY to the verified retained directory")
        fm=run_path(str(PREP))
        directory = Path(DIRECTORY).read_bytes()
        a,b=input_bytes(1),input_bytes(6)
        staged = fm["prepare"](a,directory,"local-heat-left")
        changed = fm["prepare"](b,directory,"local-heat-right")
        self.assertEqual(staged, fm["prepare"](a,directory,"local-heat-left"))
        self.assertEqual(staged["project.zip"],changed["project.zip"])
        self.assertEqual(staged["input-heat.json"],a)
        self.assertEqual(changed["input-heat.json"],b)
        with ZipFile(io.BytesIO(staged["project.zip"])) as z:
            self.assertEqual(z.namelist(),["lx_poisson_heat.py"])
            self.assertEqual(z.read("lx_poisson_heat.py"),SOURCE.read_bytes())
            self.assertIsNone(z.testzip())
        job=json.loads(staged["03-project-run.json"])
        expected_input={"name":"heat","dataset_id":digest(a),"sha256":digest(a),"offset":0,"length":len(a)}
        self.assertEqual(job["entry_module"],"lx_poisson_heat")
        self.assertEqual(job["request_id"],"local-heat-left")
        self.assertEqual(job["project_id"],digest(staged["project.zip"]))
        self.assertEqual(job["inputs"]["directory_dependency_id"],digest(directory))
        self.assertEqual(job["inputs"]["datasets"],[expected_input])
        self.assertEqual(job["inputs"]["outputs"],[{"name":"heat-field","max_bytes":8192}])
        self.assertIs(job["inputs"]["retain_result"],True)
        for f,raw in (("01-project-put.json",staged["project.zip"]),("02-heat-put.json",a)):
            req=json.loads(staged[f]);self.assertEqual(b64decode(req["base64"],validate=True),raw)
            self.assertEqual(req["expected_sha256"],digest(raw))
        self.assertLessEqual(max(json.loads(staged["manifest.json"])["mcp_wire_bytes"].values()),104*1024)
        with self.assertRaises(ValueError):fm["prepare"](a,directory[:-1]+bytes([directory[-1]^1]),"local-heat-left")
        with self.assertRaises(ValueError):fm["prepare"](a+b" "*4096,directory,"local-heat-left")
        with self.assertRaises(ValueError):fm["prepare"](a,directory,"invalid.period")

if __name__=="__main__":
    unittest.main()
