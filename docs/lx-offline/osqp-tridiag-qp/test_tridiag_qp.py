import json,unittest
from fractions import Fraction as Q
from tridiag_qp import parse,frame,certify,inverse_form,SCHEMA
A=dict(schema=SCHEMA,p_diag=[4,5,3],p_offdiag=[1,-1],q=[-7,-9,0],lower=[0,0,0],upper=[1,4,4],budget=4)
R=dict(schema=SCHEMA,osqp="1.0.0",status=1,iter=25,x=[1,2,1],dual=[-1,2,0,0],value=-11.5)
def enc(o):return json.dumps(o,separators=(",",":")).encode()
class Tests(unittest.TestCase):
    def test_exact(self):
        c=certify(enc(A),enc(R)+b"\n")
        self.assertEqual((c["objective"],c["dual_bound"]),("-23/2","-23/2"))
        self.assertEqual(set(c["metrics"].values()),{"0"})
    def test_inverse(self):
        # Independent exact elimination by determinants/minors for this 3x3.
        # adj(P)=[[14,-3,-1],[-3,12,4],[-1,4,19]], determinant 53.
        a=[[14,-3,-1],[-3,12,4],[-1,4,19]]
        for v in [[1,2,3],[0,1,-2],[-5,3,0]]:
            self.assertEqual(inverse_form(A["p_diag"],A["p_offdiag"],list(map(Q,v))),
              sum(Q(vi*vj*a[i][j],53) for i,vi in enumerate(v) for j,vj in enumerate(v)))
    def test_input(self):
        b=frame(enc(A))
        self.assertEqual((len(b),b[:16]),(72,b"LXOSQPT1\x03\0\0\0\x04\0\0\0"))
        for bad in [dict(A,p_offdiag=[1]),dict(A,p_offdiag=[1,-1,0]),dict(A,p_offdiag=[4,-1]),
                    dict(A,p_diag=[4,2,3]),dict(A,p_offdiag=[1,True]),dict(A,p_offdiag=[1,1.2]),
                    dict(A,budget=0),dict(A,budget=9),dict(A,upper=[0,4,4]),dict(A,lower=[3,0,0]),
                    dict(A,p=[[4,1,0]]),dict(A,p_diag=[4]*9),dict(A,q=[-7,-9,257])]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):parse(enc(bad))
    def test_bad_output(self):
        for model,bad in [(dict(A,p_offdiag=[0,0]),R),(A,dict(R,dual=[-1,-2,0,0])),
                          (A,dict(R,x=[1,1,2])),(A,dict(R,value=-11.4)),(A,dict(R,status=True))]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):certify(enc(model),enc(bad)+b"\n")
if __name__=="__main__":unittest.main(verbosity=2)
