"""Build independent, exact-source import ZIPs for the fixed uncompressed TIFF route."""
import argparse
from hashlib import sha1,sha256
from io import BytesIO
import json
from pathlib import Path
import re
import stat
import tomllib
from zipfile import ZIP_DEFLATED,ZipFile,ZipInfo
import zlib

CAP=256*1024
LIMIT=2*1024*1024
SAFE=re.compile(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*")


def unique(pairs):
    result={}
    for key,value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key]=value
    return result


def read_member(root,spec):
    name=spec["source"]
    if not SAFE.fullmatch(name) or any(part in {".",".."} for part in name.split("/")):
        raise ValueError("invalid relative member path")
    path=root
    for part in name.split("/"):
        path=path/part
        if path.is_symlink():
            raise ValueError("symlink not allowed: "+name)
    if not path.is_file() or not 0 <= spec["bytes"] <= 1024*1024 or path.stat().st_size != spec["bytes"]:
        raise ValueError("member missing or wrong byte count: "+name)
    with path.open("rb") as file:
        raw=file.read(spec["bytes"]+1)
    blob=sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
    if len(raw)!=spec["bytes"] or sha256(raw).hexdigest()!=spec["sha256"] or blob!=spec["git_blob"]:
        raise ValueError("member differs from official Git source: "+name)
    return raw


def package(spec,source,out):
    metadata=read_member(source,spec["metadata"])
    entries={}
    for member in spec["members"]:
        name=member["archive"]
        if (not SAFE.fullmatch(name) or name in entries
                or any(part in {".",".."} for part in name.split("/"))):
            raise ValueError("invalid archive path")
        entries[name]=read_member(source,member)
    if spec["name"]=="imageio":
        project=tomllib.loads(metadata.decode("utf-8"))["project"]
        if (project["name"].lower()!="imageio" or project["version"]!=spec["version"]
                or project["requires-python"]!=">=3.11"
                or project["dependencies"]!=["numpy","pillow>=8.3.2"]):
            raise ValueError("unexpected upstream distribution metadata")
        # Only the version/dependency metadata needed by ImageIO's unmodified import.
        # It is derived from the verified upstream project file, not taken from a wheel.
        data=("Metadata-Version: 2.1\nName: ImageIO\nVersion: "+project["version"]+"\n"
              "Requires-Python: >=3.11\nRequires-Dist: numpy\nRequires-Dist: pillow>=8.3.2\n\n")
        entries["imageio-"+spec["version"]+".dist-info/METADATA"]=data.encode("ascii")
    expanded=sum(map(len,entries.values()))
    if not 1 <= len(entries) <= 128 or expanded>LIMIT:
        raise ValueError("expanded source ZIP limit")
    buf=BytesIO()
    with ZipFile(buf,"w",allowZip64=False) as z:
        for name,data in sorted(entries.items()):
            info=ZipInfo(name,(1980,1,1,0,0,0))
            info.create_system=3
            info.external_attr=(stat.S_IFREG|0o644)<<16
            z.writestr(info,data,compress_type=ZIP_DEFLATED,compresslevel=9)
    raw=buf.getvalue()
    if len(raw)>CAP:
        raise ValueError("source ZIP exceeds 256 KiB")
    with ZipFile(BytesIO(raw)) as z:
        if z.testzip() or z.namelist()!=sorted(entries) or any(z.read(n)!=data for n,data in entries.items()):
            raise ValueError("archive readback differs")
    with (out/(spec["name"]+".zip")).open("xb") as file:
        file.write(raw)
    return dict(name=spec["name"],status="prepared_from_exact_source",entries=len(entries),
                expanded_bytes=expanded,zip_bytes=len(raw),zip_sha256=sha256(raw).hexdigest(),
                source_commit=spec["commit"],wheel_verified=False)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_exports",type=Path)
    parser.add_argument("new_output",type=Path)
    args=parser.parse_args()
    lock=json.loads(Path(__file__).with_name("source-lock.json").read_text(),object_pairs_hook=unique)
    if [p["name"] for p in lock["packages"]]!=["imageio","tifffile"]:
        parser.error("wrong controlled package list")
    args.new_output.mkdir()
    results=[]
    for spec in lock["packages"]:
        try:
            results.append(package(spec,args.source_exports/spec["name"],args.new_output))
        except (OSError,ValueError) as error:
            results.append(dict(name=spec["name"],status="not_prepared",
                                reason=str(error) if isinstance(error,ValueError) else "source_file_unavailable"))
    print(json.dumps({"schema":"lx.io_source_stage/v1","zlib":zlib.ZLIB_RUNTIME_VERSION,
                      "packages":results,"package_execution":"not_performed"},sort_keys=True,indent=2))
    return 0 if all(r["status"]=="prepared_from_exact_source" for r in results) else 2


if __name__=="__main__":
    raise SystemExit(main())
