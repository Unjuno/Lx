"""Bounded bipartite analysis with the original QuTiP 5.2.0 public APIs."""
from hashlib import sha256
import json
from math import isfinite

MAX_INPUT=4096
MAX_OUTPUT=3900
INPUT_TOL=1e-10
STATE_TOL=2e-8

class DensityError(ValueError):
    pass

def need(test, reason):
    if not test:
        raise DensityError(reason)

def distinct(pairs):
    m={}
    for k,v in pairs:
        need(k not in m,"duplicate_key")
        m[k]=v
    return m

def bad_number(s):
    raise DensityError("invalid_number")

def scalar(x):
    def part(v):
        need(type(v) in (int,float) and -1<=v<=1,"invalid_component")
        return v
    if type(x) is list:
        need(len(x)==2,"invalid_complex")
        z=complex(part(x[0]),part(x[1]))
    else:
        z=complex(part(x))
    need(abs(z)<=1,"invalid_component")
    return z

def accepts_psd(a):
    # Pivot-free Cholesky on the Hermitian part of rho + tolerance * identity.
    n=len(a)
    work=[[(a[i][j]+a[j][i].conjugate())/2 for j in range(n)] for i in range(n)]
    for i in range(n):
        pivot=work[i][i].real+INPUT_TOL
        if pivot<=0:
            return False
        for r in range(i+1,n):
            for c in range(i+1,n):
                work[r][c]-=work[r][i]*work[i][c]/pivot
    return True

def parse(raw):
    need(type(raw) is bytes and 0<len(raw)<=MAX_INPUT,"input_byte_limit")
    try:
        d=json.loads(raw.decode("utf-8"),object_pairs_hook=distinct,parse_constant=bad_number)
    except DensityError:
        raise
    except (ValueError,UnicodeError,RecursionError):
        raise DensityError("invalid_json") from None
    need(type(d) is dict and set(d)=={"format","dims","density"},"invalid_fields")
    need(d["format"]=="lx-qutip-bipartite-v1","invalid_format")
    dims=d["dims"]
    need(type(dims) is list and len(dims)==2
         and all(type(x) is int and x in (2,3) for x in dims)
         and dims[0]*dims[1]<=6,"unsupported_bipartite_dims")
    n=dims[0]*dims[1]
    rho=d["density"]
    need(type(rho) is list and len(rho)==n and all(type(row) is list and len(row)==n for row in rho),
         "density_shape_mismatch")
    mat=[[scalar(z) for z in row] for row in rho]
    need(max(abs(mat[i][j]-mat[j][i].conjugate()) for i in range(n) for j in range(n))<=1e-12,
         "density_not_hermitian")
    need(abs(sum(mat[i][i] for i in range(n))-1)<=INPUT_TOL,"density_not_normalized")
    need(accepts_psd(mat),"density_not_positive")
    return dims,mat

def pack(x):
    z=complex(x)
    need(isfinite(z.real) and isfinite(z.imag) and abs(z.imag)<=STATE_TOL,"invalid_real_result")
    return float(format(z.real,".12g")) if z.real else 0.0

def encode_matrix(a):
    return [[[pack(z.real),pack(z.imag)] for z in row] for row in a]

def analyze(raw):
    dims,mat=parse(raw)
    import numpy as np
    import qutip as q
    need(q.__version__=="5.2.0","unexpected_qutip_version")
    state=q.Qobj(np.array(mat,dtype=complex),dims=[dims,dims],dtype="dense")
    a=state.ptrace(0,dtype="dense")
    b=state.ptrace(1,dtype="dense")
    pt=q.partial_transpose(state,[0,1],method="dense")
    values=[pack(x) for x in state.eigenenergies(sparse=False)]
    values_pt=[pack(x) for x in pt.eigenenergies(sparse=False)]
    traces=[]
    for s,n in zip((state,a,b,pt),(dims[0]*dims[1],*dims,dims[0]*dims[1])):
        actual=s.full()
        need(actual.shape==(n,n) and np.isfinite(actual).all()
             and np.max(np.abs(actual-actual.conj().T))<=STATE_TOL,"invalid_quantum_result")
        trace_error=abs(complex(s.tr())-1)
        need(trace_error<=STATE_TOL,"trace_drift")
        traces.append(pack(trace_error))
    need(min(values)>=-STATE_TOL
         and all(min(s.eigenenergies(sparse=False))>=-STATE_TOL for s in (a,b)),
         "unexpected_negative_density_eigenvalue")
    neg=pack(q.negativity(state,1,method="eigenvalues"))
    logneg=pack(q.negativity(state,1,method="eigenvalues",logarithmic=True))
    need(abs(neg-sum(max(-x,0) for x in values_pt))<=STATE_TOL,"negativity_spectrum_mismatch")
    metrics={"negativity":neg,"log_negativity_bits":logneg,
             "entropy_ab_bits":pack(q.entropy_vn(state,base=2)),
             "entropy_a_bits":pack(q.entropy_vn(a,base=2)),"entropy_b_bits":pack(q.entropy_vn(b,base=2)),
             "mutual_information_bits":pack(q.entropy_mutual(state,0,1,base=2)),
             "purity":pack(state.purity()),
             "concurrence":pack(q.concurrence(state)) if dims==[2,2] else None}
    return {"format":"lx-qutip-bipartite-result-v1","model_sha256":sha256(raw).hexdigest(),
            "library":"QuTiP 5.2.0","dims":dims,
            "reduced_a":encode_matrix(a.full()),"reduced_b":encode_matrix(b.full()),
            "eigenvalues_ab":values,"pt_b_eigenvalues":values_pt,"metrics":metrics,
            "trace_error_ab_a_b_pt":traces}

def entry(path="/work/model.json", allow_expected_error=False):
    raw=None
    fail=False
    try:
        with open(path,"rb") as src:
            raw=src.read(MAX_INPUT+1)
        result=analyze(raw)
    except (OSError,DensityError) as e:
        result={"format":"lx-qutip-bipartite-error-v1","error":str(e) if isinstance(e,DensityError)
                else "model_unreadable","model_sha256":sha256(raw).hexdigest() if raw is not None else None}
        fail=True
    encoded=json.dumps(result,allow_nan=False,separators=(",",":"))
    need(len(encoded)+1<=MAX_OUTPUT,"result_too_large")
    print(encoded)
    if fail and not allow_expected_error:
        raise SystemExit(2) from None
