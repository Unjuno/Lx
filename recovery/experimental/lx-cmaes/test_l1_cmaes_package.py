"""Validate packaging against the pinned public source tree, without running cmaes."""
import hashlib
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile

from build_cmaes import BLOBS, package


def check(source):
    allowed = (".py", ".txt", ".json", ".csv", ".npy", ".npz", ".safetensors")
    expected = {f: (source / f).read_bytes() for f in BLOBS if f.startswith("cmaes/")}
    expected["cmaes/LICENSE.txt"] = (source / "LICENSE").read_bytes()
    with tempfile.TemporaryDirectory() as td:
        a, b = (Path(td) / s for s in ("a.zip", "b.zip"))
        package(source, a)
        package(source, b)
        with ZipFile(a) as z:
            names = z.namelist()
            bad = [f for f in names if not f.endswith(allowed)]
            if bad:
                raise AssertionError(f"L1 rejects archive entry suffixes: {bad}")
            if len(names) != len(expected) or set(names) != set(expected) or z.testzip() is not None:
                raise AssertionError("unexpected archive contents or CRC mismatch")
            if any(z.read(name) != data for name, data in expected.items()):
                raise AssertionError("packed payload differs from original")
        if a.read_bytes() != b.read_bytes():
            raise AssertionError("identical environment did not reproduce archive")
        print("verified", a.stat().st_size, hashlib.sha256(a.read_bytes()).hexdigest())


if __name__ == "__main__":
    check(Path(sys.argv[1]))
