"""Independent exact integer sparse oracle and host SciPy verification."""
import copy
import json
from pathlib import Path
import unittest

from scipy_sparse_csr_solve import solve_sparse

HERE=Path(__file__).resolve().parent


def fixture():
    return json.loads((HERE/"sparse-input.json").read_text())


def oracle(f):
    pairs={}
    for i,j,v in f["coo"]:
        pairs[i,j]=pairs.get((i,j),0)+v
    indptr=[0]
    indices,data=[],[]
    for i in range(f["size"]):
        for j in range(f["size"]):
            v=pairs.get((i,j),0)
            if v:
                indices.append(j)
                data.append(v)
        indptr.append(len(indices))
    x=f["solution_oracle"]
    rhs=[sum(pairs.get((i,j),0)*x[j] for j in range(f["size"])) for i in range(f["size"])]
    return indptr,indices,data,rhs,len(pairs)


class TestSparseMatrix(unittest.TestCase):
    def test_canonical_csr_and_solve(self):
        f=fixture(); got=solve_sparse(f)
        ptr,indices,data,rhs,pairs=oracle(f)
        self.assertEqual(got["csr"]["indptr"],ptr)
        self.assertEqual(got["csr"]["indices"],indices)
        self.assertEqual(got["csr"]["data"],data)
        self.assertEqual(got["csr"]["indices_dtype"],"int32")
        self.assertEqual(got["csr"]["value_dtype"],"float64")
        self.assertEqual(got["coo_nnz"],15)
        self.assertEqual(got["csr_before_zeros"],pairs)
        self.assertEqual(got["csr_nnz"],12)
        self.assertEqual(rhs,f["rhs"])
        self.assertEqual(got["solution_rounded"],f["solution_oracle"])
        self.assertLessEqual(got["residual_inf"],1e-12)

    def test_old_two_by_two_sanity_case(self):
        f={"size":2,"coo":[[0,0,2],[0,1,-1],[1,0,-1],[1,1,2]],"rhs":[1,1],"solution_oracle":[1,1]}
        out=solve_sparse(f)
        self.assertEqual(out["solution_rounded"],[1,1])
        self.assertEqual(out["csr"]["indptr"],[0,2,4])

    def test_invalid_indices_or_value_refused(self):
        for triplet in ([4,0,3],[-1,0,3],[True,0,3],[0,0,float("nan")],[0,0,10**10]):
            x=fixture(); x["coo"].append(triplet)
            with self.subTest(triplet=triplet),self.assertRaises(ValueError):
                solve_sparse(x)


if __name__=="__main__":
    unittest.main()
