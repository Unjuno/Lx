"""Rebuild the complete exact upstream scikit-fem 11.0.0 source ZIP."""
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import sys
import zipfile

PINNED_COMMIT = "f598e787feadcc63f077e41bf95d93a784f6c172"
MANIFEST = Path(__file__).resolve().with_name("source-manifest.json")


def pack(entries, resolve):
    if len(entries) != 136 or len({e["path"] for e in entries}) != 136:
        raise ValueError("bad source manifest cardinality")
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for e in sorted(entries, key=lambda x: x["path"]):
            name = e["path"]
            path = PurePosixPath(name)
            if path.is_absolute() or ".." in path.parts or str(path) != name or not (
                    name == "LICENSE" or path.parts[0] == "skfem" and path.suffix == ".py"):
                raise ValueError("bad archive path: " + name)
            data = resolve(name)
            sha = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
            if len(data) != e["size"] or sha != e["sha"]:
                raise ValueError("Git blob/size mismatch: " + name)
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100444 << 16
            z.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    return stream.getvalue()


def main():
    manifest = json.loads(MANIFEST.read_bytes())
    if manifest["commit"] != PINNED_COMMIT:
        raise ValueError("wrong upstream commit")
    root = Path(sys.argv[1]).resolve()

    def read(name):
        path = root / name
        if not path.resolve().is_relative_to(root) or not path.is_file():
            raise ValueError("non-regular or escaping input: " + name)
        return path.read_bytes()

    result = pack(manifest["entries"], read)
    if not (0 < len(result) <= 262144):
        raise ValueError("outside fixed project mount size")
    with open(sys.argv[2], "xb") as f:
        f.write(result)
    print(len(result), hashlib.sha256(result).hexdigest())


if __name__ == "__main__":
    main()
