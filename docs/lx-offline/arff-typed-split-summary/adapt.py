"""Remove ctypes-dependent global CSV field maximum; job bounds rows locally."""
from pathlib import Path
from hashlib import sha256

raw=Path("original_arff.py").read_bytes()
if sha256(raw).hexdigest()!="e146416605af0146340f2a0cbe3e866f0315727e987f3040b090d5f0861e9004":
    raise ValueError("upstream SciPy source mismatch")
s=raw.decode()
excess="    # This can not be done in a per reader basis, and relational fields\n    # can be HUGE\n    csv.field_size_limit(int(ctypes.c_ulong(-1).value // 2))\n\n"
assert s.count("import ctypes\n")==s.count(excess)==1
Path("stream_arff.py").write_bytes(s.replace("import ctypes\n","").replace(excess,"").encode())
