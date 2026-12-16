"""Host-only checks using saved authentic A/B evidence; no guest launcher."""
import json
from pathlib import Path
import tempfile
import unittest

import continuation_contract as contract

ROOT=Path(__file__).resolve().parent
def raw(x):return (json.dumps(x,sort_keys=True,indent=2)+"\n").encode()

class ContinuationContract(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        home=Path(self.temp.name)
        self.context={}
        helper=contract.runpy.run_path(str(ROOT/"project_tool.py"))["scope"]
        for label,name in (("a","start.json"),("b","next.json")):
            saved=json.loads((ROOT/("terminal-"+label+".json")).read_bytes())
            bundle,profile,*_=helper["prepare"]((ROOT/name).read_bytes(),saved["profile"]["request_id"],saved["runtime_build"])
            work=home/label;work.mkdir()
            (work/"project.zip").write_bytes(bundle);(work/"manifest.json").write_bytes(raw(profile))
            a=work/"accepted.json";t=work/"terminal.json"
            a.write_bytes(raw(saved["accepted"]));t.write_bytes(raw(saved["result"]))
            self.context[label]=(work,a,t,contract.hash_bytes(a.read_bytes()),contract.hash_bytes(t.read_bytes()))

    def test_exact_two_jobs_and_prepare_third(self):
        data,link=contract.make_next(*self.context["a"],[3.4,4.2,5.5,7.5])
        self.assertEqual(data,(ROOT/"next.json").read_bytes())
        self.assertEqual(contract.verify_link(*self.context["a"],data,link),link)
        third,chain=contract.make_next(*self.context["b"],[7.8,8.0])
        self.assertEqual(contract.read_workload(third)[0]["t0"],7.5)
        self.assertNotEqual(chain["predecessor"]["job_id"],link["predecessor"]["job_id"])
        self.assertEqual(contract.verify_link(*self.context["b"],third,chain),chain)

    def test_receipt_hash_and_swap(self):
        a=list(self.context["a"]);a[3]="0"*64
        with self.assertRaises(ValueError):contract.make_next(*a,[3.4])
        b=list(self.context["b"]);a=list(self.context["a"])
        a[2]=b[2];a[4]=b[4]
        with self.assertRaises(ValueError):contract.make_next(*a,[3.4])

    def test_forged_checkpoint_even_with_recomputed_checksum(self):
        raw_data,link=contract.make_next(*self.context["a"],[3.4])
        altered=json.loads(raw_data);altered["checkpoint"]["state"][0]+=.01
        altered["checkpoint_sha256"]=contract.digest(altered["checkpoint"])
        encoded=raw(altered)
        contract.read_workload(encoded)
        link.update(checkpoint_sha256=altered["checkpoint_sha256"],continuation_input_sha256=contract.hash_bytes(encoded))
        with self.assertRaises(ValueError):contract.verify_link(*self.context["a"],encoded,link)

    def test_foreign_model_and_rewound_time(self):
        data,_=contract.make_next(*self.context["a"],[3.4])
        changed=json.loads(data);changed["model"]["loss"]+=.01
        with self.assertRaises(ValueError):contract.read_workload(raw(changed))
        with self.assertRaises(ValueError):contract.make_next(*self.context["a"],[2.8])

    def test_unknown_stop_or_command_data(self):
        p,a,t,pa,_=self.context["a"]
        terminal=json.loads(t.read_bytes());terminal["stop_observed"]=False
        t.write_bytes(raw(terminal))
        with self.assertRaises(ValueError):
            contract.make_next(p,a,t,pa,contract.hash_bytes(t.read_bytes()),[3.4])
        link={}
        with self.assertRaises(ValueError):
            contract.verify_link(*self.context["a"],b'{"schema":1,"mode":"continue","code":"not a supported field"}',
                                 dict(link,schema="lx.continuation-link/v1"))

if __name__=="__main__":unittest.main()
