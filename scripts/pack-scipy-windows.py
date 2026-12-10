"""Extend the pinned v38 runtime ZIP with a selected upstream SciPy window API."""
import argparse
import gzip
import hashlib
import io
from pathlib import Path
import zipfile

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("base", type=Path)
parser.add_argument("windows_source", type=Path)
parser.add_argument("out", type=Path)
a = parser.parse_args()
base = a.base.read_bytes()
src = a.windows_source.read_bytes()
assert hashlib.sha256(base).hexdigest() == "927e5b5cc75775fc55144a1fd3853744d65ab7d08a3323a06bb3bd4f843b988c"
assert hashlib.sha256(src).hexdigest() == "fed3d78b93bbb4ad09063708023bd2395587324cc6860bd250d1e3bcc970c5b4"
s = src.decode()
def change(old, new):
    global s
    assert s.count(old) == 1
    s = s.replace(old, new, 1)
change("from scipy import linalg, special, fft as sp_fft\n", "from scipy import linalg, special\n")
change("    # Appropriate IDFT and filling up\n", "    from scipy import fft as sp_fft\n\n    # Appropriate IDFT and filling up\n")
doc = '    """Compute the autocorrelation of a real array and crop the result."""\n'
change(doc, doc + "    from scipy import fft as sp_fft\n\n")
assert hashlib.sha256(s.encode()).hexdigest() == "6c786dd5e1100a4d173ca3228cb5c947faa827e085d073a6e6ed4eb610005434"
names = ("hann", "hamming", "blackman", "blackmanharris", "flattop", "bartlett", "tukey", "kaiser", "gaussian")
overlay = {
    "scipy/signal/__init__.py": 'from . import windows\n__all__ = ("windows",)\n',
    "scipy/signal/windows/__init__.py": "from ._windows import " + ", ".join(names) + "\n__all__ = " + repr(names) + "\n",
    "scipy/signal/windows/_windows.py": s,
}
tmp = io.BytesIO()
with zipfile.ZipFile(io.BytesIO(gzip.decompress(base))) as o, zipfile.ZipFile(tmp, "w") as n:
    assert not set(overlay).intersection(o.namelist())
    for i in o.infolist():
        n.writestr(i, o.read(i))
    for name, content in overlay.items():
        n.writestr(zipfile.ZipInfo(name), content, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
packed = gzip.compress(tmp.getvalue(), compresslevel=9, mtime=0)
a.out.write_bytes(packed)
print(hashlib.sha256(packed).hexdigest(), len(packed), "delta", len(packed)-len(base))
