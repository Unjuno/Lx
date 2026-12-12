"""Build a bounded mean-percentile profile from pinned SciPy v1.18.1 sources."""
import argparse
import hashlib
from pathlib import Path
import zipfile

UPSTREAM_COMMIT = "e4e854eaa8f18d807cd3496028e257e36caa93cc"
PINS = {
    "scipy/stats/_resampling.py": "3977e3718809ff6772dbee247c506f1257c9a624",
    "LICENSE.txt": "1032aece8a8109d67f238de6865d8b08e750a8c0",
    "scipy/stats/_axis_nan_policy.py": "5b47171d2667e066af9a6e74c6a0fb739f8d9480",
    "scipy/stats/_common.py": "4011d425cc4afea3c7ee8937526b13f1f92b0850",
    "scipy/stats/_warnings_errors.py": "57bc8fcabd7a0f382960046cd253bbc74d4b76e4",
    "scipy/stats/_quantile.py": "cd3756f23138ae04cfabb7b47dfaa24a47c4c10a"
}

INIT = '''"""Bounded scalar percentile CI using pinned SciPy code; not scipy.stats."""
import numpy as np
from ._resampling import bootstrap as _upstream_bootstrap

__all__ = ["percentile_mean"]

def percentile_mean(values, *, n_resamples=999, seed=0):
    """Return 95% percentile confidence interval for a finite 1-D sample mean."""
    arr = np.asarray(values, dtype=np.float64)
    if arr.ndim != 1 or not 2 <= arr.size <= 256 or not np.isfinite(arr).all():
        raise ValueError("need 2-256 finite values in one dimension")
    if type(n_resamples) is not int or not 2 <= n_resamples <= 4096:
        raise ValueError("n_resamples must be an integer in [2,4096]")
    if type(seed) is not int or not 0 <= seed < 2**64:
        raise ValueError("seed must be a nonnegative 64-bit integer")
    result = _upstream_bootstrap((arr,), np.mean, method="percentile",
                                batch=64, n_resamples=n_resamples,
                                rng=np.random.default_rng(seed))
    bounds = (float(result.confidence_interval.low), float(result.confidence_interval.high))
    if not np.isfinite(bounds).all():
        raise ValueError("nonfinite bootstrap confidence interval")
    return bounds
'''

def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError("unexpected source patch context")
    return text.replace(old,new,1)

def build(src, target):
    contents = {"lx_bootstrap/__init__.py":INIT.encode("utf-8")}
    for name, expected in PINS.items():
        payload = (src/name).read_bytes()
        git_blob = b"blob " + str(len(payload)).encode("ascii") + b"\0" + payload
        if hashlib.sha1(git_blob,usedforsecurity=False).hexdigest() != expected:
            raise ValueError("upstream Git blob does not match published pin: "+name)
        basename = Path(name).name
        if basename == "_resampling.py":
            s = replace_once(payload.decode("utf-8"),"\nfrom scipy import stats\n","\nfrom ._quantile import quantile\n")
            s = replace_once(s,"stats.quantile(theta_hat_b, interval, axis=-1)","quantile(theta_hat_b, interval, axis=-1)")
            payload = s.encode("utf-8")
        if basename == "_quantile.py":
            payload = replace_once(payload.decode("utf-8"),"from scipy.stats._axis_nan_policy import","from ._axis_nan_policy import").encode("utf-8")
        contents["lx_bootstrap/"+basename] = payload
    with zipfile.ZipFile(target, "x") as z:
        for name,payload in sorted(contents.items()):
            z.writestr(zipfile.ZipInfo(name),payload,
                       compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("upstream_tree",type=Path)
    p.add_argument("target_zip",type=Path)
    args = p.parse_args()
    build(args.upstream_tree,args.target_zip)
    print(args.target_zip.stat().st_size,hashlib.sha256(args.target_zip.read_bytes()).hexdigest())
