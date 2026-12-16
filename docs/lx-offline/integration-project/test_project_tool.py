"""Test the project contract with a synthetic receipt; do not call LX."""
import copy
from hashlib import sha256
import json
from pathlib import Path
import runpy
import unittest

ROOT = Path(__file__).resolve().parent
API = runpy.run_path(str(ROOT / "project_tool.py"))
DATA = (
    b'{"schema":1,"cases":[{"id":"one","kind":"power_sum",'
    b'"start":1,"shift":0,"power":3,"weight":1}]}'
)
BUILD = "ab"*32


def replies(profile):
    identity = {
        "schema":"l1.execution/v1", "runtime":"site-wasi-python", "runtime_build":BUILD,
        "request_fingerprint":"bc"*32, "project":{"project_id":profile["project_id"],
        "entry_module":"lx_integration_entry","argv":[]},
        "limits":{"guest_linear_memory_bytes":100663296,"fuel":650000000,"stdout_bytes":4000}
    }
    accepted = {"job_id":"de"*16,"state":"queued","execution_manifest":identity}
    result = json.dumps({"schema":1,"scipy":"1.18.1","outcome":"passed",
                         "input_sha256":profile["input_sha256"],"cases":[
                             {"id":"one","kind":"power_sum","state":"ok","status":0,
                              "nfev":481,"value":1.202056903159594}]})
    terminal = copy.deepcopy(accepted)
    terminal.update(state="succeeded",stop_observed=True,result={
        "exit_code":0,"termination":None,"stderr":"","stdout":result,"fuel_used":10})
    return accepted, terminal


class ProjectContractTests(unittest.TestCase):
    def setUp(self):
        self.bundle, self.profile, self.upload, self.run, *_ = API["prepare"](DATA,"test-project",BUILD)
        self.accepted, self.terminal = replies(self.profile)

    def test_repeatable_bundle_and_positive_receipt_binding(self):
        b, p, *_ = API["prepare"](DATA,"test-project",BUILD)
        self.assertEqual((self.bundle,self.profile),(b,p))
        self.assertEqual(sha256(b).hexdigest(),self.upload["expected_sha256"])
        verified = API["certify"](b,p,self.accepted,self.terminal)
        self.assertEqual(verified["input_sha256"],sha256(DATA).hexdigest())
        self.assertEqual(len(verified["certificate"]["cases"]),1)

    def test_rejects_replayed_mismatched_or_unstopped_results(self):
        for key in ("job","build","fingerprint","input","stop"):
            t = copy.deepcopy(self.terminal)
            if key == "job":
                t["job_id"] = "00"*16
            elif key == "build":
                t["execution_manifest"]["runtime_build"] = "00"*32
            elif key == "fingerprint":
                t["execution_manifest"]["request_fingerprint"] = "00"*32
            elif key == "input":
                report = json.loads(t["result"]["stdout"])
                report["input_sha256"] = "00"*32
                t["result"]["stdout"] = json.dumps(report)
            elif key == "stop":
                t["stop_observed"] = False
            with self.subTest(key=key), self.assertRaises(ValueError):
                API["certify"](self.bundle,self.profile,self.accepted,t)


if __name__ == "__main__":
    unittest.main()
