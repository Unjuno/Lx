"""Recover the admitted source closure from local official Git object stores."""
from pathlib import Path
import runpy
import subprocess
import sys
import json
import hashlib

here = Path(__file__).resolve().parent
checks = runpy.run_path(str(here/"materialize-source.py"))
git_blob, resolve, verify = (checks[key] for key in ("git_blob","resolve","verify"))
xgb, dmlc, out = map(Path, sys.argv[1:])
repos = {"xgboost":xgb,"dmlc-core":dmlc}
db = (here/"source-closure.json").read_bytes()
assert hashlib.sha256(db).hexdigest()=="183a663f8f80237b516d764b07df8c4b3a13c2f524b86bb32b358271ed2c63ce"
rows = json.loads(db)
for repo, pin in checks["PINS"].items():
    subprocess.run(["git","-C",str(repos[repo]),"cat-file","-e",pin+"^{commit}"],check=True)
gitlink=subprocess.check_output(["git","-C",str(xgb),"ls-tree",checks["PINS"]["xgboost"],"dmlc-core"],text=True).split()
assert gitlink==["160000","commit",checks["PINS"]["dmlc-core"],"dmlc-core"]
blobs=[]
for row in rows:
    repo, pin, name, mode, sha, size = row
    dest=resolve(*row)
    if subprocess.check_output(["git","-C",str(repos[repo]),"rev-parse",pin+":"+name],text=True).strip()!=sha:
        raise ValueError(f"unrelated source object: {name}")
    data=subprocess.check_output(["git","-C",str(repos[repo]),"cat-file","blob",sha])
    if len(data)!=size or git_blob(data)!=sha:
        raise ValueError(f"unexpected source bytes: {name}")
    blobs.append((dest,data,int(mode[-3:],8)))
out.mkdir()
for dest,data,mode in blobs:
    where=out / dest
    where.parent.mkdir(parents=True,exist_ok=True)
    with where.open("xb") as f: f.write(data)
    where.chmod(mode)
print(json.dumps(verify(out, rows),sort_keys=True))
