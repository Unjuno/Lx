"""Reconstruct the v38 build and seed the editable source checkout without fetching dependencies."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import tarfile

root = Path(__file__).resolve().parent
p = argparse.ArgumentParser(description=__doc__)
p.add_argument("--parts", type=Path, default=root / "parts")
p.add_argument("--checkout", type=Path, default=root.parent)
p.add_argument("--project-id", required=True, help="A new or existing owner-private Sites project ID")
a = p.parse_args()
if not re.fullmatch(r"appgprj_[a-z0-9]{16,80}", a.project_id):
    p.error("invalid Sites project ID")
m = json.loads((root / "manifest.json").read_bytes())
if m.get("schema") != 1:
    raise SystemExit("unsupported manifest")
archive = io.BytesIO()
for i, chunk in enumerate(m["parts"]):
    name = f"v38.tar.gz.part-{i:03}"
    if name != chunk["name"]:
        raise SystemExit("part order mismatch")
    b = (a.parts / name).read_bytes()
    if len(b) != chunk["bytes"] or hashlib.sha256(b).hexdigest() != chunk["sha256"]:
        raise SystemExit("bad part: " + name)
    archive.write(b)
if archive.tell() != m["archive_bytes"] or hashlib.sha256(archive.getbuffer()).hexdigest() != m["archive_sha256"]:
    raise SystemExit("archive mismatch")
archive.seek(0)
dest = a.checkout.resolve()
dest.mkdir(parents=True, exist_ok=True)
if any((dest / leaf).exists() for leaf in ("dist", ".openai")):
    raise SystemExit("use a clean checkout; refusing to replace dist or .openai")
with tarfile.open(fileobj=archive, mode="r:gz") as t:
    names=set()
    for entry in t:
        if not re.fullmatch(r"dist/(?:[A-Za-z0-9._-]+/)*[A-Za-z0-9._-]+", entry.name) or not entry.isfile() or entry.name in names or ".." in Path(entry.name).parts or "." in Path(entry.name).parts:
            raise SystemExit("unsafe archive entry")
        if entry.size > 64 * 1024**2:
            raise SystemExit("archive entry too large")
        f = dest / entry.name
        f.parent.mkdir(parents=True, exist_ok=True)
        if not f.resolve().is_relative_to(dest):
            raise SystemExit("unsafe destination")
        with f.open("xb") as out:
            out.write(t.extractfile(entry).read())
site = json.loads((dest / "dist/.openai/hosting.json").read_bytes())
site["project_id"] = a.project_id
config = (json.dumps(site, indent=2) + "\n").encode()
(dest / "dist/.openai/hosting.json").write_bytes(config)
(dest / ".openai").mkdir()
(dest / ".openai/hosting.json").write_bytes(config)
src = dest / "fixtures/site-wasi"
for rel, old in [("python315-metered.wasm", "python315-metered.wasm"), ("research-integrated.zip.gz", "stdlib.bin")]:
    (src / rel).write_bytes((dest / "dist/server/wasi" / old).read_bytes())
shim = src / "shim/dist"
shim.mkdir(parents=True, exist_ok=True)
for f in (dest / "dist/server/wasi/shim/dist").iterdir():
    (shim / f.name).write_bytes(f.read_bytes())
print("Restored v38 Worker " + m["worker_sha256"])
