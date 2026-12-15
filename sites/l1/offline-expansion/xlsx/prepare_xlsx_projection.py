"""Create a test-only stdlib ZIP by projecting exact old openpyxl bytecode."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
from zipfile import ZipFile, ZipInfo, ZIP_STORED

BASE = "6c5c01c14bfffc7cbc2a7031b0806f40bef814069a5d9dc2eca417ef6bd58276"
DONOR = "fe65b62b1742c8368a1b669bc8d11fd9ad85515efaa8d4456bb88aeaa6416be4"
PREFIXES = ("openpyxl/", "et_xmlfile/", "openpyxl-3.1.5.dist-info/", "et_xmlfile-2.0.0.dist-info/")


def sha(b):
    return sha256(b).hexdigest()


def project(archive, dest):
    base = archive / "python315-l1.zip"
    donor = archive / "host/wasi_python/artifacts/python-stdlib.zip"
    if sha(base.read_bytes()) != BASE or sha(donor.read_bytes()) != DONOR:
        raise ValueError("archived base or donor identity mismatch")
    with ZipFile(base) as z, ZipFile(donor) as src:
        old = z.namelist()
        names = sorted(n for n in src.namelist() if n.startswith(PREFIXES) and not n.endswith("/"))
        if len(old) != len(set(old)) or len(names) != len(set(names)) or set(old) & set(names):
            raise ValueError("duplicate or colliding ZIP members")
        for dist, version in (("openpyxl", "3.1.5"), ("et_xmlfile", "2.0.0")):
            metadata = src.read(f"{dist}-{version}.dist-info/METADATA").splitlines()
            if f"Version: {version}".encode() not in metadata:
                raise ValueError("version pin")
        with dest.open("xb") as f, base.open("rb") as f0:
            shutil.copyfileobj(f0, f)
        entries = [[n, src.getinfo(n).file_size, sha(src.read(n))] for n in names]
        with ZipFile(dest, "a", compression=ZIP_STORED) as out:
            for n in names:
                out.writestr(ZipInfo(n), src.read(n))
        with ZipFile(dest) as out:
            if any(out.read(n) != z.read(n) for n in old):
                raise ValueError("base invariant failed")
            if any(sha(out.read(n)) != h or len(out.read(n)) != sz for n, sz, h in entries):
                raise ValueError("closure invariant failed")
    return {
        "schema": "lx.test-stdlib-projection/v1", "base_sha256": BASE,
        "donor_sha256": DONOR, "sha256": sha(dest.read_bytes()),
        "base_entries": len(old), "added_entries": len(entries),
        "added_raw_bytes": sum(sz for _, sz, _ in entries),
        "added_inventory_sha256": sha(json.dumps(entries, separators=(",", ":")).encode()),
    }


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: prepare_xlsx_projection.py ARCHIVE_DIR ONLY_NEW_DESTINATION_ZIP")
    print(json.dumps(project(Path(sys.argv[1]), Path(sys.argv[2])), indent=2, sort_keys=True))
