"""Build an import-only read-only directory snapshot from reviewed pinned wheels.

The simple length-delimited container is not an installer or a ZIP extractor
inside the host. Every file is ordinary bytes; no links, native extensions,
scripts or executable filesystem permissions are installed.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
from prepare_wheels import BASE, RESOURCES, DIRECTORY_RESOURCES
from resolve_wheels import resolve, WASI_MARKERS

MAGIC = b"LXDIR001"
SCHEMA = "lx.directory/v1"
MAX_CONTAINER = 2 * 1024 * 1024
MAX_HEADER = 64 * 1024
MAX_FILES = 256
MAX_FILE = 1024 * 1024
MAX_NODES = 1024
PATH = re.compile(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*")
META = re.compile(r"[A-Za-z0-9_.-]+[.]dist-info/(?:METADATA|WHEEL)")


def validate_paths(files):
    if not 1 <= len(files) <= MAX_FILES:
        raise ValueError("directory file count")
    leaves, dirs = set(), set()
    for path, raw in sorted(files.items()):
        if not isinstance(path,str) or len(path)>240 or not PATH.fullmatch(path):
            raise ValueError("directory path")
        parts=path.split("/")
        if len(parts)>12 or any(p in (".","..") for p in parts):
            raise ValueError("directory path")
        if not (path.endswith(BASE+RESOURCES+DIRECTORY_RESOURCES) or META.fullmatch(path)):
            raise ValueError("directory file type")
        if not isinstance(raw,bytes) or len(raw)>MAX_FILE:
            raise ValueError("directory file size")
        if path in dirs or path in leaves:
            raise ValueError("directory path collision")
        for i in range(1,len(parts)):
            prefix="/".join(parts[:i])
            if prefix in leaves:
                raise ValueError("directory path collision")
            dirs.add(prefix)
        leaves.add(path)
        if len(dirs)+len(leaves)>MAX_NODES:
            raise ValueError("directory node count")


def encode_directory(files):
    validate_paths(files)
    rows=[{"path":p,"bytes":len(data)} for p,data in sorted(files.items())]
    header=json.dumps({"schema":SCHEMA,"files":rows},separators=(",",":"),ensure_ascii=True).encode("ascii")
    if len(header)>MAX_HEADER or 12+len(header)+sum(map(len,files.values()))>MAX_CONTAINER:
        raise ValueError("directory container capacity")
    return MAGIC+struct.pack(">I",len(header))+header+b"".join(files[row["path"]] for row in rows)


def prepare(requirements,wheelhouse,output,base=None):
    groups,base_used=resolve(requirements,wheelhouse,base,"directory")
    files={}
    packages=[]
    for _,group,meta,_ in groups:
        if files.keys() & group.keys():
            raise ValueError("directory file collision")
        files.update(group)
        packages.append(meta)
    raw=encode_directory(files)
    output=Path(output)
    manifest={"schema":"lx.directory_plan/v1","profile":"directory",
              "marker_environment":WASI_MARKERS,"requirements":sorted(requirements),
              "base_used":base_used,"packages":packages,
              "directory_dependency_id":hashlib.sha256(raw).hexdigest(),
              "bytes":len(raw),"files":len(files),"expanded_bytes":sum(map(len,files.values())),
              "file_hashes":[{"path":p,"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()} for p,b in sorted(files.items())],
              "runtime_compatibility":"not_tested"}
    with output.open("xb") as stream:
        stream.write(raw)
    return manifest


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--require",action="append",required=True)
    p.add_argument("--wheel",nargs=2,action="append",default=[],metavar=("SHA256","PATH"))
    p.add_argument("--base",type=Path)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(prepare(a.require,a.wheel,a.output,json.loads(a.base.read_text()) if a.base else {}),indent=2,sort_keys=True))
