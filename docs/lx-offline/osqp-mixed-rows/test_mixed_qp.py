import copy,hashlib,json,re,struct,unittest
from pathlib import Path
from mixed_qp import frame,parse,certify,SCHEMA
A=json.loads("{\"schema\":\"lx.osqp.mixed-rows.v1\",\"p_diag\":[4,5,3],\"p_offdiag\":[1,-1],\"q\":[-9,-8,3],\"lower\":[0,0,0],\"upper\":[4,4,4],\"rows\":[{\"lower\":4,\"upper\":4,\"columns\":[0,1,2],\"values\":[1,1,1]},{\"lower\":-4,\"upper\":0,\"columns\":[0,2],\"values\":[1,-1]},{\"lower\":3,\"upper\":8,\"columns\":[1,2],\"values\":[1,1]}]}\n")
R=dict(schema=SCHEMA,osqp="1.0.0",status=1,iter=25,x=[1,2,1],dual=[1,2,-3,0,0,0],value=-8.5)
def enc(v):return json.dumps(v,separators=(",",":")).encode()
class Tests(unittest.TestCase):
    def test_producer_schema(self):
        source=Path(__file__).with_name("solve_mixed_qp.c").read_text()
        self.assertEqual(re.findall(r'^#define SCHEMA "([^"]+)"
        c=certify(enc(A),enc(R)+b"\n")
        self.assertEqual((c["objective"],c["dual_bound"]),("-17/2","-17/2"))
        self.assertEqual(set(c["metrics"].values()),{"0"})
    def test_frame(self):
        wire=frame(enc(A)); self.assertEqual(len(wire),172)
        self.assertEqual(struct.unpack_from("<8sIII",wire),(b"LXOSQPM1",3,3,7))
        self.assertEqual(struct.unpack_from("<4i",wire,100),(0,3,5,7))
    def test_refuse_rows(self):
        for edit in [dict(columns=[0,0,2]),dict(columns=[1,0,2]),dict(columns=[0,1,3]),
                     dict(values=[1,0,1]),dict(values=[1,True,1]),dict(values=[1,256.0,1]),
                     dict(lower=5),dict(upper=-257),dict(columns=[]),dict(unsupported=1)]:
            a=copy.deepcopy(A); a["rows"][0].update(edit)
            with self.subTest(edit=edit),self.assertRaises(ValueError):parse(enc(a))
    def test_refuse_counts(self):
        for a in [dict(A,rows=[]),dict(A,rows=A["rows"]*3),dict(A,rows=[A["rows"][0]]*8+[A["rows"][1]]),
                  dict(A,p_diag=[4,2,3]),dict(A,upper=[0,4,4]),dict(A,p_diag=[4]*8,p_offdiag=[0]*7,q=[0]*8,lower=[0]*8,upper=[4]*8,
                      rows=[dict(lower=0,upper=2,columns=list(range(8)),values=[1]*8) for _ in range(4)])]:
            with self.subTest(a=a),self.assertRaises(ValueError):parse(enc(a))
    def test_refuse_outputs(self):
        for model,result in [(A,dict(R,dual=[1,-2,3,0,0,0])),(dict(A,rows=A["rows"][:2]),R),
                             (dict(A,p_offdiag=[1,0]),R),(A,dict(R,value=-8)),(A,dict(R,x=[1,1,2]))]:
            with self.subTest(result=result),self.assertRaises(ValueError):certify(enc(model),enc(result)+b"\n")
if __name__=="__main__":unittest.main(verbosity=2)
,source,re.M),[SCHEMA])
        self.assertIn('" SCHEMA "',source)
    def test_exact(self):
        c=certify(enc(A),enc(R)+b"\n")
        self.assertEqual((c["objective"],c["dual_bound"]),("-17/2","-17/2"))
        self.assertEqual(set(c["metrics"].values()),{"0"})
    def test_frame(self):
        wire=frame(enc(A)); self.assertEqual(len(wire),172)
        self.assertEqual(struct.unpack_from("<8sIII",wire),(b"LXOSQPM1",3,3,7))
        self.assertEqual(struct.unpack_from("<4i",wire,100),(0,3,5,7))
    def test_refuse_rows(self):
        for edit in [dict(columns=[0,0,2]),dict(columns=[1,0,2]),dict(columns=[0,1,3]),
                     dict(values=[1,0,1]),dict(values=[1,True,1]),dict(values=[1,256.0,1]),
                     dict(lower=5),dict(upper=-257),dict(columns=[]),dict(unsupported=1)]:
            a=copy.deepcopy(A); a["rows"][0].update(edit)
            with self.subTest(edit=edit),self.assertRaises(ValueError):parse(enc(a))
    def test_refuse_counts(self):
        for a in [dict(A,rows=[]),dict(A,rows=A["rows"]*3),dict(A,rows=[A["rows"][0]]*8+[A["rows"][1]]),
                  dict(A,p_diag=[4,2,3]),dict(A,upper=[0,4,4]),dict(A,p_diag=[4]*8,p_offdiag=[0]*7,q=[0]*8,lower=[0]*8,upper=[4]*8,
                      rows=[dict(lower=0,upper=2,columns=list(range(8)),values=[1]*8) for _ in range(4)])]:
            with self.subTest(a=a),self.assertRaises(ValueError):parse(enc(a))
    def test_refuse_outputs(self):
        for model,result in [(A,dict(R,dual=[1,-2,3,0,0,0])),(dict(A,rows=A["rows"][:2]),R),
                             (dict(A,p_offdiag=[1,0]),R),(A,dict(R,value=-8)),(A,dict(R,x=[1,1,2]))]:
            with self.subTest(result=result),self.assertRaises(ValueError):certify(enc(model),enc(result)+b"\n")
if __name__=="__main__":unittest.main(verbosity=2)
