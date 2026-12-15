import io,json,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import allocate
import verify_allocation
D=Path(__file__).resolve().parent
A=(D/'capacity.csv').read_bytes()
B=(D/'jobs.csv').read_bytes()

class TransportWorkflow(unittest.TestCase):
    def setUp(self):
        self.plan,self.cert=allocate.produce(A,B)

    def test_independent_expanded_slots_assignment(self):
        import numpy as np
        from scipy.optimize import linear_sum_assignment
        pools,capacity,jobs,demand,costs=allocate.model(A,B)
        slot_pool=np.repeat(np.arange(len(pools)),capacity)
        unit_job=np.repeat(np.arange(len(jobs)),demand)
        C=np.array([[10**6 if c is None else c for c in row] for row in costs])
        expanded=C[unit_job[:,None],slot_pool]
        i,j=linear_sum_assignment(expanded)
        self.assertEqual(len(i),32)
        self.assertTrue((expanded[i,j]<10**6).all())
        expected=int(expanded[i,j].sum())
        report=verify_allocation.verify(A,B,self.plan,self.cert)
        self.assertEqual(expected,49)
        self.assertEqual(report['cost'],expected)
        self.assertEqual(report['units'],32)
        self.assertTrue(report['optimal'])
        self.assertEqual(report['usage'],[6,4,7,5,6,4])

    def test_reuse_with_changed_original_or_output_stops(self):
        for args in ((A.replace(b'p1,6',b'p1,7'),B,self.plan,self.cert),
                     (A,B.replace(b'j8,3',b'j8,4'),self.plan,self.cert),
                     (A,B,self.plan+b'\n',self.cert),
                     (A,B,self.plan,self.cert+b'\n')):
            with self.subTest(args=args):
                with self.assertRaises(ValueError):verify_allocation.verify(*args)

    def test_feasible_worse_plan_refuses_even_with_correct_new_digest(self):
        M=allocate.model(A,B)
        X,_,cost,_=allocate.optimize(M)
        X[0][0]+=1; X[0][1]-=1; X[1][0]-=1; X[1][1]+=1
        bad=allocate.canonical_plan(M,X)
        proof=json.loads(self.cert)
        proof.update(plan_sha256=allocate.sha(bad),cost=cost+7)
        with self.assertRaisesRegex(ValueError,'negative reduced-cost'):
            verify_allocation.verify(A,B,bad,allocate.exact_json(proof))

    def test_infeasible_eligibility_despite_aggregate_spare(self):
        src=B.replace(b'j1,4,2,3,6,-,12,8',b'j1,4,2,-,-,-,-,-')
        src=src.replace(b'j2,5,1,9,7,5,-,12',b'j2,5,1,-,-,-,-,-')
        with self.assertRaisesRegex(ValueError,'no feasible complete allocation'):
            allocate.produce(A,src)

if __name__=='__main__':
    unittest.main(verbosity=2)
