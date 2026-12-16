"""Package original wheel code and licenses as deterministic read-only LX ZIPs."""
import argparse
from base64 import urlsafe_b64encode
import csv
from hashlib import sha256
from importlib import metadata
from io import BytesIO, StringIO
from pathlib import Path, PurePosixPath
import runpy
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent
PINS = {
    "openpyxl": ("3.1.5", "5282c12b107bffeef825f4617dc029afaf41d0ea60823bbb665ef3079dc79de2"),
    "et_xmlfile": ("2.0.0", "7a91720bc756843502c3b7504c77b8fe44217c85c537d85037f0f536151b2caa"),
}
LEGAL = {"LICENCE.rst", "LICENCE.python", "AUTHORS.txt"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def verify_path(name):
    path = PurePosixPath(name)
    require(not path.is_absolute() and ".." not in path.parts and "\\" not in name, "package path")
    return path


def get(name, wheel):
    pin = PINS[name]
    root = f"{name}-{pin[0]}.dist-info/"
    if wheel:
        require(wheel.suffix == ".whl" and 0 < wheel.stat().st_size <= 262144, "wheel")
        data = wheel.read_bytes()
        require(sha256(data).hexdigest() == pin[1], name)
        source = ZipFile(BytesIO(data))
        try:
            return records(name, root, source.read(root+"RECORD").decode("utf-8"), source.read)
        finally:
            source.close()
    d = metadata.distribution(name)
    require(d.version == pin[0], "local version")
    return records(name, root, d.read_text("RECORD"), lambda p: Path(d.locate_file(p)).read_bytes())


def records(name, root, record, read):
    members = {}
    for path, checksum, length in csv.reader(StringIO(record)):
        if path.startswith(name+"/") and path.endswith(".py"):
            member = verify_path(path).as_posix()
        elif path.startswith(root) and PurePosixPath(path).name in LEGAL:
            member = "licenses/" + name + "/" + verify_path(path).name
        else:
            continue
        require(member not in members, "duplicate record")
        data = read(path)
        raw_hash = "sha256=" + urlsafe_b64encode(sha256(data).digest()).decode("ascii").rstrip("=")
        require(checksum == raw_hash and int(length) == len(data), "RECORD mismatch: " + path)
        members[member] = data
    require(name+"/__init__.py" in members and "licenses/"+name+"/LICENCE.rst" in members, "incomplete package")
    return members


def archive(path, members):
    with ZipFile(path, "x") as z:
        for name, contents in sorted(members.items()):
            info = ZipInfo(name, (1980,1,1,0,0,0))
            info.create_system = 3
            info.external_attr = 0o100444 << 16
            z.writestr(info, contents, compress_type=ZIP_DEFLATED, compresslevel=9)
    data = Path(path).read_bytes()
    require(0 < len(data) <= 262144, "mount limit")
    print(path, len(data), sha256(data).hexdigest(), len(members))


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--openpyxl", type=Path)
    cli.add_argument("--et-xmlfile", type=Path)
    cli.add_argument("--local-verified-record", action="store_true")
    a = cli.parse_args()
    if a.local_verified_record:
        require(not a.openpyxl and not a.et_xmlfile, "use one provenance mode")
    else:
        require(a.openpyxl and a.et_xmlfile, "supply both official wheels")
    archive("project.zip", get("openpyxl", a.openpyxl))
    fixtures = {"fixtures/"+name: content for name, content in
                runpy.run_path(str(ROOT / "fixtures.py"))["books"]()}
    archive("dependencies.zip", get("et_xmlfile", a.et_xmlfile) | fixtures)
