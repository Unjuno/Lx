"""Check authentic QuTiP release import reaches an external dependency boundary."""
import json
import sys


def validate(data):
    want = {"status": "real_import_blocked", "scope": "release_startup_core_prefix_only",
            "module_not_found": "scipy.interpolate", "exception_type": "ModuleNotFoundError",
            "source_frames": [["qutip/__init__.py", 33], ["qutip/core/__init__.py", 2],
                              ["qutip/core/coefficient.py", 7]],
            "public_qobj_executed": False, "qutip_version_loaded": "5.2.0"}
    if type(data) is not dict or set(data) != set(want) | {"warnings"}:
        raise ValueError("diagnostic schema")
    if any(data[k] != v for k,v in want.items()) or data["public_qobj_executed"] is not False:
        raise ValueError("unexpected QuTiP import stopping point")
    notes = data["warnings"]
    if type(notes) is not list or len(notes) > 8 or not all(type(x) is str and len(x) <= 240 for x in notes):
        raise ValueError("unexpected warning data")
    return {"observed_prefix_frames": 3, "module_not_found": "scipy.interpolate",
            "qutip_version_loaded": "5.2.0", "package_pass": False}


if __name__ == "__main__":
    print(json.dumps(validate(json.load(sys.stdin)), sort_keys=True))
