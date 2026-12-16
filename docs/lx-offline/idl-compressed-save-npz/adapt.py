"""Allow owned BytesIO streams for the original SciPy IDL reader."""
from pathlib import Path
from hashlib import sha256
orig=Path('original_idl.py').read_bytes()
if sha256(orig).hexdigest()!="3718a06c360c1da8b8b9afc195ffe0706d94e895632d90529dcd1ffcfa580aa1":
    raise ValueError("wrong original source")
inp=b"    f = open(file_name, 'rb')"
out=b"            fout = open(uncompressed_file_name, 'w+b')"
assert orig.count(inp)==orig.count(out)==1
data=orig.replace(inp,b"    f = file_name if hasattr(file_name, 'read') else open(file_name, 'rb')")
data=data.replace(out,b"            fout = (uncompressed_file_name if hasattr(uncompressed_file_name, 'write')\n                    else open(uncompressed_file_name, 'w+b'))")
Path('stream_idl.py').write_bytes(data)
