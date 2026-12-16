"""Reconstruct exact CPU sources from the two pinned official commit archives."""
import hashlib
import json
from pathlib import Path
import runpy
import sys
import tarfile

here = Path(__file__).resolve().parent
check = runpy.run_path(str(here/"materialize-source.py"))
pins, verify, resolve, git_blob = (check[k] for k in ("PINS","verify","resolve","git_blob"))
archive_pins = {
    "xgboost": "04b075dce83c043ff46012b116aff081da796077473a0f97211e4ebfbbfe86fa",
    "dmlc-core": "165ea73682f4a11fdea686c2ebd213eed42af69d0128896cc58da5661b0dfe3a",
}
xgb, dmlc, out = map(Path, sys.argv[1:])
manifest = (here/"source-closure.json").read_bytes()
if hashlib.sha256(manifest).hexdigest() != "183a663f8f80237b516d764b07df8c4b3a13c2f524b86bb32b358271ed2c63ce":
    raise ValueError("unpinned source manifest")
rows = json.loads(manifest)
staged = []
for repo, archive in (("xgboost", xgb), ("dmlc-core", dmlc)):
    with archive.open("rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest()!=archive_pins[repo]:
            raise ValueError("unexpected official archive bytes")
    pending = {f"{repo}-{pin}/{name}": [org,pin,name,mode,sha,size]
               for org,pin,name,mode,sha,size in rows if org==repo}
    count = len(pending)
    with tarfile.open(archive,"r|gz") as source:
        for item in source:
            row = pending.pop(item.name, None)
            if row is None:
                continue
            dest = resolve(*row)
            if not item.isfile() or item.size != row[-1]:
                raise ValueError(f"unexpected archive member: {item.name}")
            data = source.extractfile(item).read()
            if len(data)!=row[-1] or git_blob(data)!=row[-2]:
                raise ValueError(f"different upstream bytes: {item.name}")
            staged.append((dest,data,int(row[3][-3:],8)))
    if pending:
        raise ValueError(f"incomplete {repo} archive: {len(pending)} of {count} missing")
if len(staged)!=425:
    raise ValueError("invalid closure count")
out.mkdir()
for dest,data,mode in staged:
    where=out / dest
    where.parent.mkdir(parents=True,exist_ok=True)
    with where.open("xb") as f:
        f.write(data)
    where.chmod(mode)
print(json.dumps(verify(out, rows), sort_keys=True))
