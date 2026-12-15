"""Prepare the real OSQP Python 1.0.4 solver slice. No downloads, execution or codegen.

python stage_python.py OSQP_PYTHON_ROOT DONOR_ARTIFACT_DIR JINJA_SOURCE_DIR OUT.zip
"""
import _imp
import hashlib
import io
from pathlib import Path
import sys
import zipfile

PINS = {
    "src/osqp/__init__.py": "667516092ec233fda3953ea9f46625501ff8c94b",
    "src/osqp/interface.py": "67b659afd39a3cc84c455656ea06a9ddd34f5309",
    "src/osqp/builtin.py": "96cb2d3038ceebee56a9cdcbd5e4b54ce1607912",
    "LICENSE": "8dada3edaf50dbc082c9a125058f25def75e625a",
}
DONOR = "fe65b62b1742c8368a1b669bc8d11fd9ad85515efaa8d4456bb88aeaa6416be4"
LICENSES = {"jinja2": "f3f37502178f15620d952a1a1c129138972bbf27e26d8a008b2b26f9909a1dd5",
            "markupsafe":"d183ec1dbf00a57f0da43119b2f03cb9cce3a39a04cf49beeee7b1ffa0f6f2c3"}


# These four unmodified source files compress better than their donor bytecode.
SOURCE = {'compiler.py': 'f51a42425e57f3c0479652623ec1cf876f791e1d2e029bf0149350baeb542de3',
          'environment.py': 'f6786b3fb0a1f8d6c65f4d30bf2af8cb2fae84d1ead8e09ceb48201ab9e2fdf9',
          'filters.py': '3d0fc481df67f634a0b671906321782b98f69d8c21508ba584f9f28a691dafe9',
          'parser.py': '94b385cb7b0498773921a1074621f5b1056721dda6a14433872789653b5d637d'}


def make(source, donor, jinja):
    files = {}
    for path, pin in PINS.items():
        raw = (source / path).read_bytes()
        digest = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        if digest != pin:
            raise ValueError(path)
        files[path.removeprefix("src/") if path != "LICENSE" else "osqp/LICENSE"] = raw
    # setuptools-scm generates this field at package build time.
    files["osqp/_version.py"] = b'version = "1.0.4"\n'
    payload = (donor / "python-stdlib.zip").read_bytes()
    if hashlib.sha256(payload).hexdigest() != DONOR:
        raise ValueError("wrong donor")
    with zipfile.ZipFile(io.BytesIO(payload)) as z:
        for n in z.namelist():
            if n.startswith(("jinja2/", "markupsafe/")) and n.endswith(".pyc"):
                raw = z.read(n)
                if raw[:4].hex() != "520e0d0a" or n in files:
                    raise ValueError(n)
                filename = n.split("/")[-1][:-1]
                if n.startswith("jinja2/") and filename in SOURCE:
                    text = (jinja/filename).read_bytes()
                    if hashlib.sha256(text).hexdigest() != SOURCE[filename]:
                        raise ValueError(filename)
                    if _imp.source_hash(0x0a0d0e52, text) != raw[8:16]:
                        raise ValueError("source doesn't match donor pyc")
                    files[n[:-1]] = text
                else:
                    files[n] = raw
    for name, pin in LICENSES.items():
        raw = (donor / "LICENSES" / (name + ".txt")).read_bytes()
        if hashlib.sha256(raw).hexdigest() != pin:
            raise ValueError(name)
        files[name + "/LICENSE.txt"] = raw
    dst = io.BytesIO()
    with zipfile.ZipFile(dst, "w") as z:
        for name, raw in sorted(files.items()):
            item = zipfile.ZipInfo(name, (1980,1,1,0,0,0))
            item.external_attr = 0o100644 << 16
            z.writestr(item,raw,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    payload = dst.getvalue()
    if len(payload) > 256*1024:
        raise ValueError("oversize project")
    return payload


if __name__ == "__main__":
    source, donor, jinja, out = map(Path, sys.argv[1:])
    payload = make(source, donor, jinja)
    print(hashlib.sha256(payload).hexdigest(), len(payload))
    with out.open("xb") as stream:
        stream.write(payload)
