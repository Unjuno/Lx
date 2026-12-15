import copy
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

HERE=Path(__file__).resolve().parent
BASE=HERE.parents[3]
sys.path.insert(0,str(BASE/'dispatch'))
sys.path.insert(0,str(HERE))
from make_workflow import PINS,spec_for
from workflow_plan import plan,validate,sha
from workflow_journal import Journal

ORIGIN='https://owner-sandbox.example.invalid/mcp'
BUILD='a'*64
FIXTURE='allocation-reuse-test'
EXPECTED={
    'plan':(165,'6ea7269abd1f01faf68f0c6b356d790523366186903a6bbe17e1c51f991ab437'),
    'certificate':(478,'f31a822a500bfb20e157d42680fffcfaeaa73492bfc28db14aa32c53b9b294ac'),
}

def proof_golden(arguments,result=None):
    args=arguments['arguments']
    receipt={
        'request_id':args['request_id'],'job_id':'b'*32,'attempt_id':'c'*32,
        'request_fingerprint':'d'*64,'state':'succeeded','stop_observed':True,
        'dispatch':'not_requested',
    }
    payload={
        'exit_code':0,'stdout_truncated':False,'stderr_truncated':False,
        'binary_outputs':[{'name':n,'bytes':EXPECTED[n][0],
             'sha256':EXPECTED[n][1],'dataset_id':EXPECTED[n][1],'mime_type':'application/octet-stream'}
            for n in ('plan','certificate')],
    }
    manifest={
        'runtime_build':BUILD,'request_fingerprint':receipt['request_fingerprint'],
        'source_sha256':sha(args['code']),'result_retention':'archived','limits':{'fuel':650000000},
        'datasets':[dict(name=x['name'],dataset_id=x['dataset_id'],offset_bytes=x['offset'],
           length_bytes=x['length'],sha256=x['sha256']) for x in args['inputs']['datasets']],
        'outputs':[dict(x,mime_type='application/octet-stream') for x in args['inputs']['outputs']],
    }
    return receipt,{**receipt,'execution_manifest':manifest,'result':payload}

class ReuseWorkflow(unittest.TestCase):
    def test_specs_pin_sources_and_request_identity(self):
        spec=spec_for(FIXTURE,ORIGIN,BUILD)
        validate(spec)
        a,b=plan(spec,{})['stages']
        self.assertEqual((a['state'],b['state']),('ready','blocked'))
        self.assertEqual(a['tool'],'runner_submit_site_wasi')
        self.assertNotEqual(a['request_id'],b['request_id'])
        self.assertEqual(a['request_id'],plan(copy.deepcopy(spec),{})['stages'][0]['request_id'])
        for altered in (spec_for('different-intent',ORIGIN,BUILD),
                        spec_for(FIXTURE,'https://different.example.invalid/mcp',BUILD)):
            self.assertNotEqual(a['request_id'],plan(altered,{})['stages'][0]['request_id'])
        with self.assertRaises(ValueError):
            validate(spec_for(FIXTURE,'https://a.example.invalid/mcp?private=forbidden',BUILD))

    def test_resume_receipt_only_and_reuse_exact_named_refs(self):
        spec=spec_for(FIXTURE,ORIGIN,BUILD)
        with tempfile.TemporaryDirectory() as temp:
            db=Path(temp)/'receipt.db'
            j=Journal(db,spec)
            a=j.reserve()
            self.assertEqual(a['state'],'reserved')
            j.close()
            j=Journal(db,spec)
            try:
                check=j.reserve()
                self.assertEqual(check['action'],{'tool':'runner_request_receipt',
                  'arguments':{'request_id':a['arguments']['request_id']}})
                receipt,result=proof_golden(a)
                with self.assertRaises(ValueError):
                    j.save_receipt('allocate','https://other.example.invalid/mcp',receipt)
                j.save_receipt('allocate',ORIGIN,receipt)
                self.assertEqual(j.reserve()['action']['tool'],'runner_result')
                wrong=copy.deepcopy(result)
                wrong['execution_manifest']['runtime_build']='e'*64
                with self.assertRaises(ValueError):
                    j.save_result('allocate',ORIGIN,wrong)
                j.save_result('allocate',ORIGIN,result)
                b=j.reserve()
                self.assertEqual(b['stage'],'verify')
                self.assertEqual(b['tool'],'runner_submit_site_wasi')
                inputs=b['arguments']['inputs']['datasets']
                self.assertEqual([x['name'] for x in inputs],['capacity','jobs','plan','certificate'])
                self.assertEqual(len(inputs),4)
                for x in inputs[2:]:
                    size,digest=EXPECTED[x['name']]
                    self.assertEqual((x['offset'],x['length'],x['sha256'],x['dataset_id']),
                                     (0,size,digest,digest))
                self.assertNotEqual(a['arguments']['request_id'],b['arguments']['request_id'])
            finally:
                j.close()

    def test_modified_fixture_fails_without_submitting(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            for filename in PINS:
                shutil.copyfile(HERE/filename,root/filename)
            (root/'capacity.csv').write_bytes((root/'capacity.csv').read_bytes().replace(b'p1,6',b'p1,5'))
            with self.assertRaisesRegex(ValueError,'capacity.csv'):
                spec_for(FIXTURE,ORIGIN,BUILD,root)

if __name__=='__main__':unittest.main(verbosity=2)
