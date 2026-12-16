"""Byte-stream-only adaptation of official SciPy FortranFile."""
from hashlib import sha256
from pathlib import Path
source=Path("original_fortran.py").read_bytes()
expected="957a46f2204968783f59826f97e93586f878604f3fd377e2ca8d88a81417aff5"
if sha256(source).hexdigest()!=expected:
    raise ValueError("wrong SciPy original")
s=source.decode()
mapping={
"        nb.tofile(self._fp)":"        self._fp.write(nb.tobytes(order='C'))",
"            item.tofile(self._fp)":"            self._fp.write(item.tobytes(order='C'))",
"            r = np.fromfile(self._fp, dtype=dtype, count=num_blocks)":"            data_bytes = self._fp.read(dtype.itemsize * num_blocks)\n            if len(data_bytes) != dtype.itemsize * num_blocks:\n                raise FortranFormattingError(\"End of file in the middle of a record\")\n            r = np.frombuffer(data_bytes, dtype=dtype, count=num_blocks).copy()",
}
for needle,replace in mapping.items():
    if s.count(needle)!=(2 if "nb.tofile" in needle else 1):
        raise ValueError("unexpected source")
    s=s.replace(needle,replace)
Path("stream_fortran.py").write_bytes(s.encode())
