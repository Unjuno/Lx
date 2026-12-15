"""Host-only checks of user-supplied rectangular inputs and the named-output contract."""
from contextlib import redirect_stdout
from hashlib import sha256
import io
import json
from math import isfinite
import struct
import unittest
from unittest.mock import patch

import numpy as np
import screened_cg_rhs as cg


def make_fixture(h,w):
    def integer_truth(i,j):
        if not (0<=i<h and 0<=j<w):
            return 0
        return ((i+3)*(j+5)+7*i-11*j)%31-15

    truth=[]; rhs=[]
    for i in range(h):
        for j in range(w):
            v=integer_truth(i,j)
            truth.append(v/32)
            neighbors=sum(integer_truth(a,b) for a,b in ((i-1,j),(i+1,j),(i,j-1),(i,j+1)))
            rhs.append((13*v-3*neighbors)/32)
    data=struct.pack("<"+"d"*len(rhs),*rhs)
    return truth,data


def header(h,w,rhs):
    return json.dumps({"schema":cg.SCHEMA,"rows":h,"cols":w,
                       "rhs_sha256":sha256(rhs).hexdigest()}).encode()


class NamedGridTests(unittest.TestCase):
    def test_rectangular_problem_against_dense_host_oracle(self):
        h,w=9,13
        truth,raw=make_fixture(h,w)
        data,r=cg.solve_input(*cg.parse_grid(header(h,w,raw)),raw)
        got=np.frombuffer(data,dtype="<f8")
        A=np.diag(np.full(h*w,13.0))
        for i in range(h):
            for j in range(w):
                for a,b in ((i-1,j),(i+1,j),(i,j-1),(i,j+1)):
                    if 0<=a<h and 0<=b<w:
                        A[i*w+j,a*w+b]=-3
        independent=np.linalg.solve(A,np.frombuffer(raw,dtype="<f8"))
        np.testing.assert_allclose(independent,truth,atol=1e-12,rtol=0)
        np.testing.assert_allclose(got,independent,atol=1e-7,rtol=0)
        self.assertEqual(r["solution_sha256"],sha256(data).hexdigest())
        self.assertLessEqual(r["relative_residual"],1e-9)

    def test_at_cell_cap_regular_work_and_zero(self):
        for dims in ((96,96),(72,128)):
            h,w=dims
            truth,raw=make_fixture(h,w)
            data,r=cg.solve_input(*cg.parse_grid(header(h,w,raw)),raw)
            np.testing.assert_allclose(np.frombuffer(data,dtype="<f8"),truth,atol=1e-7,rtol=0)
            self.assertTrue(0 < r["steps"] <= 64)
            self.assertLessEqual(r["relative_residual"],1e-9)
        raw=bytes(8*8*8)
        data,r=cg.solve_input(*cg.parse_grid(header(8,8,raw)),raw)
        self.assertEqual((data,r["steps"],r["relative_residual"]),(raw,0,0.0))

    def test_shape_hash_and_numeric_refusals(self):
        for h,w in ((True,8),(8,False),(7,13),(96,97),(129,8),(128,128)):
            with self.assertRaises(ValueError):
                cg.parse_grid(header(h,w,b""))
        for raw in (b"", b"{}", b'{"schema":"a","schema":"b"}',b" "*513):
            with self.assertRaises(ValueError):
                cg.parse_grid(raw)
        _,raw=make_fixture(8,8)
        for bad,expected in ((raw[:-1],sha256(raw).hexdigest()),(raw,"0"*64),
                    (struct.pack("<d",float("nan"))+raw[8:],None),
                    (struct.pack("<d",1e101)+raw[8:],None)):
            with self.assertRaises(ValueError):
                cg.solve_input(8,8,expected or sha256(bad).hexdigest(),bad)

    def test_named_output_simulation_and_short_write_rejection(self):
        h,w=8,9
        truth,rhs=make_fixture(h,w)
        def file(name,mode):
            self.assertEqual(mode,"rb")
            self.assertIn(name,("/work/input-grid.bin","/work/input-rhs.bin"))
            return io.BytesIO(header(h,w,rhs) if name.endswith("grid.bin") else rhs)
        blobs=[]
        stream=io.StringIO()
        def sink(fd,part):
            self.assertEqual(fd,7)
            blobs.append(bytes(part))
            return len(part)
        with patch("builtins.open",side_effect=file),patch.object(cg.os,"write",side_effect=sink):
            with patch.dict(cg.os.environ,{"L1_OUTPUT_FDS":'{"solution":7}'},clear=True):
                with redirect_stdout(stream):
                    cg.main()
        data=b"".join(blobs); r=json.loads(stream.getvalue())
        np.testing.assert_allclose(np.frombuffer(data,dtype="<f8"),truth,atol=1e-7,rtol=0)
        self.assertEqual(r["solution_sha256"],sha256(data).hexdigest())
        with patch("builtins.open",side_effect=file),patch.object(cg.os,"write",return_value=1):
            with patch.dict(cg.os.environ,{"L1_OUTPUT_FDS":'{"solution":7}'},clear=True):
                with self.assertRaises(OSError):
                    cg.main()


if __name__=="__main__":
    unittest.main()
