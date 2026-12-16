"""Independent desktop compiled fast-matrix-market reader, not the guest parser."""
import io,json,sys
from base64 import b64decode
from hashlib import sha256
from pathlib import Path
from scipy.io import mmread,mminfo
from threadpoolctl import threadpool_limits

def main():
    raw=Path("input.mtx").read_bytes()
    v=json.load(sys.stdin); blob=b64decode(v["matrix_base64"],validate=True)
    with threadpool_limits(limits=1):
        assert mmread.__module__=="scipy.io._fast_matrix_market"
        a_m=mminfo(io.BytesIO(raw)); l_m=mminfo(io.BytesIO(blob))
        A=mmread(io.BytesIO(raw)).tocsr(); L=mmread(io.BytesIO(blob)).tocsr()
        deg=A.sum(axis=1).A1
        reconstructed=-A
        reconstructed.setdiag(deg)
        reconstructed.eliminate_zeros()
        assert l_m==(v["n"],v["n"],v["output_nnz"],"coordinate","integer","general")
        assert a_m==(v["n"],v["n"],v["declared_edges"],"coordinate","integer","symmetric")
        assert L.dtype.kind=="i" and str(L.dtype)=="int64" and deg.tolist()==v["degree"]
        assert L.shape==A.shape and (reconstructed!=L).nnz==0
    print(json.dumps(dict(reader=mmread.__module__,dtype=str(L.dtype),output=list(l_m),
                          matrix_sha256=sha256(blob).hexdigest()),sort_keys=True))

if __name__=="__main__":main()
