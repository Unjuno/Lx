"""Project only the fixed official Pyfive source into an archived test zip."""
from hashlib import sha1, sha256
import json
from pathlib import Path
import shutil
import sys
from zipfile import ZipFile, ZipInfo

BASE="6c5c01c14bfffc7cbc2a7031b0806f40bef814069a5d9dc2eca417ef6bd58276"
PYFIVE="f693c130712371094f5bf92ec62bc9363f2c074c"
BLOBS={
    "pyfive/__init__.py": "1427b781b73c795d87b2867ed7f86a2f7fa039c8",
    "pyfive/btree.py": "38518fcbcce0e2290c0b67e43be7ea59f4d51627",
    "pyfive/core.py": "b0d2718f390bbdb60a2dfdd22b331e05f872b225",
    "pyfive/dataobjects.py": "adb19eb4d646b38f89a442ac77c816caa3ceac5a",
    "pyfive/datatype_msg.py": "a03a28911c20b143efd9e54bca8be8a0ac8fa574",
    "pyfive/high_level.py": "73c45ebf089960272066dbc31003b076cdc9a915",
    "pyfive/misc_low_level.py": "40d39f063ac2a4073c34503db468cbee0090b9fa",
    "LICENSE.txt": "3ff5dc7bbbed3f9bda9f66105fdd60c53c632761"
}


def sha(raw):
    return sha256(raw).hexdigest()


def assemble(base, source, dest):
    if sha(base.read_bytes())!=BASE:
        raise ValueError("WASI base stdlib digest")
    new={}
    for name, pin in BLOBS.items():
        raw=(source/name).read_bytes()
        if sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!=pin:
            raise ValueError(f"upstream Git blob identity: {name}")
        if name.startswith("pyfive/"):
            new[name]=raw
    with ZipFile(base) as src:
        old=src.namelist()
        if len(old)!=len(set(old)) or set(old)&new.keys():
            raise ValueError("colliding member")
        with dest.open("xb") as out, base.open("rb") as inp:
            shutil.copyfileobj(inp,out)
        with ZipFile(dest,"a") as z:
            for name,raw in sorted(new.items()):
                z.writestr(ZipInfo(name), raw)
        with ZipFile(dest) as z:
            if any(z.read(n)!=src.read(n) for n in old) or any(z.read(n)!=raw for n,raw in new.items()):
                raise ValueError("test archive member drift")
    return {"base":BASE,"pyfive_commit":PYFIVE,"sha256":sha(dest.read_bytes()),
            "original_files":len(old),"members":{p:sha(q) for p,q in new.items()}}


if __name__=="__main__":
    if len(sys.argv)!=4:
        raise SystemExit("usage: prepare_netcdf_stdlib.py BASE_STDLIB OFFICIAL_PYFIVE_CHECKOUT ONLY_NEW_ZIP")
    print(json.dumps(assemble(*map(Path,sys.argv[1:])),sort_keys=True,indent=2))
