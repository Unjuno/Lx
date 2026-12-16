import sys,time,unittest
from run_pipes_once import capture

class CaptureTest(unittest.TestCase):
    def call(self, code, **kw):
        return capture([sys.executable,"-c",code],**kw)
    def test_success(self):
        self.assertEqual(self.call("print('ok')"),(0,b"ok\n",b"",None))
    def test_exact_boundary(self):
        self.assertEqual(self.call("import os;os.write(1,b'x'*2000)"),(0,b"x"*2000,b"",None))
    def test_stdout_overflow(self):
        rc,a,b,reason=self.call("import os,time;os.write(1,b'x'*2001);time.sleep(10)")
        self.assertLess(rc,0);self.assertEqual((a,b,reason),(b"x"*2000,b"","stdout_overflow"))
    def test_stderr_overflow(self):
        rc,a,b,reason=self.call("import os,time;os.write(2,b'x'*2001);time.sleep(10)")
        self.assertLess(rc,0);self.assertEqual((a,b,reason),(b"",b"x"*2000,"stderr_overflow"))
    def test_timeout(self):
        t=time.monotonic()
        rc,a,b,reason=self.call("import time;time.sleep(10)",wall=.15)
        self.assertLess(rc,0);self.assertEqual((a,b,reason),(b"",b"","timeout"));self.assertLess(time.monotonic()-t,2)
    def test_closed_pipes_timeout(self):
        rc,a,b,reason=self.call("import os,time;os.close(1);os.close(2);time.sleep(10)",wall=.15)
        self.assertLess(rc,0);self.assertEqual((a,b,reason),(b"",b"","timeout"))

if __name__=="__main__":
    unittest.main(verbosity=2)
