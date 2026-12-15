#!/usr/bin/env python3
"""Offline fixture/result validation; does not call a Site."""
import argparse
import builtins
import hashlib
import io
import json
import math
import unittest
import contextlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAYLOAD = '83e355f388147f68dd7aaf7d0d90fd2ae656ccfc211be8078dc1fdec198fdd54'
FOREST = 'a686eaa63f767787fe442c383ea201a40cf1e2dd5957baacce28057653312342'
PAST_MEANS = [2.452774808091262, 0.01460900443477309, 0.008700004797192025]
EPS = 2e-12
def digest(b):
    return hashlib.sha256(b).hexdigest()

def require(condition, description):
    if not condition:
        raise ValueError(description)

def read_fixture():
    raw = (HERE/'forest.bin').read_bytes()
    require(len(raw)==33408 and digest(raw)==PAYLOAD, 'bad named payload')
    require(digest(raw[:-192])==FOREST, 'bad model prefix')
    expected = json.loads((HERE/'expected.json').read_text())
    require(expected['forest_sha256']==FOREST and expected['payload_sha256']==PAYLOAD,
            'bad expectation identity')
    return raw, expected

def compare_result(actual, expected):
    require(actual.get('payload_sha256')==PAYLOAD and actual.get('forest_sha256')==FOREST,
            'result pins mismatch')
    require(actual.get('shape')==[16,3] and actual.get('nodes')==1442, 'shape/node mismatch')
    phi,pred = actual['phi'],actual['pred']
    def num(x):
        return type(x) in (int,float) and math.isfinite(x)
    require(isinstance(phi,list) and len(phi)==16
            and all(isinstance(row,list) and len(row)==3 and all(map(num,row)) for row in phi),
            'need all 48 finite explanations')
    require(isinstance(pred,list) and len(pred)==16 and all(map(num,pred)),
            'need all 16 finite predictions')
    differences = {
        'phi_max_error':max(abs(phi[i][j]-expected['phi'][i][j]) for i in range(16) for j in range(3)),
        'path_prediction_max_error':max(abs(x-y) for x,y in zip(pred,expected['path_dependent_pred'])),
        'sklearn_prediction_max_error':max(abs(x-y) for x,y in zip(pred,expected['sklearn_pred'])),
        'recomputed_additivity_max_error':max(abs(math.fsum(row)+expected['baseline']-p) for row,p in zip(phi,pred)),
    }
    means = [sum(abs(r[j]) for r in phi)/16 for j in range(3)]
    differences['historical_aggregate_max_error']=max(abs(x-y) for x,y in zip(means,PAST_MEANS))
    require(num(actual['additivity']) and 0<=actual['additivity']<=EPS, 'nonadditive result')
    require(max(differences.values())<=EPS and means[0]==max(means),'golden mismatch')
    return differences

def host_readonly_adapter(raw):
    """Exercise exact guest source with a no-write binary fixture adapter."""
    code = compile((HERE/'explain.py').read_bytes(), 'explain.py', 'exec')
    def file_open(path, mode):
        require((path,mode)==('/work/input-forest.bin','rb'),'unexpected guest I/O')
        return io.BytesIO(raw)
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        exec(code,{'__builtins__':dict(vars(builtins),open=file_open)})
    return json.loads(out.getvalue())

class Tests(unittest.TestCase):
    def test_pins_and_exact_guest_source(self):
        raw,expected=read_fixture()
        compare_result(host_readonly_adapter(raw),expected)

    def test_input_mutation_refuses_before_explain(self):
        raw,_=read_fixture()
        bad=(raw[:-1],raw+b'\x00',bytes([raw[0]^1])+raw[1:])
        for failure in bad:
            with self.subTest(size=len(failure)):
                with self.assertRaisesRegex(ValueError,'forest payload identity mismatch'):
                    host_readonly_adapter(failure)

    def test_results_never_pass_on_receipt_or_shape_only(self):
        raw,expected=read_fixture()
        good=host_readonly_adapter(raw)
        bad=(
            {**good,'payload_sha256':'0'*64},
            {**good,'phi':good['phi'][:-1]},
            {**good,'pred':good['pred'][:-1]},
            {**good,'additivity':float('nan')},
            {**good,'phi':[[good['phi'][0][0]+0.01,*good['phi'][0][1:]],*good['phi'][1:]]}
        )
        for failure in bad:
            with self.assertRaises(ValueError):
                compare_result(failure,expected)

if __name__ == '__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--result',type=Path,help='Exact guest stdout, not a receipt wrapper')
    args=cli.parse_args()
    if args.result:
        _,expected=read_fixture()
        print(json.dumps(compare_result(json.loads(args.result.read_text()),expected),sort_keys=True))
    else:
        unittest.main(argv=[__file__],verbosity=2)
