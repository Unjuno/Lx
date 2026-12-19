"""Host-only numerical smoke on the real ZIP payload; no WASI or Sites."""
from contextlib import redirect_stdout
from decimal import Decimal
from hashlib import sha256
from io import BytesIO, StringIO
import json
from pathlib import Path
import runpy
import sys
from time import perf_counter
import types
from zipfile import ZipFile

start = perf_counter()
root = Path(__file__).resolve().parent
tool = runpy.run_path(str(root / "project_tool.py"))
raw = (root / "example.json").read_bytes()
pkg, info, _, _, cases, _ = tool["prepare"](raw, "smoke-local-one", "0" * 64)
other, *_ = tool["prepare"](raw, "smoke-local-two", "1" * 64)
assert pkg == other
with ZipFile(BytesIO(pkg)) as project:
    assert project.namelist() == ["lx_integration_entry.py", "workload.json", "workload.py"]
    model = types.ModuleType("workload")
    sys.modules["workload"] = model
    exec(compile(project.read("workload.py"), "workload.py", "exec"), model.__dict__)
    entry = {"__name__": "load_entry_for_host_smoke"}
    exec(compile(project.read("lx_integration_entry.py"), "lx_integration_entry.py", "exec"), entry)


def emulated_mount(name):
    if name != "/work/project.zip":
        raise ValueError("unexpected project mount")
    return ZipFile(BytesIO(pkg))


entry["ZipFile"] = emulated_mount
sys.argv = ["lx_integration_entry"]
stdout = StringIO()
with redirect_stdout(stdout):
    entry["main"]()
result = json.loads(
    stdout.getvalue(), parse_float=Decimal,
    parse_constant=model.rejected_constant, object_pairs_hook=model.object_from_pairs,
)
verify = runpy.run_path(str(root / "verify_workload.py"))["check_results"]
certificate = verify(cases, result)
rejects = 0
for wrong in (
    b"", raw + b"[]", raw.replace(b"[[3,", b"[[true,"),
    raw.replace(b"[[3,", b"[[3.0,"), raw.replace(b"[9,8]", b"[9,7]"),
    raw.replace(b"[1,2,4]", b"[1,2,false]"),
    raw.replace(b'"schema":1', b'"schema":1,"schema":1'),
    raw.replace(b"[[3,", b"[[NaN,"),
):
    for check in (lambda: tool["prepare"](wrong, "smoke-local-negative", "0" * 64),
                  lambda: model.read_workload(wrong)):
        try:
            check()
        except ValueError:
            rejects += 1
        else:
            raise AssertionError("bad fixture accepted")
print(json.dumps({
    "scope": "native CPython, exact project entry with mount emulated; no WASI or hosted run",
    "project_id": info["project_id"],
    "project_bytes": len(pkg),
    "entry_module": info["entry_module"],
    "stdout_bytes": len(stdout.getvalue().encode()),
    "stdout_sha256": sha256(stdout.getvalue().encode()).hexdigest(),
    "negative_checks": rejects,
    "elapsed_ms": round((perf_counter() - start) * 1000, 3),
    "certificate": certificate,
    "stdout": stdout.getvalue(),
}, sort_keys=True))
