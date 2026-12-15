"""Offline, hash-pinned pure-Python wheel bundler for L1 (never installs code)."""
import argparse
from email.parser import BytesParser
import hashlib
import io
import json
from pathlib import Path
import re
import stat
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo

from packaging.specifiers import SpecifierSet
from packaging.tags import compatible_tags, parse_tag
from packaging.utils import canonicalize_name, parse_wheel_filename
from packaging.version import Version

TARGET = "3.15.2"
MAX_ZIP, MAX_ENTRIES, MAX_EXPANDED, MAX_FILE = 256 * 1024, 128, 2 * 1024 * 1024, 1024 * 1024
MAX_WHEEL = 8 * 1024 * 1024
BASE = (".py", ".txt", ".json", ".csv", ".npy", ".npz", ".safetensors")
RESOURCES = (".lark", ".rst", ".md", ".toml", ".yaml", ".yml", ".ini", ".cfg", ".xml", ".html", ".css", ".svg", ".png", ".jpg", ".jpeg", ".pyi", ".typed")
DIRECTORY_RESOURCES = (".dat", ".tsv", ".g4", ".nff", ".me")
PATH = re.compile(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*/?")
HASH = re.compile(r"[0-9a-f]{64}")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def checked_entries(z):
    seen = set()
    infos = z.infolist()
    if len(infos) > 4096:
        raise ValueError("wheel entry limit")
    for i in infos:
        n = i.orig_filename
        clean = n.rstrip("/")
        typ = stat.S_IFMT(i.external_attr >> 16)
        if (len(n) > 240 or not PATH.fullmatch(n) or clean in seen
                or any(p in ("", ".", "..") for p in clean.split("/"))):
            raise ValueError("invalid or duplicate wheel path")
        seen.add(clean)
        if (typ not in (0, stat.S_IFREG, stat.S_IFDIR) or i.flag_bits & 1
                or i.compress_type not in (ZIP_STORED, ZIP_DEFLATED)
                or (typ == stat.S_IFDIR) != i.is_dir() and typ != 0):
            raise ValueError("unsupported wheel entry")
        if i.file_size > MAX_FILE:
            raise ValueError("wheel member too large")
    if sum(i.file_size for i in infos) > 16 * 1024 * 1024:
        raise ValueError("wheel expanded limit")
    return infos


def select_wheel(path, expected, profile):
    if not HASH.fullmatch(expected):
        raise ValueError("expected lowercase SHA-256")
    path = Path(path)
    with path.open("rb") as f:
        raw = f.read(MAX_WHEEL + 1)
    if len(raw) > MAX_WHEEL or digest(raw) != expected:
        raise ValueError("wheel size or SHA-256 mismatch")
    name, version, _, tags = parse_wheel_filename(path.name)
    allowed = set(compatible_tags(python_version=(3, 15), interpreter="py315", platforms=["any"]))
    if not tags & allowed or any(t.abi != "none" or t.platform != "any" for t in tags):
        raise ValueError("wheel is not compatible pure Python")
    with ZipFile(io.BytesIO(raw)) as z:
        infos = checked_entries(z)
        files = {i.filename: i for i in infos if not i.is_dir()}
        roots = {n.split("/", 1)[0] for n in files if n.split("/", 1)[0].endswith(".dist-info")}
        if len(roots) != 1:
            raise ValueError("expected exactly one dist-info directory")
        root = roots.pop()
        metadata = BytesParser().parsebytes(z.read(files[root + "/METADATA"]))
        wheel = BytesParser().parsebytes(z.read(files[root + "/WHEEL"]))
        actual_tags = set().union(*(parse_tag(t) for t in wheel.get_all("Tag", [])))
        if (canonicalize_name(metadata["Name"] or "") != name or Version(metadata["Version"] or "0") != version
                or wheel["Root-Is-Purelib"] != "true" or actual_tags != tags):
            raise ValueError("wheel metadata mismatch")
        requires_python = metadata["Requires-Python"]
        if requires_python and not SpecifierSet(requires_python).contains(TARGET, prereleases=True):
            raise ValueError("Requires-Python excludes L1")
        selected, omitted_typing, omitted_scripts = {}, [], []
        for n, i in files.items():
            if n.startswith(root + "/"):
                rest = n[len(root) + 1:]
                if rest in ("METADATA", "WHEEL") and profile in ("resources", "directory"):
                    selected[n] = i
                elif rest in ("entry_points.txt", "top_level.txt") and profile in ("resources", "directory"):
                    selected[n] = i
                elif rest.lower().startswith(("license", "copying", "notice", "authors")):
                    # Keep license bytes, even when the original name has no extension.
                    target = n + ("" if n.endswith(".txt") else ".txt") if profile in ("resources", "directory") else "licenses/" + root + "/" + rest + ".txt"
                    if target in selected or len(target) > 240:
                        raise ValueError("license path conflict")
                    selected[target] = i
                # RECORD describes the original wheel, not the rebuilt archive.
                continue
            if n.split("/", 1)[0].endswith(".data"):
                # The import-only resources profile can omit installer CLI scripts.
                # Never execute or relocate .data payloads into the guest.
                script_prefix = root[:-len(".dist-info")] + ".data/scripts/"
                if profile in ("resources", "directory") and n.startswith(script_prefix) and n.count("/") == 2:
                    omitted_scripts.append(n)
                    continue
                raise ValueError("wheel installation layout is unsupported")
            suffixes = BASE + (RESOURCES if profile in ("resources", "directory") else ()) + (DIRECTORY_RESOURCES if profile == "directory" else ())
            if profile == "v68" and (n.endswith(".pyi") or n.rsplit("/", 1)[-1] == "py.typed"):
                omitted_typing.append(n)
                continue
            if not n.endswith(suffixes):
                raise ValueError("unsupported package resource: " + n)
            if n in selected:
                raise ValueError("bundle path conflict")
            selected[n] = i
        if not any(n.endswith(".py") for n in selected):
            raise ValueError("wheel has no Python source")
        if len(selected) > (256 if profile == "directory" else MAX_ENTRIES) or sum(i.file_size for i in selected.values()) > MAX_EXPANDED:
            raise ValueError("expanded bundle limit")
        return {n: z.read(i) for n, i in selected.items()}, {
            "name": str(name), "version": str(version), "wheel": path.name, "wheel_sha256": expected,
            "requires_python": requires_python, "requires_dist": metadata.get_all("Requires-Dist", []),
            "omitted_typing_files": sorted(omitted_typing),
            "omitted_installer_scripts": sorted(omitted_scripts),
        }


def make_bundle(wheels, output, profile="v68"):
    if profile not in ("v68", "resources") or not wheels:
        raise ValueError("invalid bundle profile or empty wheel list")
    entries, packages = {}, []
    for expected, path in wheels:
        files, package = select_wheel(path, expected, profile)
        if entries.keys() & files.keys() or any(p["name"] == package["name"] for p in packages):
            raise ValueError("wheel paths or distributions collide")
        entries.update(files)
        packages.append(package)
        if len(entries) > MAX_ENTRIES or sum(map(len, entries.values())) > MAX_EXPANDED:
            raise ValueError("combined expanded bundle limit")
    buf = io.BytesIO()
    with ZipFile(buf, "w") as z:
        for n, data in sorted(entries.items()):
            i = ZipInfo(n)
            i.create_system = 3
            i.external_attr = (stat.S_IFREG | 0o644) << 16
            z.writestr(i, data, compress_type=ZIP_DEFLATED, compresslevel=9)
    raw = buf.getvalue()
    if len(raw) > MAX_ZIP:
        raise ValueError("compressed bundle limit")
    with Path(output).open("xb") as f:
        f.write(raw)
    return {"schema": "lx.wheel_bundle/v1", "profile": profile, "python": TARGET,
            "dataset_id": digest(raw), "bytes": len(raw), "entries": len(entries),
            "expanded_bytes": sum(map(len, entries.values())), "packages": packages,
            "dependency_resolution": "not_performed", "runtime_compatibility": "not_tested"}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--wheel", nargs=2, action="append", required=True, metavar=("SHA256", "PATH"))
    p.add_argument("--output", required=True, type=Path)
    p.add_argument("--profile", choices=("v68", "resources"), default="v68")
    a = p.parse_args()
    print(json.dumps(make_bundle(a.wheel, a.output, a.profile), indent=2, sort_keys=True))
