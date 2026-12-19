"""Deterministically package a single fixed project without networking."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile, ZipInfo
import base64
import json

MODULE = "lx_legacy_sympy_interval"
SOURCE = "3fd4455e291f77a181d0c618621924406274cecb735b47e4c878e55e3306661f"
PROJECT = "18fd355471ba186572053eab8efae4fc321fa60c0cf75303b0e6f9d4393a55de"


def prepare():
    path = Path(__file__).with_name(MODULE + ".py")
    data = path.read_bytes()
    if sha256(data).hexdigest() != SOURCE:
        raise ValueError("unexpected source revision")
    output = BytesIO()
    with ZipFile(output, "w") as z:
        entry = ZipInfo(path.name, (1980, 1, 1, 0, 0, 0))
        entry.create_system = 3
        entry.external_attr = 0o100644 << 16
        z.writestr(entry, data)
    bundle = output.getvalue()
    if len(bundle) != 621 or sha256(bundle).hexdigest() != PROJECT:
        raise ValueError("unexpected project ZIP")
    return bundle


if __name__ == "__main__":
    bundle = prepare()
    print(json.dumps({
        "project_id": PROJECT, "entry_module": MODULE, "bytes": len(bundle),
        "dataset_put": {"base64": base64.b64encode(bundle).decode("ascii"),
                        "expected_sha256": PROJECT},
    }, sort_keys=True))
