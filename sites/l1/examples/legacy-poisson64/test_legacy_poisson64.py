"""Independent sparse operator oracle for the fixed legacy workload."""
from hashlib import sha256
import json
import subprocess
import sys
import unittest

import numpy as np
from scipy.sparse import diags, kronsum
from scipy.sparse.linalg import spsolve

import wasi_legacy_poisson64 as poisson

N=64
RHS_SHA="82fb9f0845c56c938efe3909e4e60096e7f4da21e886b66edce58893d56a657a"


def independent_operator():
    a=diags((-np.ones(N-1),2*np.ones(N),-np.ones(N-1)),offsets=(-1,0,1),format="csr")
    return kronsum(a,a,format="csr")


class Poisson64(unittest.TestCase):
    def test_legacy_exact_rhs_and_canonical_digest(self):
        a=independent_operator()
        old=(a@np.ones(N*N)).reshape(N,N)
        f=poisson.legacy_rhs()
        np.testing.assert_array_equal(f,old)
        self.assertEqual(f.nbytes,32768)
        self.assertEqual(np.count_nonzero(f),252)
        self.assertEqual(f.sum(),256)
        self.assertEqual(np.sum(f*f),264)
        self.assertEqual(sha256(f.astype("<f8").tobytes(order="C")).hexdigest(),RHS_SHA)

    def test_fixed_solution_against_direct_sparse_oracle(self):
        a=independent_operator()
        f=(a@np.ones(N*N)).reshape(N,N)
        x=poisson.solve(f).ravel()
        ref=spsolve(a,f.ravel())
        np.testing.assert_allclose(x,ref,atol=1e-10,rtol=0)
        self.assertLess(np.linalg.norm(a@x-f.ravel())/np.linalg.norm(f),1e-9)
        self.assertLess(np.max(np.abs(x-1)),1e-7)

    def test_different_nonconstant_manufactured_field(self):
        x,y=np.mgrid[1:N+1,1:N+1]
        truth=np.sin(2*np.pi*x/(N+1))*np.sin(5*np.pi*y/(N+1))+.125
        f=(independent_operator()@truth.ravel()).reshape(N,N)
        self.assertGreater(np.max(np.abs(f-poisson.legacy_rhs())),.5)
        np.testing.assert_allclose(poisson.solve(f),truth,atol=3e-13,rtol=0)
        for invalid in (f[:-1],f.astype(bool),np.full((N,N),float("nan"))):
            with self.assertRaises(ValueError):
                poisson.solve(invalid)

    def test_complete_output_labels_original_api_separately(self):
        r=subprocess.run([sys.executable,"-B",poisson.__file__],capture_output=True,timeout=8)
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(r.stderr,b"")
        self.assertLess(len(r.stdout),4000)
        self.assertEqual(len(r.stdout.splitlines()),1)
        out=json.loads(r.stdout)
        self.assertFalse(out["pyamg_ran"])
        self.assertEqual(out["unknowns"],4096)
        self.assertEqual(out["rhs_sha256"],RHS_SHA)
        self.assertLess(out["relative_residual_l2"],1e-9)
        self.assertLess(out["max_solution_error"],1e-7)


if __name__=="__main__":
    unittest.main()
