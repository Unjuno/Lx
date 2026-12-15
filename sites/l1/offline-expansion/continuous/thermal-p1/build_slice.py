"""Build a read-only import slice from the exact scikit-fem 11.0.0 Git tree."""
import hashlib
import io
from pathlib import Path
import sys
import zipfile

TAG_COMMIT = "f598e787feadcc63f077e41bf95d93a784f6c172"
SHA1 = {
    "skfem/refdom.py": "ace1fc027bf25c0a0f32c4d84ee0d714bcd19f57",
    "skfem/element/element_tri/element_tri_p1.py": "845755e77f33b84d1eaa0929146624acfc990571",
    "skfem/element/element_h1.py": "4892b21e6ac14c54707f9fb6ed6ed28d19ef3089",
    "skfem/element/element.py": "23d57893e82c18e70eef6b9ad89a47cf7eb73f54",
    "skfem/element/discrete_field.py": "ab548369d59c245083b4538dbaa6cc893059fdd0",
    "LICENSE": "a4f7f3dcf3ca2fa1d45ccfa6fbd61cb431fbbf63"
}


def build(repo):
    entries = {"lx_tri/__init__.py": b"", "lx_tri/element/__init__.py": b"",
               "lx_tri/element/element_tri/__init__.py": b""}
    for path, expected in SHA1.items():
        data = (repo / path).read_bytes()
        digest = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
        if digest != expected:
            raise ValueError("source differs from pinned blob: " + path)
        entries[path.replace("skfem/", "lx_tri/")] = data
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
