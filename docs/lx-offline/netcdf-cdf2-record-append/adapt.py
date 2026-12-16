"""Preserve original CDF decoder/writer; only make unavailable mmap explicitly optional."""
from pathlib import Path
from hashlib import sha256
original=Path("original_netcdf.py").read_bytes()
if sha256(original).hexdigest()!="4e83b5fc69ee272a477f7bf3bace7910ec7fea860f2afe43e4bbc308c74d373d":
    raise ValueError("upstream source mismatch")
old=b"import mmap as mm"
hook=b"        if self.use_mmap:\n            self._mm = mm.mmap"
assert original.count(old)==original.count(hook)==1
data=original.replace(old,b"try:\n    import mmap as mm\nexcept ImportError:\n    mm = None")
data=data.replace(hook,b"        if self.use_mmap:\n            if mm is None:\n                raise NotImplementedError('mmap is not available in this runtime')\n            self._mm = mm.mmap")
Path("stream_netcdf.py").write_bytes(data)
