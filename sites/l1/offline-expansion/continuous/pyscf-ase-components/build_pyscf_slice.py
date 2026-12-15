"""Build a read-only import slice from the exact PySCF 2.8.0 Git tree."""
import hashlib
import io
from pathlib import Path
import sys
import zipfile

TAG_COMMIT = "acfb757507f6697074cba1999da5376965d3f2d2"
SHA1 = {
    "LICENSE": "261eeb9e9f8b2b4b0d119366dda99c6fd7d35c64",
    "NOTICE": "a29c2d4122176d999c22a4419300b3ffcaaf2a4a",
    "pyscf/symm/cg.py": "1db33b67cd95b6edeaf2b8d90068d0c15c865597"
}


def build(repo):
    entries = {"lx_cg/__init__.py": b""}
    for path, expected in SHA1.items():
        data = (repo / path).read_bytes()
        digest = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
        if digest != expected:
            raise ValueError("source differs from pinned blob: " + path)
        entries[path if path in ("LICENSE", "NOTICE") else "lx_cg/" + Path(path).name] = data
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
