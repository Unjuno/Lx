"""Independent exact tap-and-delay arithmetic plus impulse DTFT."""
from fractions import Fraction
import mpmath as mp

def reference(b,a,x,zi):
    b=[Fraction(float(v))/Fraction(float(a)) for v in b]
    x=list(map(lambda v:Fraction(float(v)),x))
    init=list(map(lambda v:Fraction(float(v)),zi))
    # Direct indexed weights; no convolution routine and no target state update.
    n=len(x); m=len(b)-1
    full=[sum((b[j]*x[k-j] for j in range(m+1) if 0<=k-j<n),Fraction(0))
          +(init[k] if k<m else 0) for k in range(n+m)]
    return full[:n],full[n:]

def compare(ref,got):
    errors=[abs(float(a)-float(b)) for a,b in zip(ref,got,strict=True)]
    if any(e>2e-13*max(1.,abs(float(v))) for e,v in zip(errors,ref,strict=True)):
        raise ValueError("FIR boundary/output mismatch")
    return max(errors,default=0.)

def dtft(h,f,fs):
    with mp.workdps(80):
        return complex(sum(mp.mpf(float(v))*mp.expj(-2*mp.pi*mp.mpf(float(f))*k/fs) for k,v in enumerate(h)))
