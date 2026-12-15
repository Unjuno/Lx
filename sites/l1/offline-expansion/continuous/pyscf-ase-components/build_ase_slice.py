"""Build a read-only import slice from the exact ASE mirror snapshot and legacy 3.25.0 module hash."""
import hashlib
import io
from pathlib import Path
import sys
import zipfile

MIRROR_COMMIT = "ed496b022f8da05a6a2558d592d4ebce383e24ae"
SHA1 = {
    "LICENSE": "2bf6a06ad1b152b654c034a1a9c0d38c12b4d123",
    "COPYING": "d159169d1050894d3ea3b98e1c965c4058208fe1",
    "COPYING.LESSER": "4362b49151d7b34ef83b3067a8f9c9f877d72a0e",
    "ase/stress.py": "915f0a9017547bd4c3c3cdd2ffefe2486ee34f81"
}


def build(repo):
    entries = {"lx_ase/__init__.py": b""}
    for path, expected in SHA1.items():
        data = (repo / path).read_bytes()
        digest = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
        if digest != expected:
            raise ValueError("source differs from pinned blob: " + path)
        if path == "ase/stress.py" and hashlib.sha256(data).hexdigest() != (
                "bfab1407063532c1247dcbce9198a8b7190d396afd04618dd090d44aa68342cb"):
            raise ValueError("does not match the legacy ASE 3.25.0 wheel module")
        entries[path if path != "ase/stress.py" else "lx_ase/" + Path(path).name] = data
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_STORED) as z:
        for name, data in sorted(entries.items()):
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100444 << 16
            z.writestr(info, data)
    return stream.getvalue()


if __name__ == "__main__":
    bundle = build(Path(sys.argv[1]))
    with open(sys.argv[2], "xb") as output:
        output.write(bundle)
    print(len(bundle), hashlib.sha256(bundle).hexdigest())
