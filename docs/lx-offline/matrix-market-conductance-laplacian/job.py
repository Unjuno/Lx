"""Matrix Market conductance graph -> authentic SciPy sparse Laplacian."""
from base64 import b64decode,b64encode
from hashlib import sha256
from io import BytesIO
import json
import re
from zipfile import ZipFile
import numpy as np
import scipy.sparse as sp
import upstream_mmio as mmio

HEADER=b"%%MatrixMarket matrix coordinate integer symmetric"
META=b"% weights=conductance-mS"
DIGITS=re.compile(rb"[0-9]{1,7}")

def require(ok,reason):
    if not ok: raise ValueError(reason)

def unsigned(line):
    fields=line.split()
    require(len(fields)==3 and all(DIGITS.fullmatch(t) for t in fields),"coordinate triple")
    return tuple(int(t) for t in fields)

def check(raw):
    require(0<len(raw)<=8192 and b"\r" not in raw and raw.endswith(b"\n"),"ASCII input size/framing")
    ls=raw.splitlines()
    require(len(ls)>=3 and ls[0]==HEADER and ls[1]==META,"Matrix Market weighted adjacency schema")
    n,m,k=unsigned(ls[2])
    require(n==m and 1<=n<=48 and k<=256 and len(ls)==3+k,"shape/count")
    for row in ls[3:]:
        i,j,w=unsigned(row)
        require(1<=j<i<=n and 1<=w<=1000000,"strictly lower positive integer edges only")
    return n,k

def process(raw):
    n,k=check(raw)
    A=mmio.mmread(BytesIO(raw),spmatrix=False).tocsr().astype(np.int64)
    A.sum_duplicates(); A.sort_indices()
    if A.shape!=(n,n) or A.dtype!=np.dtype('int64') or A.diagonal().any() or (A!=A.T).nnz:
        raise ValueError("unexpected genuine scipy.sparse adjacency")
    degree=np.asarray(A.sum(axis=1),dtype=np.int64).reshape(-1)
    D=sp.diags_array(degree,offsets=0,shape=A.shape,format="csr",dtype=np.int64)
    L=(D-A).tocsr()
    L.eliminate_zeros(); L.sort_indices()
    require(not np.asarray(L.sum(axis=1)).any(),"conservation")
    out=BytesIO()
    mmio.mmwrite(out,L,comment="laplacian=degree-minus-adjacency\nweights=conductance-mS",field="integer",symmetry="general")
    blob=out.getvalue()
    C=mmio.mmread(BytesIO(blob),spmatrix=False).tocsr().astype(np.int64)
    require(C.shape==L.shape and not (C!=L).nnz,"upstream re-read mismatch")
    return dict(input_sha256=sha256(raw).hexdigest(),matrix_sha256=sha256(blob).hexdigest(),
                matrix_base64=b64encode(blob).decode("ascii"),declared_edges=k,logical_edges=A.nnz//2,
                n=n,degree=degree.tolist(),output_nnz=L.nnz,dtype=str(L.dtype))

def run(path):
    with ZipFile(path) as z, z.open("source.txt") as f:
        raw=b64decode(f.read(10924),validate=True)
        require(not f.read(1),"project transfer bound")
    result=json.dumps(process(raw),sort_keys=True,separators=(",",":"))
    require(len(result.encode("ascii"))+1<=4000,"ordinary output envelope limit")
    print(result)

if __name__=="__main__":
    run("/work/project.zip")
