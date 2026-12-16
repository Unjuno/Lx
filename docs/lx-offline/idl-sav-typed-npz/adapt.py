"""Return scoped upstream source with one input stream compatibility change."""
from hashlib import sha256
from pathlib import Path
def source(path=Path("original_idl.py")):
    data=path.read_bytes()
    if sha256(data).hexdigest()!="3718a06c360c1da8b8b9afc195ffe0706d94e895632d90529dcd1ffcfa580aa1":
        raise ValueError("wrong source")
    old=b"    f = open(file_name, 'rb')"
    assert data.count(old)==1
    return data.replace(old,b"    f = file_name if hasattr(file_name, 'read') else open(file_name, 'rb')")
