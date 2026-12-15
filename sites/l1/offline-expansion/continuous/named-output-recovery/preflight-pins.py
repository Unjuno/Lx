"""Exact asset readback, no guest, no network; errors return nonzero."""
import hashlib
import json
from pathlib import Path
import stat
import sys
import tempfile

LOCK = "c38d3c32bd14717905ca5d88dd4541b2bc2e5dc671ede830689aa322ba4abb32"

def check(file, wanted_bytes, wanted_sha):
    if not stat.S_ISREG(file.lstat().st_mode):
        raise ValueError("expected regular file (no symlink)")
    n, sha = 0, hashlib.sha256()
    with file.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            n += len(chunk)
            if n > wanted_bytes:
                raise ValueError("length exceeds pin")
            sha.update(chunk)
    if n != wanted_bytes or sha.hexdigest() != wanted_sha:
        raise ValueError("length or digest mismatch")

def verify_controls():
    with tempfile.TemporaryDirectory(prefix="lx-preflight-") as folder:
        root = Path(folder)
        data = bytes(range(256)) * 300
        length, digest = len(data), hashlib.sha256(data).hexdigest()
        good = root / "good"; good.write_bytes(data)
        check(good, length, digest)
        tests = {"short": data[:-1], "changed": data[:-1] + b"x", "long": data + b"x"}
        for label, raw in tests.items():
            (root / label).write_bytes(raw)
        (root / "linked").symlink_to(good)
        for label in (*tests, "missing", "linked"):
            try:
                check(root / label, length, digest)
            except (OSError, ValueError):
                continue
            raise ValueError("negative control accepted: " + label)
    print("PASS one matching and five rejected synthetic controls; no guest")

def main(args):
    if args == ["--self-test"]:
        return verify_controls()
    if len(args) != 2:
        raise ValueError("usage: preflight-pins.py ASSET_PIN FILE")
    name, file = args
    raw = Path(__file__).with_name("pins.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != LOCK:
        raise ValueError("pin manifest digest mismatch")
    size, digest = json.loads(raw)["expected"][name]
    if type(size) is not int or size < 0:
        raise ValueError("invalid size pin")
    check(Path(file), size, digest)
    print(json.dumps({"status":"verified", "pin":name, "bytes":size,"sha256":digest}))

if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except (OSError, ValueError, KeyError) as error:
        print("REFUSED:", error, file=sys.stderr)
        sys.exit(2)
