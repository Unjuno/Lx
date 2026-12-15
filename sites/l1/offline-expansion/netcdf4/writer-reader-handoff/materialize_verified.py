import base64, hashlib, json, sys
from pathlib import Path
out=Path(sys.argv[1]).resolve(strict=True)
items=json.loads(sys.stdin.read())
manifest={}
for item in items:
    p=(out/item["name"]).resolve()
    if not p.is_relative_to(out) or p.exists():
        raise ValueError("refusing invalid/existing staged path")
    if item["encoding"]=="base64":
        src=base64.b64decode("".join(item["data"].splitlines()),validate=True)
    elif item["encoding"]=="utf-8":
        src=item["data"].encode("UTF-8")
    else: raise ValueError("unexpected encoding")
    sha=hashlib.sha1(b"blob "+str(len(src)).encode()+b"\x00"+src).hexdigest()
    if sha!=item["sha"]: raise ValueError("Git blob pin: "+p.name)
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open("xb") as f: f.write(src)
    manifest[item["name"]]={"bytes": len(src),"git_blob":sha,"sha256":hashlib.sha256(src).hexdigest()}
print(json.dumps(manifest,sort_keys=True))

