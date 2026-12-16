"""Turn the checked GaussianNB source inputs into two single-entry LX project mounts."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

PROJECT = "d8695681057c9e2ee4752c458574fd53fef834eb56f2adf89f14450a357216e8"
SERIAL = "40086b84f61d9376eb06cc953872483f3af632257d8e4e0831310b8e981e30b0"
FIXTURE = "d6a10487464f16399863f188ec3cd9acf2342da1403b5e2ae42fab2d86e0aea7"
TEXT_RESOURCES = {
    "sklearn/utils/_estimator_html_repr.css",
    "scikit_learn-1.6.1.dist-info/licenses/COPYING",
    "joblib-1.5.3.dist-info/METADATA",
    "threadpoolctl-3.6.0.dist-info/METADATA",
    "threadpoolctl-3.6.0.dist-info/licenses/LICENSE",
}


def load(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"unrecognized input {path.name}")
    return data


def members(path, digest):
    with ZipFile(BytesIO(load(path, digest))) as z:
        return {n: z.read(n) for n in z.namelist()}


def replace_one(raw, old, new):
    if raw.count(old) != 1:
        raise ValueError("unanticipated input")
    return raw.replace(old, new)


def encode(files):
    buf = BytesIO()
    with ZipFile(buf, "w") as z:
        for name, data in sorted(files.items()):
            info = ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            info.compress_type = ZIP_DEFLATED
            z.writestr(info, data, compresslevel=9)
    data = buf.getvalue()
    if len(data) > 256 * 1024:
        raise ValueError("over LX per-mount limit")
    return data


def convert(project_zip, serial_zip):
    project = members(project_zip, PROJECT)
    deps = members(serial_zip, SERIAL)
    for resource in sorted(TEXT_RESOURCES):
        files = project if resource in project else deps
        data = files.pop(resource)
        data.decode("utf-8")
        files[resource + ".txt"] = data
    html = "sklearn/utils/_estimator_html_repr.py"
    project[html] = replace_one(
        project[html], b'"_estimator_html_repr.css"', b'"_estimator_html_repr.css.txt"'
    )
    # The official LX project bootstrap has already populated both sys.path entries.
    source = load(Path(__file__).with_name("gaussian_fixture.py"), FIXTURE)
    project["gaussian_fixture.py"] = replace_one(
        source, b"sys.path[:0] = ", b"assert sys.path[:2] == "
    )
    if set(project) & set(deps):
        raise ValueError("overlapping ZIP members")
    return {"project.zip": encode(project), "dependencies.zip": encode(deps)}


def write(project_zip, serial_zip, output):
    archives = convert(project_zip, serial_zip)
    output.mkdir(exist_ok=False)
    stamp = {"entry_module": "gaussian_fixture", "guest_count": 0, "hosted": False}
    for name, data in archives.items():
        with (output / name).open("xb") as f:
            f.write(data)
        with ZipFile(BytesIO(data)) as z:
            if z.testzip() is not None:
                raise ValueError("CRC mismatch")
            stamp[name] = {
                "sha256": sha256(data).hexdigest(),
                "bytes": len(data),
                "members": len(z.infolist()),
                "expanded_bytes": sum(i.file_size for i in z.infolist()),
            }
    print(json.dumps(stamp, sort_keys=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("project", "serial", "new_directory"):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    write(args.project, args.serial, args.new_directory)
