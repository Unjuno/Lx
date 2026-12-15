"""Independent exhaustive face-oracle and certificate tests."""
from fractions import Fraction as Q
from itertools import product
import json
import random
import subprocess
import sys
import unittest

import wasi_budgeted_qp as qp


def face_oracle(target, weight, cap, budget):
    """Minimize over every face with exact algebra; no sorted breakpoints."""
    best = None
    for faces in product((-1, 0, 1), repeat=len(target)):
        free = [i for i,s in enumerate(faces) if s == 0]
        x = [Q(cap[i] if s==1 else 0) for i,s in enumerate(faces)]
        if free:
            m=(sum(x)+sum(target[i] for i in free)-budget)/sum(Q(1,weight[i]) for i in free)
            for i in free:
                x[i]=Q(target[i])-m/weight[i]
        if sum(x)!=budget or any(not 0<=a<=u for a,u in zip(x,cap)):
            continue
        f=sum(Q(w,2)*(a-t)**2 for w,a,t in zip(weight,x,target))
        key=(f,tuple(x))
        best=min(best,key) if best is not None else key
    return best


class BoundedQP(unittest.TestCase):
    def test_fixed_mixed_free_upper_and_lower_with_certificate(self):
        t,w,u,b=((4,-1,2,1),(1,2,4,8),(1,5,3,3),Q(29,8))
        known=(Q(1),Q(0),Q(7,4),Q(7,8))
        self.assertEqual(face_oracle(t,w,u,b),(Q(91,16),known))
        self.assertEqual(qp.solve(t,w,u,b),(known,Q(91,16),Q(1)))
        self.assertEqual(qp.certify(t,w,u,b,qp.solve(t,w,u,b)),
                         ((0,3,0,0),(2,0,0,0)))

    def test_independent_face_enumeration_with_endpoints_and_coincident_breakpoints(self):
        rng=random.Random(218)
        for n in range(1,6):
            for _ in range(20):
                t=tuple(rng.randrange(-2,4) for i in range(n))
                w=tuple(rng.choice((1,2,3,7)) for i in range(n))
                u=tuple(rng.randrange(4) for i in range(n))
                b=Q(rng.randrange(-2,2*sum(u)+3),2)
                ref=face_oracle(t,w,u,b)
                got=qp.solve(t,w,u,b)
                self.assertEqual(None if got is None else (got[1],got[0]),ref)
                if got is not None:
                    qp.certify(t,w,u,b,got)

    def test_infeasible_and_bad_contract_never_emit_optimum(self):
        self.assertIsNone(qp.solve((1,2),(1,1),(0,2),Q(9,4)))
        self.assertIsNone(qp.solve((1,2),(1,1),(0,2),-1))
        for t,w,u,b in (((),(),(),0),((1,),(0,),(2,),1),((1,),(1,),(-1,),1),
                        ((1,),(1,),(2,),True),((1,),(1,),(2,),1.0),
                        ((1,),(1,),(2,),Q(1,1025)),((1,)*9,(1,)*9,(2,)*9,1),
                        ((1001,),(1,),(2,),1),((1,),(129,),(2,),1)):
            with self.subTest(args=(t,w,u,b)),self.assertRaises(ValueError):
                qp.solve(t,w,u,b)

    def test_certificate_rejects_wrong_objective_feasibility_and_dual(self):
        t,w,u,b=((4,-1,2,1),(1,2,4,8),(1,5,3,3),Q(29,8))
        x,f,lam=qp.solve(t,w,u,b)
        for changed in ((x,f+1,lam),(x,f,lam+1),((0,*x[1:]),f,lam),
                        ((Q(1),Q(0),Q(3,2),Q(9,8)),f,lam)):
            with self.assertRaises(ArithmeticError):
                qp.certify(t,w,u,b,changed)

        feasible=(Q(1),Q(0),Q(3,2),Q(9,8))
        valid_f=sum(Q(wi,2)*(xi-ti)**2 for wi,xi,ti in zip(w,feasible,t))
        with self.assertRaisesRegex(ArithmeticError,"stationarity"):
            qp.certify(t,w,u,b,(feasible,valid_f,lam))

        # On all-saturated faces the unique primal point need not have a
        # unique equality multiplier. Test the certificate, not that choice.
        self.assertEqual(qp.certify((3,-3),(1,1),(2,4),2,((2,0),5,0)),
                         ((0,3),(1,0)))

    def test_fixed_stdout_is_complete_and_certificate_is_exact(self):
        r=subprocess.run([sys.executable,"-B",qp.__file__],capture_output=True,text=True,timeout=4)
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(r.stderr,"")
        self.assertEqual(len(r.stdout.splitlines()),1)
        self.assertEqual(json.loads(r.stdout),{
            "budget":"29/8","equality_dual":"1","feasibility_residual":"0",
            "lower_dual":["0","3","0","0"],"objective":"91/16",
            "point":["1","0","7/4","7/8"],"upper_dual":["2","0","0","0"],
        })


if __name__=="__main__":
    unittest.main()
