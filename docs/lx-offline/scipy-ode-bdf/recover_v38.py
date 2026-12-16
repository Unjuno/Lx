"""Build the exact compact LX ODE pair from the public v38 Git parts."""
import argparse
import gzip
import hashlib
import io
import json
import struct
import tarfile
from pathlib import Path
from zipfile import ZipFile

ARCHIVE = "968f4739eed8cdf5f955bd2057b48458cc12772b8c7e5649afc292ee2af53719"
WASM = "fc6351db24627f44399f1565612c1ee4438c9241468026a4c73372dfb347a096"
DONOR_GZIP = "927e5b5cc75775fc55144a1fd3853744d65ab7d08a3323a06bb3bd4f843b988c"
DONOR_ZIP = "bd23e9c97d9afbffe3dfa079ce1019046f4f7a10bd95eb39df9729acdf9c8191"
INTEGRATION_BASE_ZIP = "1f9ebd363d980a52e0fa81c32ba31d5d13b6fc12cfe551f8d31b0024487b3362"
ODE_ZIP = "ecb7536bb21eaab4a11e80769e33ee4a91b891d0a6e666db33e51cfadb02f1db"
ODE_GZIP = "c622ee6fe715d95c58afef1e8a7126603395396cdc53f38614c69f50a1f752d8"
LOADER = "4874b0956864e75c0b8c5cca3060853c8fdbfd1cb28d1f0a085403d06bb9c5f5"
MESHIO_LOADER = "d000e0e974afead7125cbe76add16d98d147260ebcd7d2fd5c8b19a30ee4dbe9"
SHIM_META = "4025e157abfadd44037158899001a4ea0407651c2ee9c8a9f51d5c9d0ecf613c"
SHIM_INV = "699778ae49064945dae446582301c8b2b619b0dd1051fc2a3442506b70a8fea9"
SHIM_NAMES = (
    "debug.js", "fd.js", "fs_mem.js", "fs_opfs.js", "index.js",
    "strace.js", "tsconfig.tsbuildinfo", "wasi.js", "wasi_defs.js",
)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def pin(data, digest, size, label):
    if len(data) != size or sha(data) != digest:
        raise ValueError(f"{label}: size or SHA-256 mismatch")
    return data


def member(path, cap):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"missing or unsafe checkout file: {path}")
    with path.open("rb") as stream:
        data = stream.read(cap + 1)
    if len(data) > cap:
        raise ValueError(f"checkout file exceeds cap: {path}")
    return data


def compact(raw, count, donor_count):
    """Project an already pinned ZIP prefix without altering member bytes."""
    with ZipFile(io.BytesIO(raw)) as source:
        entries = source.infolist()
        names = source.namelist()
        if not 0 < count < donor_count or len(entries) != donor_count or len(set(names)) != donor_count:
            raise ValueError("incorrect donor ZIP inventory")
        end = source.start_dir
        for _ in range(count):
            if raw[end:end+4] != b"PK\x01\x02":
                raise ValueError("invalid ZIP central directory")
            end += 46 + sum(struct.unpack_from("<HHH", raw, end + 28))
        local = raw[:entries[count].header_offset]
        central = raw[source.start_dir:end]
        tail = struct.pack(
            "<4s4H2IH", b"PK\x05\x06", 0, 0, count, count,
            len(central), len(local), 0,
        )
        result = local + central + tail
    with ZipFile(io.BytesIO(result)) as check:
        if check.namelist() != names[:count] or check.testzip() is not None:
            raise ValueError("projected ZIP inventory or CRC mismatch")
    return result


