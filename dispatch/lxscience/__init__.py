"""Small, bounded scientific helpers for LX; NOT a scipy replacement.

Uses the existing NumPy and mpmath builds. Only finite real FP64 samples,
two-sided inference, explicit limits and documented degeneracy errors.
"""
from collections import namedtuple
from math import isfinite, sqrt
import numpy as np

__version__ = "0.1.0"
MAX_VECTOR = 16384
MAX_DESIGN_VALUES = 16384
WelchResult = namedtuple("WelchResult", "statistic pvalue df")
CorrelationResult = namedtuple("CorrelationResult", "statistic pvalue")

def _vector(x, minimum=1):
    raw = np.asarray(x)
    if raw.ndim != 1 or not minimum <= raw.size <= MAX_VECTOR or raw.dtype.kind not in "iuf":
        raise ValueError("expected bounded one-dimensional real numeric sample")
    a = raw.astype(np.float64, copy=False)
    if not np.isfinite(a).all():
        raise ValueError("nonfinite sample")
    return a

def _beta(a, b, x):
    # Import lazily: FFT/interpolation/design work does not need mpmath.
    import mpmath as mp
    with mp.workdps(40):
        p = mp.betainc(mp.mpf(a), mp.mpf(b), 0, mp.mpf(x), regularized=True)
        v = float(p)
    if not isfinite(v) or not 0 <= v <= 1:
        raise ArithmeticError("invalid beta probability")
    return v

def _t_two_sided(t, df):
    if not isfinite(t) or not isfinite(df) or df <= 0:
        raise ArithmeticError("invalid t statistic or degrees of freedom")
    # x = df/(df+t*t), evaluated without squaring an unbounded t.
    u = abs(t) / sqrt(df)
    x = (1 / u) / (u + 1 / u) if u > 1 else 1 / (1 + u*u)
    return _beta(df/2, 0.5, x)

def welch_ttest(x, y):
    """Independent-sample Welch test, two-sided, ddof=1.

    Both-constant and numerically singular samples are rejected; no NaN policy,
    paired samples, weights, multiple-test correction or exact small-sample
    claim. Inputs are converted to real FP64; assumes independent samples.
    """
    a, b = _vector(x, 2), _vector(y, 2)
    scale = max(float(np.max(np.abs(a))), float(np.max(np.abs(b))))
    if scale == 0:
        raise ValueError("zero variance in both samples")
    a, b = a/scale, b/scale
    va, vb = float(np.var(a, ddof=1))/a.size, float(np.var(b, ddof=1))/b.size
    total = va+vb
    if total <= 0 or not isfinite(total):
        raise ValueError("zero or unresolved sample variance")
    t = float(np.mean(a)-np.mean(b))/sqrt(total)
    # Normalize variance contributions before squaring.
    df = 1 / ((va/total)**2/(a.size-1) + (vb/total)**2/(b.size-1))
    return WelchResult(t, _t_two_sided(t, df), df)

def _corr(a,b):
    if a.size != b.size:
        raise ValueError("sample length mismatch")
    def unit(v):
        scale = float(np.max(np.abs(v)))
        if scale == 0:
            raise ValueError("constant sample")
        w = v/scale
        w = w-float(np.mean(w))
        s = float(np.linalg.norm(w))
        if s == 0 or not isfinite(s):
            raise ValueError("constant or unresolved sample")
        return w/s
    r=float(np.dot(unit(a),unit(b)))
    if not isfinite(r):
        raise ArithmeticError("nonfinite correlation")
    return max(-1.0,min(1.0,r))

def pearsonr(x,y):
    """Pearson r with normal-null two-sided p-value, n>=3, nonconstant samples."""
    a,b=_vector(x,3),_vector(y,3)
    r=_corr(a,b)
    p=_beta((a.size-2)/2,0.5,(1-abs(r))*(1+abs(r)))
    return CorrelationResult(r,p)

def rank_average(x):
    """One-based average ranks, with stable ordering and exact FP64 ties."""
    a=_vector(x)
    order=np.argsort(a,kind="stable")
    ordered=a[order]
    r=np.empty(a.size,dtype=np.float64)
    i=0
    while i<a.size:
        j=i+1
        while j<a.size and ordered[j]==ordered[i]:
            j+=1
        r[order[i:j]]=(i+j+1)/2
        i=j
    return r

def spearmanr(x,y):
    """Spearman rho; two-sided asymptotic t p-value (not exact permutation p)."""
    a,b=_vector(x,3),_vector(y,3)
    r=_corr(rank_average(a),rank_average(b))
    return CorrelationResult(r,_beta((a.size-2)/2,0.5,(1-abs(r))*(1+abs(r))))

def linear_interp(x,y,query):
    """Piecewise linear interpolation, finite real vectors, no extrapolation."""
    a,b,q=_vector(x,2),_vector(y,2),_vector(query)
    if a.size!=b.size or not np.all(a[1:]>a[:-1]):
        raise ValueError("x must be strictly increasing with matching y")
    if np.any(q<a[0]) or np.any(q>a[-1]):
        raise ValueError("extrapolation is not supported")
    z=np.interp(q,a,b)
    if not np.isfinite(z).all():
        raise ArithmeticError("nonfinite interpolation")
    return z

def rfft_spectrum(x, sample_spacing=1.0):
    """Real FFT with NumPy normalization; return frequency and complex bins."""
    a=_vector(x,2)
    if not isinstance(sample_spacing,(int,float)) or isinstance(sample_spacing,bool) or not isfinite(sample_spacing) or sample_spacing<=0:
        raise ValueError("sample spacing must be finite and positive")
    f=np.fft.rfftfreq(a.size,d=sample_spacing)
    z=np.fft.rfft(a)
    if not np.isfinite(f).all() or not np.isfinite(z).all():
        raise ArithmeticError("nonfinite spectrum")
    return f,z

def latin_hypercube(n, dimensions, seed):
    """Seeded randomized Latin hypercube on [0,1), one point per stratum/dim."""
    if type(n) is not int or type(dimensions) is not int or not 1<=n<=2048 or not 1<=dimensions<=32 or n*dimensions>MAX_DESIGN_VALUES:
        raise ValueError("design exceeds bounded shape")
    if type(seed) is not int or not 0<=seed<2**64:
        raise ValueError("seed must be uint64")
    rng=np.random.Generator(np.random.PCG64(seed))
    out=np.empty((n,dimensions),dtype=np.float64)
    for j in range(dimensions):
        out[:,j]=(rng.permutation(n)+rng.random(n))/n
    return out
