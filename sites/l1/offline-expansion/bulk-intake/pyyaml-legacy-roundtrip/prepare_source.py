"""Rebuild exact tagged PyYAML source, without a native extension or install."""
import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import stat
import zipfile

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("sources",type=Path)
p.add_argument("zip",type=Path)
a = p.parse_args()
def unique(pairs):
    result = {}
    for k,v in pairs:
        if k in result:
            raise ValueError("duplicate lock key")
        result[k] = v
    return result

lock = json.loads(Path(__file__).with_name("source-lock.json").read_bytes(), object_pairs_hook=unique)
assert (lock["version"],lock["commit"]) == ("6.0.4","575f0e87bcc3b95f4df8da4aaddb0bef4e4553fc")
files = {}
for spec in lock["members"]:
    name = spec["path"]
    src = PurePosixPath(name)
    assert name in ("LICENSE","setup.py") or re.fullmatch(r"lib/yaml/[a-z_]+\.py",name)
    assert name not in files and re.fullmatch(r"[0-9a-f]{40}",spec["git_blob"])
    loc = a.sources
    for part in src.parts:
        loc = loc/part
        assert not loc.is_symlink()
    with loc.open("rb") as f:
        data = f.read(131073)
    assert 0 < len(data) <= 131072
    blob = hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
    assert blob == spec["git_blob"],"wrong Git blob: "+name
    files[name] = data
assert len(files) == 19
assert b"\nVERSION = '6.0.4'\n" in files.pop("setup.py")
assert b"\n__version__ = '6.0.4'\n" in files["lib/yaml/__init__.py"]
entries = {name.removeprefix("lib/"):data for name,data in files.items() if name.startswith("lib/yaml/")}
entries["licenses/PyYAML-6.0.4.txt"] = files["LICENSE"]
buf = io.BytesIO()
with zipfile.ZipFile(buf,"w",allowZip64=False) as z:
    for name,data in sorted(entries.items()):
        info = zipfile.ZipInfo(name,(1980,1,1,0,0,0))
        info.create_system = 3
        info.external_attr = (stat.S_IFREG | 0o644)<<16
        z.writestr(info,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
raw = buf.getvalue()
assert len(raw) <= 256*1024
with zipfile.ZipFile(io.BytesIO(raw)) as z:
    assert z.testzip() is None and sorted(z.namelist()) == sorted(entries)
    assert all(z.read(name) == data for name,data in entries.items())
with a.zip.open("xb") as f:
    f.write(raw)
print(json.dumps({"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),
                  "packed_members":len(entries),"verified_git_members":len(files)+1,
                  "wheel_install":False},sort_keys=True))
