"""Make the bounded, source-only ZIP for upstream PyPA packaging 26.4.

No wheel is accepted or synthesized. This builds an import-only archive from
the exact release source, pinned before any archive is emitted.
"""
import argparse
import ast
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import stat
import tomllib
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

COMMIT = "19a13d0652ab358ac6be3f069a7fb2f1b304ac73"
FILES_PIN = "c63bd437a93cc33171e8a8de72c979cbde915b7ce707b2b4875f1fc5384828d4"
LICENSES = ("LICENSE", "LICENSE.APACHE", "LICENSE.BSD")
LIMIT = 2 * 1024 * 1024
MAX_ZIP = 256 * 1024


def checked_source(source):
    manifest = Path(__file__).with_name("SOURCE_RELEASE_SHA256SUMS").read_bytes()
    if sha256(manifest).hexdigest() != FILES_PIN:
        raise ValueError("pinned source manifest differs")
    hashes = dict(line.split("  ", 1)[::-1] for line in manifest.decode("ascii").splitlines())
    expected = set(hashes) - {*LICENSES, "pyproject.toml"}
    package = source / "src/packaging"
    if package.is_symlink() or package.parent.is_symlink() or not package.is_dir():
        raise ValueError("pinned source package directory differs")
    seen = set()
    for path in package.rglob("*"):
        if path.is_symlink():
            raise ValueError("pinned source contains a symlink")
        if not path.is_dir():
            seen.add(path.relative_to(source).as_posix())
    if seen != expected:
        raise ValueError("pinned source member set differs")

    checked = {}
    total = 0
    for name, digest in sorted(hashes.items()):
        item = source / name
        if item.is_symlink() or not item.is_file():
            raise ValueError("pinned source member is not a regular file: " + name)
        with item.open("rb") as f:
            data = f.read(LIMIT + 1)
        total += len(data)
        if total > LIMIT or sha256(data).hexdigest() != digest:
            raise ValueError("pinned source bytes differ: " + name)
        checked[name] = data
    return checked


def pack_source(source, output):
    files = checked_source(source)
    project = tomllib.loads(files["pyproject.toml"].decode("utf-8"))["project"]
    tree = ast.parse(files["src/packaging/__init__.py"])
    versions = [ast.literal_eval(node.value) for node in tree.body
                if isinstance(node, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == "__version__" for t in node.targets)]
    if (versions != ["26.4"] or project["name"] != "packaging"
            or project["requires-python"] != ">=3.10" or project["dependencies"]
            or project["license"] != "Apache-2.0 OR BSD-2-Clause"):
        raise ValueError("pinned source project metadata differs")
    entries = {name[4:]: data for name, data in files.items() if name.startswith("src/")}
    for name in LICENSES:
        entries["licenses/packaging-26.4/" + name + ".txt"] = files[name]
    buf = BytesIO()
    with ZipFile(buf, "w") as archive:
        for name, data in sorted(entries.items()):
            info = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | 0o644) << 16
            archive.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=9)
    raw = buf.getvalue()
    if len(raw) > MAX_ZIP:
        raise ValueError("source ZIP exceeds configured byte budget")
    with output.open("xb") as f:
        f.write(raw)
    return dict(schema="lx.experimental_source_zip/v1", origin="upstream_release_source",
                project=project["name"], version=versions[0], source_commit=COMMIT,
                source_manifest_sha256=FILES_PIN,
                requires_python=project["requires-python"], requires_dist=[],
                license=project["license"], entries=len(entries), bytes=len(raw),
                expanded_bytes=sum(map(len, entries.values())), sha256=sha256(raw).hexdigest(),
                wheel_verified=False, dependency_resolution="not_performed",
                hosted_qualification="not_performed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(pack_source(args.source.resolve(strict=True), args.output), sort_keys=True))
    except (OSError, ValueError) as error:
        parser.exit(2, f"error: {error}\n")


if __name__ == "__main__":
    main()
