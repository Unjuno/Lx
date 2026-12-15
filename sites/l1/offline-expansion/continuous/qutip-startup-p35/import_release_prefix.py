"""Observe the next authentic QuTiP release-prefix import boundary in WASI."""
import hashlib
import json
import sys
import warnings

if sys.platform != "wasi":
    raise RuntimeError("this prefix probe is WASI-only")
path = "/work/project.zip"
with open(path, "rb") as f:
    raw = f.read(52902)
if len(raw) != 52901 or hashlib.sha256(raw).hexdigest() != "ff1729120496ed7ae2c1bed7ea45a71993b9069b7bb4f04bc30691100ad0b624":
    raise RuntimeError("wrong 5.2.0 release prefix")
sys.path.insert(0, path)

with warnings.catch_warnings(record=True) as note:
    warnings.simplefilter("always")
    try:
        import qutip
    except ModuleNotFoundError as exc:
        chain = []
        frame = exc.__traceback__
        while frame is not None:
            name = frame.tb_frame.f_code.co_filename.replace("\\", "/")
            if name.startswith(path + "/"):
                chain.append([name[len(path)+1:], frame.tb_lineno])
            frame = frame.tb_next
        version_module = sys.modules.get("qutip.version")
        print(json.dumps({"status": "real_import_blocked", "scope": "release_startup_core_prefix_only",
                          "module_not_found": exc.name, "exception_type": type(exc).__name__,
                          "source_frames": chain, "public_qobj_executed": False,
                          "qutip_version_loaded": getattr(version_module, "version", None),
                          "warnings": [str(n.message)[:240] for n in note[:8]]},
                         sort_keys=True, separators=(",", ":")))
    else:
        raise RuntimeError("incomplete source prefix is not a full public QuTiP certification")
