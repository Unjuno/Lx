"""Offline Sorted Containers 2.4.0 dependency candidate; no installs/site calls."""
from argparse import ArgumentParser
from base64 import urlsafe_b64encode
import csv
from email.parser import BytesParser
from hashlib import sha1,sha256
from io import BytesIO,StringIO
import json
from pathlib import Path
import stat
import sys
from zipfile import ZIP_STORED,ZipFile,ZipInfo

DIST="sortedcontainers-2.4.0.dist-info/"
WHEEL_FILENAME="sortedcontainers-2.4.0-py2.py3-none-any.whl"
WHEEL_SHA="a163dcaede0f1c021485e957a39245190e74249897e2ae4b2aa38595db237ee0"
WHEEL_BYTES=29575
UPSTREAM="a1f52d6713dd2c2713a881d4f4d86ed68ff71cab"
ASF_BLOB="d645695673349e3947e8e5ae42332d0ac3164cd7"
ASFLICENSE="licenses/"+DIST+"Apache-2.0.txt"
GIT_BLOBS={
 "sortedcontainers/__init__.py":"a141dd1de149ff114b2627b91696ccdf6533a8b7",
 "sortedcontainers/sorteddict.py":"910f2608821ca499c8c5d8f3568b0a58de67d21d",
 "sortedcontainers/sortedlist.py":"e3b58eb92d4f3429c4ccad7f906171652f68a410",
 "sortedcontainers/sortedset.py":"be2b8999c5997beaa37cb2ebc04645d24f75bd82",
 DIST+"LICENSE":"668d8ecd66606d12af2411f9fec50b87c8a49ef2",
}
WHEEL_PATHS=set(GIT_BLOBS)|{DIST+n for n in ("METADATA","WHEEL","top_level.txt","RECORD")}
BUNDLE_PATHS={p for p in GIT_BLOBS if p.endswith(".py")}|{"licenses/"+DIST+"LICENSE.txt",ASFLICENSE}

def ensure(ok,reason):
    if not ok:
        raise ValueError(reason)

def signature(data):
    return sha256(data).hexdigest()

def git_blob(data):
    return sha1(f"blob {len(data)}\0".encode("ascii")+data).hexdigest()

def record(files):
    rows=list(csv.reader(StringIO(files[DIST+"RECORD"].decode("utf-8"),newline="")))
    ensure(len(rows)==len(files) and all(len(row)==3 for row in rows),"invalid wheel RECORD")
    ensure(len({r[0] for r in rows})==len(files) and {r[0] for r in rows}==set(files),"unlisted wheel member")
    for name,digest,size in rows:
        if name==DIST+"RECORD":
            ensure(not digest and not size,"wheel RECORD self entry")
            continue
        payload=files[name]
        expected="sha256="+urlsafe_b64encode(sha256(payload).digest()).decode("ascii").rstrip("=")
        ensure(digest==expected and size==str(len(payload)),"wheel RECORD digest/length: "+name)

def checked_wheel(raw):
    ensure(len(raw)==WHEEL_BYTES and signature(raw)==WHEEL_SHA,"unexpected official wheel pin")
    with ZipFile(BytesIO(raw)) as zipf:
        names=zipf.namelist()
        ensure(len(names)==len(WHEEL_PATHS) and set(names)==WHEEL_PATHS,"wheel file layout")
        ensure(zipf.testzip() is None,"wheel CRC")
        files={name:zipf.read(name) for name in names}
    record(files)
    for p,want in GIT_BLOBS.items():
        ensure(git_blob(files[p])==want,"upstream source / copyright notice mismatch")
    meta=BytesParser().parsebytes(files[DIST+"METADATA"])
    tags=BytesParser().parsebytes(files[DIST+"WHEEL"])
    ensure((meta["Name"],meta["Version"],meta["License"])==("sortedcontainers","2.4.0","Apache 2.0"),
           "unexpected wheel distribution metadata")
    ensure(not meta.get_all("Requires-Dist",[]) and not meta.get_all("Requires-Python",[]),
           "unexpected wheel dependency or Python declarations")
    ensure(tags["Root-Is-Purelib"]=="true" and tags.get_all("Tag")==["py2-none-any","py3-none-any"],
           "unexpected wheel runtime tags")
    return files

def archive(files):
    ensure(set(files)==BUNDLE_PATHS,"candidate ZIP entry layout")
    out=BytesIO()
    with ZipFile(out,"w",compression=ZIP_STORED,allowZip64=False) as zp:
        for name,data in sorted(files.items()):
            entry=ZipInfo(name,(1980,1,1,0,0,0))
            entry.create_system=3
            entry.external_attr=(stat.S_IFREG|0o644)<<16
            zp.writestr(entry,data,compress_type=ZIP_STORED)
    raw=out.getvalue()
    ensure(len(raw)<=256*1024,"candidate archive byte cap")
    with ZipFile(BytesIO(raw)) as zp:
        ensure(zp.namelist()==sorted(files) and zp.testzip() is None and
               all(zp.read(name)==data for name,data in files.items()),"candidate ZIP byte readback")
    return raw

def prepare(repo,wheel,apache):
    ensure(wheel.name==WHEEL_FILENAME,"unexpected wheel basename")
    with wheel.open("rb") as f:
        raw=f.read(WHEEL_BYTES+1)
    checked=checked_wheel(raw)
    with apache.open("rb") as f:
        apache_license=f.read(12001)
    ensure(git_blob(apache_license)==ASF_BLOB,"unexpected Apache-2.0 license text")
    sys.path.insert(0,str((repo/"dispatch").resolve()))
    from prepare_wheels import select_wheel
    entries,meta=select_wheel(wheel,WHEEL_SHA,"v68")
    ensure(meta["requires_dist"]==[] and meta["wheel_sha256"]==WHEEL_SHA,"existing selector differs")
    ensure(entries.get("licenses/"+DIST+"LICENSE.txt")==checked[DIST+"LICENSE"],"copyright notice lost")
    ensure(all(entries[n]==checked[n] for n in GIT_BLOBS if n.endswith(".py")),"source changed by selector")
    entries[ASFLICENSE]=apache_license
    result=archive(entries)
    ensure(result==archive(dict(reversed(list(entries.items())))),"candidate ZIP nondeterministic")
    return result,{"schema":"lx.offline_dependency_candidate/v1","distribution":"sortedcontainers","version":"2.4.0",
      "wheel_bytes":WHEEL_BYTES,"wheel_sha256":WHEEL_SHA,"upstream_commit":UPSTREAM,"requires_dist":[],
      "license":"Apache-2.0","license_text_sha256":signature(apache_license),"original_notice_preserved":True,
      "entry_sha256":{p:signature(data) for p,data in sorted(entries.items())},"zip_bytes":len(result),
      "zip_sha256":signature(result),"hosted_verified":False}

def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument("--repo",required=True,type=Path)
    p.add_argument("--wheel",required=True,type=Path)
    p.add_argument("--apache-license",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args()
    raw,proof=prepare(a.repo,a.wheel,a.apache_license)
    with a.output.open("xb") as f:
        f.write(raw)
    print(json.dumps(proof,sort_keys=True,separators=(",",":"),allow_nan=False))

if __name__=="__main__":
    main()
