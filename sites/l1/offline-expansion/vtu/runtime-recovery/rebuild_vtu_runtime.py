#!/usr/bin/env python3
"""Recreate and verify an archived local LX VTU guest from explicit pinned inputs."""
import argparse
import gzip
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tarfile
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo
import zlib

WAT = "a5930aad502d5654ea4210411e888db6ca25aad8bf11399840e39b31bf098370"
WABT = "1df1254b6639f5f1f89665907ee8cd0cd30114f40483515e583cccb86240840f"
BASE = "74eb0fd9770cf2dd7b3fe1504466a9507e1871a1106e32d7d3c98fbc49a2bded"
DONORS = {
    "36dd01c4b0343e3d84a2e6ed78dc0da252da0cbd46ec25244a4f8b3f24ca6a0a",
    "f6242f10e55055bb12d99aaf4e162f89f6b88509e98f0d1680ef64f1f97c0720",
}
NPM = "9c0281520d0e99f027ec7c1c79b4036c0f8168ed9bf98aba19db4737a1333782"
SHIM_PKG = "4025e157abfadd44037158899001a4ea0407651c2ee9c8a9f51d5c9d0ecf613c"
SHIM_DIST = "699778ae49064945dae446582301c8b2b619b0dd1051fc2a3442506b70a8fea9"
RUNNER = "e549fe0e91cd3d6a0d76399a5d1e77589785e29cbf5d51d6cf1a3c86daa39ef3"
STDZIP = "6c5c01c14bfffc7cbc2a7031b0806f40bef814069a5d9dc2eca417ef6bd58276"
WASM = "ff58ba1edd26d03dedc25d1e80399101f31c8b8e46236cf05133c0c76c60331f"
DIST_FILES = ("debug.js", "fd.js", "fs_mem.js", "fs_opfs.js", "index.js",
              "strace.js", "tsconfig.tsbuildinfo", "wasi.js", "wasi_defs.js")
TOOL_PINS = {
    "wat2wasm": "d391e7573bc1268dfc54b23312f5fa7950cffa956b16d4cfedb0ae19a09c36b1",
    "wasm-validate": "7b00c92f24233ac8b4a9b5b6415124c2f5464830ee458788c89571dc07f4828c",
}

def digest(file):
    with file.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

def pin(path, name, expected):
    if not path.is_file():
        raise ValueError(f"missing {name}: {path}")
    value = digest(path)
    allowed = {expected} if isinstance(expected, str) else expected
    if value not in allowed:
        raise ValueError(f"pin mismatch for {name}: {value}")
    return value

def copy_member(tar, member, dest):
    item = tar.getmember(member)
    if not item.isfile() or item.size > (16 << 20):
        raise ValueError("invalid selected member: " + member)
    with tar.extractfile(item) as src, dest.open("xb") as out:
        out.write(src.read())

def build_zip(numpy_base, svg_donor, out):
    with gzip.open(svg_donor, "rb") as compressed:
        donor_data = compressed.read(64 << 20)
        if compressed.read(1):
            raise ValueError("SVG donor exceeds expansion bound")
    with ZipFile(numpy_base) as base, ZipFile(io.BytesIO(donor_data)) as donor:
        names = base.namelist()
        svg = sorted(n for n in donor.namelist()
                     if n == "svgwrite-1.4.3.dist-info/LICENSE.TXT"
                     or n.startswith("svgwrite/") and n.endswith(".py"))
        if len(names) != 1700 or len(svg) != 33 or len(set(names+svg)) != 1733:
            raise ValueError("wrong ZIP member inventory")
        with ZipFile(out, "x", compression=ZIP_DEFLATED, compresslevel=6) as result:
            for source, files in ((base, names), (donor, svg)):
                for name in files:
                    info = ZipInfo(name, (2026, 12, 10, 18, 20, 10))
                    result.writestr(info, source.read(name), compress_type=ZIP_DEFLATED, compresslevel=6)
    return pin(out, "reconstructed VTU ZIP (use pinned zlib 1.4 if needed)", STDZIP)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    for item in ("metered-wat", "wabt-tar", "numpy-base", "svg-donor", "shim-tar", "runner-source", "output"):
        p.add_argument("--"+item, required=True, type=Path)
    a = p.parse_args()
    try:
        if a.output.exists() or a.output.is_symlink() or not a.output.parent.is_dir():
            raise ValueError("output must be a new directory under an existing parent")
        inputs = {key:pin(path, key, expected) for key,path,expected in [
            ("metered_wat",a.metered_wat,WAT),("wabt_tar",a.wabt_tar,WABT),
            ("numpy_base",a.numpy_base,BASE),("svg_donor",a.svg_donor,DONORS),
            ("shim_tar",a.shim_tar,NPM),("runner_source",a.runner_source,RUNNER),
        ]}
        with tempfile.TemporaryDirectory(prefix=".vtu-recovery-",dir=a.output.parent) as temp:
            tmp = Path(temp)
            stage = tmp/"archive"
            dist = stage/"shim-candidate/shim/dist"
            dist.mkdir(parents=True)
            with tarfile.open(a.shim_tar,"r:gz") as tar:
                copy_member(tar,"package/package.json",dist.parent/"package.json")
                for name in DIST_FILES:
                    copy_member(tar,"package/dist/"+name,dist/name)
            pin(dist.parent/"package.json","shim package metadata",SHIM_PKG)
            inventory = [[name,digest(dist/name)] for name in DIST_FILES]
            h = hashlib.sha256(json.dumps(inventory,separators=(",",":")).encode()).hexdigest()
            if h != SHIM_DIST or sorted(f.name for f in dist.iterdir()) != list(DIST_FILES):
                raise ValueError("wrong shim distribution inventory")
            (stage/"shim-candidate/runtime.mjs").write_bytes(a.runner_source.read_bytes())
            pin(stage/"shim-candidate/runtime.mjs","staged runner source",RUNNER)
            zip_file = stage/"python315-l1.zip"
            build_zip(a.numpy_base,a.svg_donor,zip_file)
            with tarfile.open(a.wabt_tar,"r:gz") as tar:
                for tool, expected in TOOL_PINS.items():
                    executable = tmp/tool
                    copy_member(tar,"wabt-1.0.39/bin/"+tool,executable)
                    pin(executable,tool,expected)
                    executable.chmod(0o700)
            wasm = stage/"l1-numpy-metered.wasm"
            subprocess.run([tmp/"wat2wasm","--enable-all",a.metered_wat.resolve(),"-o",wasm],
                           check=True,timeout=60)
            subprocess.run([tmp/"wasm-validate","--enable-all",wasm],check=True,timeout=30)
            pin(wasm,"reassembled metered Wasm",WASM)
            record = {"result":"exact archived VTU runtime ready for offline tests",
                      "input_sha256":inputs,"zlib":zlib.ZLIB_RUNTIME_VERSION,"guest_starts":0,
                      "wasm":{"bytes":wasm.stat().st_size,"sha256":WASM},
                      "stdlib_zip":{"bytes":zip_file.stat().st_size,"sha256":STDZIP},
                      "runner_sha256":RUNNER,"shim_package_sha256":SHIM_PKG,
                      "shim_dist_inventory_sha256":SHIM_DIST}
            if a.output.exists() or a.output.is_symlink():
                raise ValueError("output appeared during build")
            stage.rename(a.output)
            print(json.dumps(record,sort_keys=True,indent=2))
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        p.exit(1,str(exc)+"\n")

if __name__ == "__main__":
    main()
