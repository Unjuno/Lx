"""Check the legacy archived NetworkX members against the exact cached wheel."""
import gzip
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import sys
from zipfile import ZipFile

wheel, batch = map(Path, sys.argv[1:])
def read(path, size, digest):
    with path.open("rb") as f:
        data = f.read(size + 1)
    assert len(data) == size and hashlib.sha256(data).hexdigest() == digest
    return data

original = read(wheel, 2142205, "e3fd2c13a7814cee3746340d8d7f8598a67f16a58bf47fb7f8793fab6efca1b0")
compressed = read(batch, 16527849, "89133e50063713f3ac4c741daf9aad7da5dc372e15dad8f28c4e2e9c080b6503")
with gzip.GzipFile(fileobj=io.BytesIO(compressed)) as stream:
    archived = stream.read(16757400 + 1)
assert len(archived) == 16757400 and hashlib.sha256(archived).hexdigest() == "a6d036aba55ba3b02d0d2ecfc75b28c97bddf70dc0aa87d47d539a0b61bb8e37"

def is_package(name):
    return name.startswith(("networkx/", "networkx-3.7.dist-info/"))

def production_member(info):
    return is_package(info.filename) and not info.is_dir() and not any(
        part in ("tests", "test", "examples", "benchmarks", "__pycache__")
        for part in PurePosixPath(info.filename).parts
    ) and info.filename != "networkx-3.7.dist-info/RECORD"

patched = "networkx/utils/decorators.py"
with ZipFile(io.BytesIO(original)) as a, ZipFile(io.BytesIO(archived)) as b:
    retained = sorted(i.filename for i in a.infolist() if production_member(i))
    got = sorted(i.filename for i in b.infolist() if is_package(i.filename))
    assert len(set(retained)) == len(retained) == 295 and got == retained
    changes = [name for name in retained if a.read(name) != b.read(name)]
    assert changes == [patched]
    upstream = a.read(patched)
    pairs = ((b"import bz2\n", b"def _open_bz2(*args, **kwargs):\n    import bz2\n    return bz2.BZ2File(*args, **kwargs)\n\n"),
             (b'".bz2": bz2.BZ2File', b'".bz2": _open_bz2'))
    for original_text, replacement in pairs:
        assert upstream.count(original_text) == 1
        upstream = upstream.replace(original_text, replacement)
    assert b.read(patched) == upstream
    assert b.read("networkx-3.7.dist-info/METADATA").startswith(
        b"Metadata-Version: 2.4\nName: networkx\nVersion: 3.7\n")
print(json.dumps({"retained":len(retained),"unchanged":len(retained)-1,"compatibility_patch":patched,
                  "wheel_install":False}, sort_keys=True))
