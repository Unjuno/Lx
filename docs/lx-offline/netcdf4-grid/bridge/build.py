"""Assemble a single LX pair from already checked GeoTIFF and NetCDF4 mounts."""
import argparse
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


def mount(path, digest):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 262144:
        raise ValueError(path)
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"wrong input: {path}")
    return data


def merge(geo, net):
    project = mount(geo/"project.zip", "b7695fceef36c6c08e70b334fd1d30dbb8ace9976aa6d5b10dab29bbb3430b92")
    inputs = [
        mount(geo/"dependencies.zip", "2cc527a3435347d125d1c6ad93a5914d3ec6fc17030520ffd452b66ec29c5080"),
        mount(net/"project.zip", "3930e512c8a5371682e0f80e4fc415147dffda2022c3d67a3f3d304be3d2f17c"),
        mount(net/"dependencies.zip", "125b1319178f2d6ea41b262fb2100875667212418353de7308be99b065353292"),
    ]
    entries = {
        "lx_raster.py": mount(geo/"probe.py", "2402d303dbb7cb31cf8e6250d3435ccea25b56668552d5eca5924e106cd0a6d4"),
        "lx_netcdf.py": mount(net/"probe.py", "f86a4dea061534fa50f87c55fcb5bae49cd65b7636fce2df440114344f455e1e"),
    }
    for archive in inputs:
        with ZipFile(BytesIO(archive)) as z:
            for name in z.namelist():
                # Only packaging.version is imported in the tested serial I/O path.
                if name.startswith("packaging/") and name not in ("packaging/__init__.py", "packaging/version.py"):
                    continue
                if name in entries or name.startswith("/") or ".." in Path(name).parts:
                    raise ValueError(name)
                entries[name] = z.read(name)
    out = BytesIO()
    with ZipFile(out, "w") as z:
        for name, payload in sorted(entries.items()):
            info = ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100444 << 16
            z.writestr(info, payload, compress_type=ZIP_DEFLATED, compresslevel=9)
    dependencies = out.getvalue()
    if len(dependencies) > 262144:
        raise ValueError("mount does not fit")
    return {"project.zip": project, "dependencies.zip": dependencies}


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("geo", type=Path)
    cli.add_argument("net", type=Path)
    args = cli.parse_args()
    for name, data in merge(args.geo, args.net).items():
        with open(name, "xb") as fp:
            fp.write(data)
        print(name, len(data), sha256(data).hexdigest())
