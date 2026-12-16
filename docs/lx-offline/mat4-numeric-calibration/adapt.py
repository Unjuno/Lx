"""Strict no-fallback path adapter for missing SciPy MATLAB Cython helpers."""
from hashlib import sha256
from pathlib import Path

base=Path("original_mio4.py").read_bytes()
if sha256(base).hexdigest()!="5bd15a17baf285b4f5d131201dcba8bd9926ef0db3214ded0ed9dbe602256254":
    raise ValueError("wrong official reader")
orig=b"from ._mio_utils import squeeze_element, chars_to_strings"
replacement=b"""# The WASI profile has no _mio_utils native extension. Reject both paths.
def _unsupported_optional_matlab_path(*args, **kwargs):
    raise NotImplementedError("MATLAB Level-4 string conversion and squeezing are not admitted")
squeeze_element = chars_to_strings = _unsupported_optional_matlab_path"""
assert base.count(orig)==1
Path("lxlevel4/_mio4.py").write_bytes(base.replace(orig,replacement))
