"""One bounded real SuperLU solve on a mounted fixed sparse matrix + RHS."""
import base64
import hashlib
import json
import struct
import zlib
import numpy as np
import scipy
from scipy.sparse import csc_matrix, issparse
from scipy.sparse.linalg import spsolve
from scipy.sparse.linalg._dsolve import _superlu

PIN="dd4e620ec739d5e0725b72fd5f1c895af84e06a2c834528bd3239a91e8eb2ed6"
with open("/work/dataset.bin","rb") as f:
    raw=f.read(19157)
assert len(raw)==19156 and hashlib.sha256(raw).hexdigest()==PIN
assert scipy.__version__=="1.18.1" and np.__version__=="2.5.4"
assert _superlu.__spec__.origin=="built-in"
magic,version,n,nnz=struct.unpack_from("<4sHHI",raw)
assert (magic,version,n,nnz)==(b"LS52",1,512,2508)
records=np.frombuffer(raw,dtype=np.dtype([("row","<u2"),("col","<u2"),("value","<i2")]),offset=12,count=nnz)
a=csc_matrix((records["value"].astype(np.float64),(records["row"],records["col"])),shape=(n,n))
assert issparse(a) and a.format=="csc" and a.has_canonical_format and a.nnz==nnz
rhs=np.frombuffer(raw,dtype="<f8",offset=12+nnz*6,count=n)
x=spsolve(a,rhs,permc_spec="COLAMD",use_umfpack=False)
assert x.shape==(n,) and x.dtype==np.float64 and np.isfinite(x).all()
residual=a@x-rhs
solution=np.asarray(x,dtype="<f8").tobytes()
encoded=zlib.compress(solution,level=9)
line=json.dumps({"scipy":scipy.__version__,"numpy":np.__version__,"native_superlu":_superlu.__spec__.origin,
    "input_sha256":PIN,"shape":[n,n],"nnz":int(a.nnz),"format":a.format,"dtype":str(a.dtype),
    "permc_spec":"COLAMD","use_umfpack":False,"solution_bytes":len(solution),
    "solution_sha256":hashlib.sha256(solution).hexdigest(),"solution_encoding":"zlib+base64+f64le",
    "solution_b64":base64.b64encode(encoded).decode("ascii"),"compressed_bytes":len(encoded),
    "b_norm_inf":float(np.max(np.abs(rhs))),"max_abs_residual":float(np.max(np.abs(residual)))},
    allow_nan=False,sort_keys=True,separators=(",",":"))
assert len(line.encode("utf-8"))+1<4000,"bounded proof would exceed stdout"
print(line,flush=True)