def construct(root, *, profile="ode"):
    if profile not in {"ode", "meshio", "integration"}:
        raise ValueError("unknown runtime profile")
    source = root / "recovery"
    manifest = json.loads(member(source / "manifest.json", 32768))
    if (manifest["schema"], manifest["site_release"], len(manifest["parts"])) != (1, "v38", 50):
        raise ValueError("unexpected v38 recovery manifest")
    archive = io.BytesIO()
    for index, part in enumerate(manifest["parts"]):
        name = f"v38.tar.gz.part-{index:03}"
        size = part["bytes"]
        if part["name"] != name or type(size) is not int or not 0 < size <= 720000:
            raise ValueError("unexpected v38 part")
        archive.write(pin(member(source / "parts" / name, size), part["sha256"], size, name))
    pin(archive.getbuffer(), ARCHIVE, 35615669, "public v38 archive")
    archive.seek(0)
    with tarfile.open(fileobj=archive, mode="r:gz") as tar:
        entries = tar.getmembers()

        def read(name, cap):
            qualified = "dist/server/wasi/" + name
            matches = [item for item in entries if item.name == qualified]
            if len(matches) != 1 or not matches[0].isfile() or not 0 < matches[0].size <= cap:
                raise ValueError(f"unsafe or missing tar member: {qualified}")
            with tar.extractfile(matches[0]) as stream:
                return stream.read()

        wasm = pin(read("python315-metered.wasm", 27543386), WASM, 27543386, "ODE WASM")
        gz = pin(read("stdlib.bin", 16797316), DONOR_GZIP, 16797316, "v38 stdlib gzip")
        meta = pin(read("shim/package.json", 1373), SHIM_META, 1373, "shim package.json")
        files = {name: read("shim/dist/" + name, 65536) for name in SHIM_NAMES}
        if profile == "meshio":
            loader = pin(read("site-wasi-runtime.mjs", 5033), MESHIO_LOADER, 5033, "meshio/v35 loader")
    inv = json.dumps([[name, sha(content)] for name, content in files.items()], separators=(",", ":")).encode()
    if sha(inv) != SHIM_INV:
        raise ValueError("shim inventory mismatch")
    if profile != "meshio":
        loader_path = root / "recovery/v43/source/fixtures/site-wasi/site-wasi-runtime.mjs"
        loader = pin(member(loader_path, 6570), LOADER, 6570, "v43 loader")
    with gzip.GzipFile(fileobj=io.BytesIO(gz)) as stream:
        raw = pin(stream.read(17039143), DONOR_ZIP, 17039142, "v38 stdlib ZIP")
    if profile == "integration":
        base = pin(compact(raw, 1988, 2653), INTEGRATION_BASE_ZIP, 14930890, "special-function base ZIP")
        return {
            "ode.wasm": wasm, "integration-base.zip": base, "loader.mjs": loader,
            "shim/package.json": meta, **{"shim/dist/" + name: b for name, b in files.items()},
        }
    ode = pin(compact(raw, 2011, 2653), ODE_ZIP, 15114028, "compact ODE ZIP")
    # Python versions can choose a different gzip OS byte. Normalize just that
    # framing byte; validate the entire historical gzip including its payload.
    packed = gzip.compress(ode, compresslevel=9, mtime=0)
    packed = packed[:9] + b"\x03" + packed[10:]
    ode_gz = pin(packed, ODE_GZIP, 14928238, "exact ODE gzip (known: Python 3.12.16/zlib 1.4)")
    return {
        "ode.wasm": wasm, "ode.zip": ode, "ode.zip.gz": ode_gz, "loader.mjs": loader,
        "shim/package.json": meta, **{"shim/dist/" + name: b for name, b in files.items()},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    parser.add_argument("fresh_output", type=Path, nargs="?")
    parser.add_argument("--profile", choices=("ode", "meshio", "integration"), default="ode")
    args = parser.parse_args()
    result = construct(args.checkout, profile=args.profile)
    if args.fresh_output is not None:
        args.fresh_output.mkdir()
        for name, content in result.items():
            dest = args.fresh_output / name
            dest.parent.mkdir(exist_ok=True, parents=True)
            with dest.open("xb") as out:
                out.write(content)
    for name, content in result.items():
        print(sha(content), len(content), name)


if __name__ == "__main__":
    main()
