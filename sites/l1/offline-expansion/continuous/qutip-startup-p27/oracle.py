"""Validate the first real blocked startup step, not a guest package PASS."""
import json
import sys

EXPECTED = {
    "status": "real_import_blocked",
    "scope": "authentic_startup_prefix_only",
    "module_not_found": "_ctypes",
    "exception_type": "ModuleNotFoundError",
    "source_frames": [
        ["qutip/__init__.py", 4],
        ["qutip/settings.py", 7],
        ["ctypes/__init__.py", 9],
    ],
    "public_qobj_executed": False,
}


def validate(data):
    if data != EXPECTED or data["public_qobj_executed"] is not False:
        raise ValueError("unexpected QuTiP startup stopping point")
    return {"observed_prefix_frames": len(data["source_frames"]),
            "module_not_found": "_ctypes", "package_pass": False}


if __name__ == "__main__":
    print(json.dumps(validate(json.load(sys.stdin)), sort_keys=True))
