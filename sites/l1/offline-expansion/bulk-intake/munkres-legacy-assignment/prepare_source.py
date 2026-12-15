"""Build the immutable source-only Munkres ZIP, no wheel install."""
import hashlib
import io
import json
from pathlib import Path
import re
import stat
import sys
from zipfile import ZIP_STORED,ZipFile,ZipInfo

src,dst = map(Path,sys.argv[1:])
lock = json.loads(Path(__file__).with_name("source-lock.json").read_bytes())
assert lock["commit"] == "ac8af9e3b6093e4be8e3935829bc7d7fc45a84d2"
pinned = {x["name"]:x["blob"] for x in lock["members"]}
assert len(pinned) == len(lock["members"]) == 3
assert set(pinned) == {"munkres.py","LICENSE.md","setup.py"}
data = {}
for name,sha in pinned.items():
    path = src/name
    assert not path.is_symlink() and re.fullmatch(r"[0-9a-f]{40}",sha)
    with path.open("rb") as f:
        raw = f.read(32769)
    assert 1 <= len(raw) <= 32768
    assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest() == sha
    data[name] = raw
assert re.search(rb'\n__version__\s*=\s*"1[.]1[.]4"\n',data["munkres.py"])
buf = io.BytesIO()
entries = {"munkres.py":data["munkres.py"],"licenses/munkres-1.1.4-LICENSE.md":data["LICENSE.md"]}
with ZipFile(buf,"w",compression=ZIP_STORED,allowZip64=False) as z:
    for name, raw in sorted(entries.items()):
        info = ZipInfo(name,(1980,1,1,0,0,0))
        info.create_system = 3
        info.external_attr = (stat.S_IFREG | 0o644)<<16
        z.writestr(info,raw)
out = buf.getvalue()
with ZipFile(io.BytesIO(out)) as z:
    assert z.testzip() is None and set(z.namelist()) == set(entries)
    assert all(z.read(name) == raw for name,raw in entries.items())
with dst.open("xb") as f:
    f.write(out)
print(json.dumps({"archive_bytes":len(out),"sha256":hashlib.sha256(out).hexdigest(),
                  "archive_entries":len(entries),"official_wheel_verified":False},sort_keys=True))
