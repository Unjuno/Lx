"""Build compact archives for the h5netcdf read-only experiment. Never install."""
import argparse
from hashlib import sha1, sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent
WHEELS = {
    "packaging": "d7193f7c8e4e93f444fde0262bf90af30e16fa0ad0ad44cb553c87339b23cd1c",
    "typing_extensions": "f0fa19c6845758ab08074a0cfa8b7aecb71c999ca73d62883bc25cc018c4e548",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def move_import(source, statement, inner_line):
    marker = statement + "\n"
    require(source.count(marker) == 1 and source.count(inner_line) == 1, statement)
    return source.replace(marker, "").replace(inner_line, " " * (len(inner_line) - len(inner_line.lstrip())) + marker + inner_line)


def adapt(data):
    # BytesIO uses Pyfive's serial fallback. Only defer imports used for remote
    # stores or threaded POSIX reads, preserving the actual serial reader.
    source = data.decode("utf-8")
    source = move_import(source, "import fsspec.utils as futils", "            paths, starts, stops = futils.merge_offset_ranges(")
    # The other ThreadPoolExecutor use is outside this function. Preserve both.
    old = "from concurrent.futures import ThreadPoolExecutor"
    require(source.count(old) == 1, old)
    lines = source.replace(old + "\n", "").splitlines(keepends=True)
    out = []
    for line in lines:
        if line.lstrip().startswith("with ThreadPoolExecutor("):
            out.append(" " * (len(line) - len(line.lstrip())) + old + "\n")
        out.append(line)
    require(len(out) - len(lines) == 2, old)
    return "".join(out).encode("utf-8")


def project(sources):
    pins = json.loads((ROOT / "git-sources.json").read_bytes())
    files = {}
    for package, checkout in sources.items():
        for file, git_id in pins[package]["files"].items():
            data = (checkout / file).read_bytes()
            require(sha1(f"blob {len(data)}\0".encode() + data).hexdigest() == git_id, file)
            if file.endswith(".py"):
                files[file] = adapt(data) if file == "pyfive/h5d.py" else data
            elif file.startswith("LICENSE"):
                files[f"{package}/{file}"] = data
    # A source build is not a wheel. Supply only the generated version metadata
    # required by these Git sources, from their pinned upstream release tags.
    files["h5netcdf/_version.py"] = b'version = "1.8.3"\n'
    files["pyfive-1.2.0.dist-info/METADATA"] = b"Metadata-Version: 2.1\nName: pyfive\nVersion: 1.2.0\n\n"
    return files


def dependencies(paths):
    files = {}
    for name, path in paths.items():
        payload = path.read_bytes()
        require(sha256(payload).hexdigest() == WHEELS[name], name)
        with ZipFile(BytesIO(payload)) as archive:
            for path in archive.namelist():
                if path.endswith(".py") or "/licenses/" in path or "LICENSE" in path:
                    require(path not in files and not path.startswith("/") and ".." not in path.split("/"), path)
                    files[path] = archive.read(path)
    return files


def write_archive(path, files):
    with ZipFile(path, "x") as z:
        for name, payload in sorted(files.items()):
            info = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.external_attr = 0o100644 << 16
            info.create_system = 3
            z.writestr(info, payload, compress_type=ZIP_DEFLATED, compresslevel=9)
    result = path.read_bytes()
    require(len(result) <= 262144, str(path))
    print(path.name, len(result), sha256(result).hexdigest())


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    for key in ("h5netcdf", "pyfive", "packaging", "typing_extensions"):
        cli.add_argument(key, type=Path)
    args = cli.parse_args()
    write_archive(Path("project.zip"), project({"h5netcdf": args.h5netcdf, "pyfive": args.pyfive}))
    write_archive(Path("dependencies.zip"), dependencies({"packaging": args.packaging, "typing_extensions": args.typing_extensions}))
