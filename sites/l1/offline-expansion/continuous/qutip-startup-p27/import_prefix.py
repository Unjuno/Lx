"""Run the authentic QuTiP startup prefix, not the whole package."""
import hashlib
import json
import sys

if sys.platform != "wasi":
    raise RuntimeError("this prefix probe is WASI-only")
path = "/work/project.zip"
with open(path, "rb") as f:
    raw = f.read(12804)
if len(raw) != 12803 or hashlib.sha256(raw).hexdigest() != "ee7662e342fcbd4f7c7d26331cbedbdc01508c2ebc56356bc5eee94f12372c7f":
    raise RuntimeError("wrong original import prefix")
sys.path.insert(0, path)

try:
    import qutip
except ModuleNotFoundError as exc:
    chain = []
    frame = exc.__traceback__
    while frame is not None:
        name = frame.tb_frame.f_code.co_filename.replace("\\", "/")
        if name.startswith(path + "/"):
            chain.append([name[len(path)+1:], frame.tb_lineno])
        elif name.endswith("/ctypes/__init__.py") or name == "ctypes/__init__.py":
            chain.append(["ctypes/__init__.py", frame.tb_lineno])
        frame = frame.tb_next
    print(json.dumps({"status": "real_import_blocked", "scope": "authentic_startup_prefix_only",
                      "module_not_found": exc.name, "exception_type": type(exc).__name__,
                      "source_frames": chain, "public_qobj_executed": False},
                     sort_keys=True, separators=(",", ":")))
else:
    raise RuntimeError("incomplete prefix cannot certify successful public QuTiP import")
