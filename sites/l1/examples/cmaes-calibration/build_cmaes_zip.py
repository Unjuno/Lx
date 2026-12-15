#!/usr/bin/env python3
"""Build the pinned optional cmaes source ZIP; no install, extraction or network."""
import argparse
from hashlib import sha1, sha256
from io import BytesIO
import json
from pathlib import Path
import re
from zipfile import ZIP_STORED, ZipFile, ZipInfo

PIN = json.loads(Path(__file__).with_name("cmaes-source-lock.json").read_text(encoding="utf-8"))
PROVEN_BUNDLE_SHA256 = "89b948ca1b70a61411ba35740ab8deb327e0e9e57bec8ced73d3e79db09ad70f"


def build(root):
    root = Path(root)
    entries = sorted(PIN["members"], key=lambda obj: obj["member"])
    if (PIN["archive"]["sha256"] != PROVEN_BUNDLE_SHA256 or len(entries) != 14
            or len({k["member"] for k in entries}) != 14):
        raise ValueError("source lock schema or pin mismatch")
    output = BytesIO()
    with ZipFile(output, "w", compression=ZIP_STORED) as archive:
        for item in entries:
            source, member = item["source"], item["member"]
            if source == "LICENSE":
                if member != "cmaes/LICENSE.txt":
                    raise ValueError("invalid license item")
            elif source != member or not re.fullmatch(r"cmaes/_[A-Za-z0-9_]+[.]py", source):
                raise ValueError("invalid source member")
            n = item["bytes"]
            if type(n) is not int or not 1 <= n <= 65536:
                raise ValueError("invalid member size")
            with (root / source).open("rb") as stream:
                raw = stream.read(n+1)
            # Commit-addressed Git SHA-1 is matched as provenance in addition
            # to independent SHA-256 byte integrity.
            git_blob = f"blob {len(raw)}\0".encode("ascii") + raw
            if (len(raw) != n or sha256(raw).hexdigest() != item["sha256"]
                    or sha1(git_blob, usedforsecurity=False).hexdigest() != item["blob_sha1"]):
                raise ValueError(f"immutable source mismatch: {source}")
            info = ZipInfo(member, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, raw)
    data = output.getvalue()
    if (len(data) != PIN["archive"]["bytes"] or len(data) > 256*1024
            or sha256(data).hexdigest() != PROVEN_BUNDLE_SHA256):
        raise ValueError("rebuilt ZIP does not match the immutable archive pin")
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("upstream", type=Path, help="Locally supplied, commit-pinned source tree")
    parser.add_argument("output", type=Path, help="New ZIP path; refuse to overwrite")
    args = parser.parse_args()
    data = build(args.upstream)
    with args.output.open("xb") as stream:
        stream.write(data)
    print(f"{len(data)} {PROVEN_BUNDLE_SHA256}")


if __name__ == "__main__":
    main()
