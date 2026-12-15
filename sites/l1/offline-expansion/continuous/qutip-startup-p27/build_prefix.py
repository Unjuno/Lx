"""Build an intentionally incomplete, exact QuTiP public import prefix."""
import hashlib
import io
from pathlib import Path
import sys
import zipfile

TAG = "d1ce80d4e982a1fbcbd0efc9c4bbceb6f963e077"
BLOBS = {
    "LICENSE.txt": "bb2d6131bb8f4820a2e29714fb4ce1792e0215b6",
    "qutip/__init__.py": "3fe38033a189e2c9180673f9da15921567e316e4",
    "qutip/settings.py": "377370600f41dbfd5740ed48ecd33a4ad8602199",
}


def pack(source):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_STORED) as zip:
        for name, expected in sorted(BLOBS.items()):
            data = source(name)
            digest = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
            if digest != expected:
                raise ValueError("original Git blob changed: " + name)
            spec = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            spec.create_system = 3
            spec.external_attr = 0o100444 << 16
            zip.writestr(spec, data)
    return stream.getvalue()


if __name__ == "__main__":
    root = Path(sys.argv[1])
    raw = pack(lambda p: (root / p).read_bytes())
    with open(sys.argv[2], "xb") as f:
        f.write(raw)
    print(len(raw), hashlib.sha256(raw).hexdigest())
