"""Prepare the bounded LX symbolic source closure without installing any wheels."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import stat
import tomllib
import zipfile
import zlib

CAP=256*1024
EXPANDED=2*1024*1024
PATH=re.compile(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*")


def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def safe(name):
    return isinstance(name,str) and PATH.fullmatch(name) and all(x not in {".",".."} for x in name.split("/"))


def unique(pairs):
    result={}
    for key,value in pairs:
        if key in result:
            raise ValueError("duplicate key in stack lock")
        result[key]=value
    return result


def check_member(root,spec):
    path=spec["source"]
    if not safe(path):
        raise ValueError("invalid source path")
    loc=root
    for part in path.split("/"):
        loc=loc/part
        if loc.is_symlink():
            raise ValueError("source member symlink not accepted")
    if not loc.is_file() or loc.stat().st_size!=spec["bytes"] or not 0<=spec["bytes"]<=1024*1024:
        raise ValueError("source member missing or wrong length: "+path)
    with loc.open("rb") as f:
        raw=f.read(spec["bytes"]+1)
    git=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
    if git!=spec["git_blob"] or sha(raw)!=spec["sha256"] or len(raw)!=spec["bytes"]:
        raise ValueError("original source member differs: "+path)
    return raw


def source_entries(root,spec):
    result={}
    for member in spec["members"]:
        name=member["archive"]
        if not safe(name) or name in result:
            raise ValueError("invalid or duplicate archive path")
        result[name]=check_member(root,member)
    return result


def read_prior(path,spec):
    with path.open("rb") as f:
        data=f.read(CAP+1)
    if len(data)!=spec["prior_zip_bytes"] or sha(data)!=spec["prior_zip_sha256"] or len(data)>CAP:
        raise ValueError("wrong previously qualified source archive")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        infos=z.infolist()
        names=[i.filename for i in infos]
        if (set(names)==set() or len(infos)>128 or len(set(names))!=len(infos)
                or any(not safe(i.filename) or i.is_dir() for i in infos)
                or sum(i.file_size for i in infos)>EXPANDED):
            raise ValueError("prior ZIP archive layout outside scope")
        return {i.filename:z.read(i) for i in infos}


def distribution_metadata(source_root,spec):
    if "metadata_source" not in spec:
        return {}
    doc=tomllib.loads(check_member(source_root,spec["metadata_source"]).decode("utf-8"))["project"]
    name=doc["name"]
    requirements=doc.get("dependencies",[])
    if (name.lower()!=spec["name"] or spec["tag"].removeprefix("v")!=spec["version"]
            or "version" not in doc.get("dynamic",[]) or doc["requires-python"]!=">=3.9"
            or not isinstance(requirements,list) or any(not isinstance(s,str) or "\n" in s or "\r" in s for s in requirements)):
        raise ValueError("distribution source metadata mismatches approved release")
    deps="".join("Requires-Dist: "+s+"\n" for s in requirements)
    text=("Metadata-Version: 2.1\nName: "+name+"\nVersion: "+spec["version"]+
          "\nRequires-Python: >=3.9\n"+deps+"\n")
    path=spec["name"].replace("-","_")+"-"+spec["version"]+".dist-info/METADATA"
    return {path:text.encode("utf-8")}


def pack(entries,method):
    if not 1<=len(entries)<=128 or sum(map(len,entries.values()))>EXPANDED:
        raise ValueError("expanded source ZIP limits exceeded")
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,"w",allowZip64=False) as z:
        for name,data in sorted(entries.items()):
            info=zipfile.ZipInfo(name,(1980,1,1,0,0,0))
            info.create_system=3
            info.external_attr=(stat.S_IFREG|0o644)<<16
            if method==zipfile.ZIP_STORED:
                z.writestr(info,data,compress_type=method)
            else:
                z.writestr(info,data,compress_type=method,compresslevel=9)
    raw=buf.getvalue()
    if len(raw)>CAP:
        raise ValueError("source archive exceeds 256 KiB")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        if z.testzip() or z.namelist()!=sorted(entries) or any(z.read(k)!=v for k,v in entries.items()):
            raise ValueError("source ZIP readback mismatch")
    return raw


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source_exports",type=Path)
    p.add_argument("prior_source_zips",type=Path)
    p.add_argument("fresh_output",type=Path)
    a=p.parse_args()
    lock=json.loads(Path(__file__).with_name("source-lock.json").read_text(),object_pairs_hook=unique)
    if [x["name"] for x in lock["packages"]]!=["cons","etuples","logical-unification","minikanren",
                                               "multipledispatch","toolz","typing-extensions"]:
        p.error("unexpected package lock")
    a.fresh_output.mkdir(exist_ok=False)
    packages=[]
    closure={}
    errors=[]
    for spec in lock["packages"]:
        name=spec["name"]
        try:
            root=a.source_exports/name
            support=spec.get("recorded_source_zip_sha256")
            individual=None
            if "prior_zip_sha256" in spec:
                entries=read_prior(a.prior_source_zips/(name+".zip"),spec)
                status="prior_exact_archive_read"
            else:
                entries=source_entries(root,spec)
                status="exact_source_archive_prepared"
                if support:
                    individual=pack(entries,zipfile.ZIP_STORED)
                    if sha(individual)!=support:
                        raise ValueError("recovered support ZIP differs from existing proof")
                    status="prior_source_archive_reproduced"
            metadata=distribution_metadata(root,spec)
            if entries.keys() & metadata.keys() or closure.keys() & (entries.keys() | metadata.keys()):
                raise ValueError("colliding stack member")
            composable=entries|metadata
            if "prior_zip_sha256" not in spec:
                if individual is None:
                    individual=pack(composable,zipfile.ZIP_DEFLATED)
                with (a.fresh_output/(name+".zip")).open("xb") as f:
                    f.write(individual)
            closure.update(composable)
            packages.append(dict(name=name,version=spec["version"],status=status,entries=len(composable),
                                 sha256=sha(individual) if individual else spec["prior_zip_sha256"],
                                 official_wheel_verified=False))
        except (OSError,ValueError,KeyError,zipfile.BadZipFile) as error:
            errors.append(name)
            packages.append(dict(name=name,status="not_verified",reason=str(error) if isinstance(error,ValueError)
                                 else "required_source_or_archive_unavailable"))
    archive=dict(status="not_prepared",missing_packages=errors)
    if not errors:
        combined=pack(closure,zipfile.ZIP_DEFLATED)
        with (a.fresh_output/"logic-stack.zip").open("xb") as f:
            f.write(combined)
        archive=dict(status="prepared",sha256=sha(combined),bytes=len(combined),entries=len(closure),
                     expanded_bytes=sum(map(len,closure.values())))
    print(json.dumps(dict(schema="lx.logic_stack_stage/v1",packages=packages,closure=archive,
                          runtime_execution="not_performed",zlib=zlib.ZLIB_RUNTIME_VERSION),indent=2,sort_keys=True))
    return 0 if not errors else 2


if __name__=="__main__":
    raise SystemExit(main())
