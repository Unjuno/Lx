"""Build a read-only LOCAL test stdlib projection; never a Sites dependency ZIP."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
from zipfile import ZipFile,ZipInfo,ZIP_STORED

BASE='6c5c01c14bfffc7cbc2a7031b0806f40bef814069a5d9dc2eca417ef6bd58276'
ARCHIVE='fe65b62b1742c8368a1b669bc8d11fd9ad85515efaa8d4456bb88aeaa6416be4'
PATH=re.compile(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*")
METADATA='pyparsing-3.3.3.dist-info/METADATA'

def file_sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def assemble(base, source, target):
    if file_sha(base)!=BASE or file_sha(source)!=ARCHIVE:
        raise ValueError("archived stdlib pin mismatch")
    def selected(name):
        return name.startswith(('pyparsing/','pyparsing-3.3.3.dist-info/'))
    with ZipFile(base) as z:
        assert not any(selected(n) for n in z.namelist())
    with ZipFile(source) as z:
        ms=[e for e in z.infolist() if selected(e.filename) and not e.is_dir()]
        names=[e.filename for e in ms]
        if (len(names)!=21 or len(set(names))!=len(names) or
            sum(e.file_size for e in ms)!=628455 or
            any(not PATH.fullmatch(n) or any(p in (".","..") for p in n.split("/")) for n in names) or
            b"Version: 3.3.3" not in z.read(METADATA).splitlines()):
            raise ValueError("unexpected archived package layout or version")
        payload={n:z.read(n) for n in sorted(names)}
    with base.open('rb') as content,target.open('xb') as dest:
        shutil.copyfileobj(content,dest)
    with ZipFile(target,'a') as z:
        for n,b in payload.items():
            e=ZipInfo(n,date_time=(1980,1,1,0,0,0))
            e.create_system=3
            e.external_attr=0o100644<<16
            z.writestr(e,b,compress_type=ZIP_STORED)
    with ZipFile(target) as z:
        assert all(z.read(n)==b for n,b in payload.items())
    return {"scope":"local_fixture_not_a_Sites_bundle","base_sha256":BASE,"archive_sha256":ARCHIVE,
            "target_sha256":file_sha(target),"target_bytes":target.stat().st_size,
            "package":[{"path":n,"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
                       for n,b in payload.items()]}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("base","archive","target"):
        p.add_argument(n,type=Path)
    a=p.parse_args()
    print(json.dumps(assemble(a.base,a.archive,a.target),sort_keys=True,separators=(',',':')))
