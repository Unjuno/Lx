"""Verified legacy sparse operations: COO -> CSR -> SuperLU solve."""
import json
from pathlib import Path
import sys
import warnings

import numpy as np
import scipy
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import MatrixRankWarning, spsolve


def solve_sparse(spec):
    n=spec["size"]
    trips=spec["coo"]
    b=spec["rhs"]
    if (type(n) is not int or not 1<=n<=32 or not isinstance(trips,list)
            or not 1<=len(trips)<=256 or not isinstance(b,list) or len(b)!=n
            or any(type(v) is not int or abs(v)>10**8 for v in b)):
        raise ValueError("bounded integer sparse input")
    for t in trips:
        if (not isinstance(t,list) or len(t)!=3 or type(t[0]) is not int or type(t[1]) is not int
                or not (0<=t[0]<n and 0<=t[1]<n) or type(t[2]) is not int or abs(t[2])>10**8):
            raise ValueError("bounded COO coordinate or value")
    rows,cols,values=zip(*trips)
    a=coo_matrix((np.asarray(values,dtype=np.float64),
                  (np.asarray(rows,dtype=np.int32),np.asarray(cols,dtype=np.int32))),shape=(n,n))
    c=a.tocsr()
    c.sum_duplicates()
    before=int(c.nnz)
    c.eliminate_zeros()
    c.sort_indices()
    if not c.has_canonical_format:
        raise RuntimeError("noncanonical CSR")
    rhs=np.asarray(b,dtype=np.float64)
    with warnings.catch_warnings():
        warnings.simplefilter("error", MatrixRankWarning)
        answer=spsolve(c,rhs,use_umfpack=False)
    if not np.isfinite(answer).all():
        raise ValueError("unresolved sparse solution")
    residual=float(np.max(np.abs(c@answer-rhs)))
    return {
        "shape":list(c.shape),"coo_nnz":int(a.nnz),"csr_before_zeros":before,"csr_nnz":int(c.nnz),
        "csr":{
            "indptr":c.indptr.tolist(),"indices":c.indices.tolist(),"data":c.data.tolist(),
            "indices_dtype":str(c.indices.dtype),"value_dtype":str(c.data.dtype),
        },
        "rhs":b,"solution_rounded":[round(float(v),12) for v in answer],"residual_inf":residual,
    }


def main():
    if (sys.platform!="wasi" or scipy.__version__!="1.18.1" or np.__version__!="2.5.4"
            or any("/python315.zip/" not in m.__file__ for m in (scipy,np))):
        raise RuntimeError("wrong archived sparse SciPy environment")
    fix=json.loads(Path("/work/sparse-input.json").read_bytes())
    a=solve_sparse(fix)
    control={"size":2,"coo":[[0,0,2],[0,1,-1],[1,0,-1],[1,1,2]],"rhs":[1,1]}
    b=solve_sparse(control)
    if a["solution_rounded"]!=fix["solution_oracle"] or b["solution_rounded"]!=[1,1]:
        raise AssertionError("unexpected sparse solution")
    if max(a["residual_inf"],b["residual_inf"])>1e-12:
        raise AssertionError("sparse residual exceeds tolerance")
    print(json.dumps({"sparse":a,"legacy_2x2":b,
                      "package":{"scipy":scipy.__version__,"numpy":np.__version__}},
                     sort_keys=True,separators=(",",":")),end="")


if __name__=="__main__":
    main()
