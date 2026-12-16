"""Read-only verification of an official source tarball; never extract."""
import hashlib,json,sys,tarfile
from pathlib import Path
manifest=json.loads(Path(__file__).with_name("upstream-full-tree.json").read_bytes())
pins={file["path"]:file for file in manifest["files"]}
seen=set()
root=None
with tarfile.open(sys.argv[1],"r|*") as file:
    for member in file:
        parts=member.name.rstrip("/").split("/")
        if any(p in ("",".","..") for p in parts):
            raise SystemExit("unsafe path")
        root=root or parts[0]
        if parts[0]!=root:
            raise SystemExit("multiple roots")
        if member.isdir():
            continue
        name="/".join(parts[1:])
        if not member.isfile() or name not in pins or name in seen:
            raise SystemExit("unexpected or duplicate file: "+name)
        pin=pins[name]
        if pin["size"]!=member.size:
            raise SystemExit("size mismatch: "+name)
        h=hashlib.sha1(f"blob {member.size}".encode()+bytes([0]))
        with file.extractfile(member) as content:
            for chunk in iter(lambda:content.read(1<<20),b""):
                h.update(chunk)
        if h.hexdigest()!=pin["sha"]:
            raise SystemExit("blob mismatch: "+name)
        seen.add(name)
if seen!=pins.keys():
    raise SystemExit("archive incomplete")
print(json.dumps({"verified_blobs":len(seen),"commit":manifest["commit"],"tree":manifest["tree"]}))
