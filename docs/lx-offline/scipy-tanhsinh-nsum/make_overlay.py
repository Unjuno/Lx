"""Append the original SciPy source to the exact offline special-function ZIP.
Usage: python -BI make_overlay.py DONOR_ZIP_OR_GZIP UPSTREAM_TANHSINH FRESH_OUTPUT
Does not instantiate or run WASM.
"""
import gzip
import hashlib
import io
from pathlib import Path
import sys
import zipfile


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(ok, explanation):
    if not ok:
        raise ValueError(explanation)


def build(base, source):
    if base.startswith(b"\x1f\x8b"):
        require(sha(base) == "31fcbe2afc2f6297c52b00c71664528c99466ecded448b739b980f2175ffe559", "donor gzip")
        raw = gzip.decompress(base)
    else:
        raw = base
    require(sha(source) == "ace637210b4545c190c5c8cbe285a79d138de7af35bb4ae391cf618d96fa58a4", "official SciPy source")
    require(sha(raw) == "1f9ebd363d980a52e0fa81c32ba31d5d13b6fc12cfe551f8d31b0024487b3362", "base ZIP")
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        names = archive.namelist()
        require(len(names) == len(set(names)) == 1988, "base member count")
        require(not any(n.startswith("scipy/integrate/") for n in names), "integration namespace already present")
        prefix = raw[:archive.start_dir]
    buffer = io.BytesIO(raw)
    init = b'from ._tanhsinh import nsum, tanhsinh\n\n__all__ = ("nsum", "tanhsinh")\n'
    with zipfile.ZipFile(buffer, "a") as archive:
        for name, data in (("__init__.py", init), ("_tanhsinh.py", source)):
            info = zipfile.ZipInfo("scipy/integrate/" + name, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data, compress_type=zipfile.ZIP_STORED)
    result = buffer.getvalue()
    require(result.startswith(prefix), "base member data changed")
    require(len(result) == 14_993_179 and sha(result) == "f5117df147ff477e1b796249a3c28352ae3dd2e055eaf75b4b667a8063f803e9", "output ZIP")
    return result


def main():
    base, upstream, output = map(Path, sys.argv[1:])
    result = build(base.read_bytes(), upstream.read_bytes())
    with output.open("xb") as stream:
        stream.write(result)
    print(sha(result), len(result), output.name)


if __name__ == "__main__":
    main()
