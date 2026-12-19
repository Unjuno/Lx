"""Build and independently inspect the pinned public scikit-fem source profile."""
import argparse
import configparser
from hashlib import sha1, sha256
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import runpy
from zipfile import ZIP_STORED, ZipFile, ZipInfo

TOP = Path(__file__).resolve().parent.parent / "skfem-poisson-vtu"
COMMIT = "f598e787feadcc63f077e41bf95d93a784f6c172"
SETUP = "869284739b147270c5d92d97035493236d51651c"
MANIFEST = "dd9300690a297106b1d2d1a570968f4b01911aad"
PACKER = "97ba16019b3345a8610f8e9aae4f716b739b5a66"
META_NAME = "scikit_fem-11.0.0.dist-info/METADATA"
META = b"Metadata-Version: 2.1\nName: scikit-fem\nVersion: 11.0.0\nLicense: BSD-3-Clause\n\n"
MAX_BYTES = 256 * 1024


def require(ok, why):
    if not ok:
        raise ValueError(why)


def gitid(data):
    return sha1(b"blob %d\0" % len(data) + data).hexdigest()


def read_file(p, limit):
    require(p.is_file() and not p.is_symlink(), "missing expected regular file: " + p.name)
    with p.open("rb") as stream:
        raw = stream.read(limit + 1)
    require(0 < len(raw) <= limit, "file exceeds local source bound: " + p.name)
    return raw


def spec():
    raw = read_file(TOP/"source-manifest.json",32_768)
    require(gitid(raw)==MANIFEST,"source manifest changed")
    manifest = json.loads(raw)
    require(manifest["commit"]==COMMIT and len(manifest["entries"])==136,"incomplete source manifest")
    entries={}
    for row in manifest["entries"]:
        n = row["path"]
        p = PurePosixPath(n)
        require(n not in entries and not p.is_absolute() and ".." not in p.parts and str(p)==n
                and (n=="LICENSE" or p.parts[0]=="skfem" and p.suffix==".py")
                and type(row["size"]) is int and 0<row["size"]<=131_072, "invalid source member")
        entries[n]=row
    return entries


def inspect(data):
    require(0<len(data)<=MAX_BYTES,"outside v59 dependency byte cap")
    entries=spec()
    with ZipFile(BytesIO(data)) as z:
        names=z.namelist()
        require(len(names)==137 and set(names)==set(entries)|{META_NAME},"wrong profile member inventory")
        require(z.getinfo(META_NAME).file_size==len(META) and z.read(META_NAME)==META,"profile metadata mismatch")
        for name,row in entries.items():
            i=z.getinfo(name)
            require(i.file_size==row["size"] and gitid(z.read(i))==row["sha"],"changed member: "+name)
    return {"source_commit":COMMIT,"source_and_license_members":136,"package_identity_records":1,
            "bytes":len(data),"sha256":sha256(data).hexdigest()}


def prepare(root):
    root=root.resolve()
    setup = read_file(root/"setup.cfg",8192)
    require(gitid(setup)==SETUP,"upstream version declaration mismatch")
    c=configparser.ConfigParser(interpolation=None)
    c.read_string(setup.decode("utf-8"))
    require(tuple(c["metadata"][x] for x in ("name","version","license"))
            ==("scikit-fem","11.0.0","BSD-3-Clause"),"wrong package identity")
    require(gitid(read_file(TOP/"build_source.py",8192))==PACKER,"profile source packer changed")
    pack=runpy.run_path(str(TOP/"build_source.py"))["pack"]
    entries=spec()

    def source(n):
        file=root/n
        require(file.resolve().is_relative_to(root),"source outside upstream tree")
        return read_file(file,entries[n]["size"])

    result=BytesIO(pack(list(entries.values()),source))
    # Metadata only reflects the pinned upstream setup.cfg; no executable code
    # is modified. This is not a reconstruction of the complete PyPI wheel.
    with ZipFile(result,"a") as z:
        i=ZipInfo(META_NAME)
        i.create_system=3
        i.external_attr=0o100444 << 16
        z.writestr(i,META,compress_type=ZIP_STORED)
    return result.getvalue()


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest="action",required=True)
    build=commands.add_parser("build")
    build.add_argument("source",type=Path)
    build.add_argument("profile",type=Path)
    already=commands.add_parser("inspect")
    already.add_argument("profile",type=Path)
    args=parser.parse_args()
    if args.action=="build":
        data=prepare(args.source)
        attestation=inspect(data)
        with args.profile.open("xb") as f:
            f.write(data)
    else:
        attestation=inspect(read_file(args.profile,MAX_BYTES))
    print(json.dumps(attestation,sort_keys=True))
