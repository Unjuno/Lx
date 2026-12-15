"""Build the pinned toolz source closure, without fetching or installing it."""
import argparse
from hashlib import sha1, sha256
from io import BytesIO
import json
from pathlib import Path
import re
from zipfile import ZIP_STORED, ZipFile, ZipInfo

LOCK = json.loads(Path(__file__).with_name("toolz-source-lock.json").read_text(encoding="utf-8"))
BUNDLE_SHA = "f8f0f097c2be0793d53796d09e3495c9bfb111f0cd289ffdf7b1a5fa0bbca7bc"


def build(root):
    root = Path(root)
    members = sorted(LOCK["members"],key=lambda k:k["member"])
    if len(members) != 15 or len({x["member"] for x in members}) != len(members):
        raise ValueError("unexpected source-lock entries")
    bundle = BytesIO()
    with ZipFile(bundle,"w",compression=ZIP_STORED) as z:
        for entry in members:
            src, dst, size = entry["source"], entry["member"], entry["bytes"]
            if (src == "LICENSE.txt" and dst != "toolz/LICENSE.txt"
                or src != "LICENSE.txt" and (src != dst or not re.fullmatch(
                    r"toolz/(?:(?:curried|sandbox)/)?[A-Za-z0-9_]+[.]py",src))
                or type(size) is not int or not 1 <= size <= 65536):
                raise ValueError("invalid source-lock entry")
            with (root/src).open("rb") as f:
                data = f.read(size+1)
            git_blob = f"blob {len(data)}\0".encode("ascii")+data
            if (len(data)!=size or sha256(data).hexdigest()!=entry["sha256"]
                    or sha1(git_blob,usedforsecurity=False).hexdigest()!=entry["blob_sha1"]):
                raise ValueError(f"immutable source mismatch: {src}")
            member=ZipInfo(dst,(1980,1,1,0,0,0))
            member.create_system=3
            member.external_attr=0o100644 << 16
            z.writestr(member,data)
    raw = bundle.getvalue()
    if (len(raw)!=LOCK["archive"]["bytes"] or len(raw)>256*1024
            or sha256(raw).hexdigest()!=BUNDLE_SHA or LOCK["archive"]["sha256"]!=BUNDLE_SHA):
        raise ValueError("wrong rebuilt archive")
    return raw


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source",type=Path)
    cli.add_argument("new_zip",type=Path)
    args=cli.parse_args()
    raw=build(args.source)
    with args.new_zip.open("xb") as f:
        f.write(raw)
    print(f"{len(raw)} {BUNDLE_SHA}")


if __name__=="__main__":
    main()
