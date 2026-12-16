import copy,json,struct,re,unittest
from pathlib import Path
from data_soc import SCHEMA,frame,parse,certify
A=json.loads("{\"schema\":\"lx.scs.user-soc.v1\",\"n\":3,\"z\":1,\"l\":1,\"q\":3,\"rows\":[{\"columns\":[1,2],\"values\":[1,1],\"b\":3},{\"columns\":[1],\"values\":[1],\"b\":2},{\"columns\":[0],\"values\":[-1],\"b\":0},{\"columns\":[1],\"values\":[-2],\"b\":-1},{\"columns\":[2],\"values\":[-3],\"b\":1}],\"objective\":[1,0,0]}\n")
R=dict(schema=SCHEMA,solver="3.2.7",status=1,iter=32,x=[5,2,1],s=[0,0,5,3,4],y=[-2.4,1.2,1,-.6,-.8],pobj=5,dobj=5)
def enc(o):return json.dumps(o,separators=(",",":")).encode()
class Tests(unittest.TestCase):
    def test_exact(self):
        c=certify(enc(A),enc(R)+b"\n")
        self.assertEqual((c["primal"],c["dual"],set(c["metrics"].values())),("5","5",{"0"}))
    def test_frame(self):
        b=frame(enc(A))
        self.assertEqual((len(b),struct.unpack_from("<8sIIIII",b)),(132,(b"LXSCSU01",3,1,1,3,6)))
        self.assertEqual(struct.unpack_from("<5i",b,28),(3,2,0,-1,1))
    def test_producer_schema(self):
        s=Path(__file__).with_name("solve_data_soc.c").read_text()
        self.assertEqual(re.findall(r'^#define SCHEMA "([^"]+)"$',s,re.M),[SCHEMA])
        self.assertIn('" SCHEMA "',s)
    def test_structural_rejects(self):
        for a in [dict(A,n=True),dict(A,n=7),dict(A,q=2),dict(A,q=6),dict(A,l=8),
                  dict(A,objective=[1,0,0,0]),dict(A,objective=[1.0,0,0]),dict(A,rows=A["rows"][:4]),
                  b'{"schema":2,"schema":1}',dict(A,extra=True)]:
            with self.subTest(a=a),self.assertRaises(ValueError):parse(a if isinstance(a,bytes) else enc(a))
        for change in [dict(columns=[1,1]),dict(columns=[2,1]),dict(columns=[1,3]),
                       dict(values=[0,1]),dict(values=[65,-1]),dict(b=-65),dict(columns=[])]:
            a=copy.deepcopy(A);a["rows"][0].update(change)
            with self.subTest(change=change),self.assertRaises(ValueError):parse(enc(a))
    def test_false_output_rejects(self):
        for r in [dict(R,status=2),dict(R,solver="other"),dict(R,x=[4,2,1]),dict(R,s=[0,0,5,4,4]),
                  dict(R,y=[-2.4,-1.2,1,-.6,-.8]),dict(R,y=[-2.4,1.2,.5,-.6,-.8]),
                  dict(R,dobj=4),dict(R,s=[0,.1,5,3,4]),dict(R,x=[5,False,1])]:
            with self.subTest(r=r),self.assertRaises(ValueError):certify(enc(A),enc(r)+b"\n")
if __name__=="__main__":unittest.main(verbosity=2)
