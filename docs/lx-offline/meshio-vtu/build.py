"""Rebuild the VTU-only LX profile from meshio v5.3.5; no downloads."""
from hashlib import sha256
from pathlib import Path
import sys
from zipfile import ZipFile, ZipInfo

COMMIT = "b2ee99842e119901349fdeee06b5bf61e01f450a"
PINS = """3152e464fdd307cac91bf9668c66f86cb8e02cd40d5b48a8da1a241ae1264e79  LICENSE.txt
d68728e0ade9cd4fc4427f885cdc6bb2d29325866bc1f095019db16833de374e  src/meshio/__about__.py
0eabe42f9e0983e53da37c5b5450e25a3c003755f64875886a922f2032a3401d  src/meshio/__init__.py
b24298bfa94e91a04697c1d9d82a87768f169b656416629c90795e8fa31d1e56  src/meshio/_exceptions.py
ffac963259c84c228f0ff9d59e3b515ae2682e0fe0d73e9847a1d3653999b1ea  src/meshio/_files.py
ba9749b64f9776a421a1c867539f8b765176d4e8a825e34d45d21425066f6460  src/meshio/_helpers.py
393ec090c2a71f9faa9a6131f93da238d353fd5b3129157fdc0f9a85e1556501  src/meshio/_mesh.py
99adb3da8e1cd86b32a2c028cd853a2d994c041d812b62c776cdf81e57e92c49  src/meshio/_common.py
fcea3896a835862036760afe960449f8f55ba79b34ae27c45c9c9e97e09e630b  src/meshio/vtu/__init__.py
a9cdeb417f7cac7a9969351d85bd1a28d545c05b48a9fba5bb4c0cfb3250b574  src/meshio/vtu/_vtu.py
df14909dd0f57a0ea4b623bb862d6f30fc644e78751773c098cd5743e9f61691  src/meshio/_vtk_common.py
b192ae8f76270febfdf505b1444192ab36e92d0cf6e3c622950cc8782596a370  src/meshio/_cxml/__init__.py
2cac7e5a179b7450738c559b0660cfae799a77b8cf16db3ea4b2cd3f4a8b3986  src/meshio/_cxml/etree.py"""


def adapt(name, data):
    text = data.decode("utf-8")
    if name == "meshio/__init__.py":
        head, sep, tail = text.partition("from .__about__ import")
        skip = {line.strip().rstrip(",") for line in head.splitlines() if line.startswith("    ")}
        skip -= {"vtu"}
        skip.add("topological_dimension")  # no such export from _mesh in __init__
        text = "from . import vtu\n" + sep + "".join(
            line for line in tail.splitlines(True) if line.strip().strip('",') not in skip)
    elif name == "meshio/_common.py":
        text = text.replace("from rich.console import Console\n", "")
        text = text.replace("    Console(stderr=True)", "    from rich.console import Console\n    Console(stderr=True)")
    elif name == "meshio/vtu/_vtu.py":
        text = text.replace("ET.parse(str(filename), parser)", "ET.parse(filename, parser)")
        text = text.replace("except ET.ParseError:\n            root", "except ET.ParseError:\n            if hasattr(filename, 'read'):\n                raise\n            root")
    elif name == "meshio/_cxml/etree.py":
        text = text.replace('        with open(filename, "w")', '        from .._files import open_file\n        with open_file(filename, "w")')
    else:
        return data
    if text.encode() == data:
        raise ValueError(name)
    return ("# LX: VTU registration only, defer Rich logging and permit in-memory XML streams.\n" + text).encode()


def build(root, dest):
    files = {}
    for line in PINS.splitlines():
        pin, path = line.split()
        data = (root / path).read_bytes()
        if sha256(data).hexdigest() != pin:
            raise ValueError(f"{path}: expected meshio {COMMIT}")
        name = path.removeprefix("src/")
        files[name] = adapt(name, data)
    with ZipFile(dest, "x") as z:
        for name, data in sorted(files.items()):
            info = ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, data)
    print(sha256(dest.read_bytes()).hexdigest(), dest.name)


if __name__ == "__main__":
    build(Path(sys.argv[1]), Path(sys.argv[2]))
