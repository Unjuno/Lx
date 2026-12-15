"""Build a read-only import slice from the exact QuTiP 5.2.0 Git tree."""
import hashlib
import io
from pathlib import Path
import sys
import zipfile

TAG_COMMIT = "d1ce80d4e982a1fbcbd0efc9c4bbceb6f963e077"
SHA1 = {
    "LICENSE.txt": "bb2d6131bb8f4820a2e29714fb4ce1792e0215b6",
    "qutip/solver/integrator/verner7efficient.py": "071fd9923780398ee6e96d23fe8c8453be548abd",
    "qutip/solver/sode/_noise.py": "19cac968255b555468d6e4ca6c6b5015078a15ea"
}


def build(repo):
    entries = {"lx_qt/__init__.py": b""}
    for path, expected in SHA1.items():
        data = (repo / path).read_bytes()
        digest = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
        if digest != expected:
            raise ValueError("source differs from pinned blob: " + path)
        entries[path if path == "LICENSE.txt" else "lx_qt/" + Path(path).name] = data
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
