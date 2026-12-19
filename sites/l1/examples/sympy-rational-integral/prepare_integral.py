"""Stage a bounded rational integral for the existing owner-only LX Project API."""
import argparse
from base64 import b64encode
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import re
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
ENTRY = "lx_sympy_integral"
REQUEST_ID = re.compile(r"[A-Za-z0-9_-]{1,80}\Z")
BODY_LIMIT = 104 * 1024
INPUT_LIMIT = 4096

def encode(obj):
    return json.dumps(obj, ensure_ascii=True, allow_nan=False, separators=(",", ":")).encode("ascii")

def digest(raw):
    return sha256(raw).hexdigest()

def write_project(entry):
    info = ZipInfo(ENTRY + ".py")
    info.create_system = 3
    info.external_attr = 0o100644 << 16
    stream = io.BytesIO()
    with ZipFile(stream, "w") as z:
        z.writestr(info, entry, compress_type=ZIP_DEFLATED, compresslevel=9)
    return stream.getvalue()

def prepare(raw, request_id):
    if not isinstance(request_id, str) or not REQUEST_ID.fullmatch(request_id):
        raise ValueError("invalid original LX request ID")
    if not isinstance(raw, bytes) or len(raw) > INPUT_LIMIT:
        raise ValueError("integral input is above the byte limit or is not bytes")
    entry = HERE / (ENTRY + ".py")
    shipped = entry.read_bytes()
    # Only execute the application shipped beside this tool, never input data.
    # Validation and the project ZIP bind to the same immutable snapshot.
    app = {"__name__": ENTRY, "__file__": str(entry)}
    exec(compile(shipped, str(entry), "exec"), app)
    app["validate"](raw)
    project = write_project(shipped)
    project_id, input_id = digest(project), digest(raw)

    def upload(data, expected_sha256):
        return {"base64": b64encode(data).decode("ascii"), "expected_sha256": expected_sha256}

    args = {"project_id": project_id, "entry_module": ENTRY, "argv": [], "request_id": request_id,
            "inputs": {"fuel": 650_000_000, "retain_result": True,
                       "datasets": [{"name": "integral", "dataset_id": input_id, "offset": 0,
                                     "length": len(raw), "sha256": input_id}],
                       "outputs": [{"name": "integral-result", "max_bytes": 4096}]}}
    steps = {
        "01-project-put.json": ("runner_dataset_put", upload(project, project_id)),
        "02-integral-put.json": ("runner_dataset_put", upload(raw, input_id)),
        "03-project-run.json": ("runner_project_run", args),
    }
    wire = {}
    for filename, (member, data) in steps.items():
        wire[filename] = len(encode({"jsonrpc": "2.0", "id": "0" * 32, "method": "tools/call",
                                     "params": {"name": member, "arguments": data}}))
    if max(wire.values()) > BODY_LIMIT:
        raise ValueError("prepared request exceeds the existing 104 KiB envelope")
    manifest = {"request_id": request_id, "project_id": project_id, "input_sha256": input_id,
                "input_bytes": len(raw), "project_bytes": len(project), "output": "integral-result",
                "mcp_wire_bytes": wire, "bound_envelope_id_chars": 32}
    return {"project.zip": project, "input-integral.json": raw,
            **{f: encode(d) + b"\n" for f, (_, d) in steps.items()},
            "manifest.json": encode(manifest) + b"\n"}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--request-id", required=True)
    opt = parser.parse_args()
    with opt.input.open("rb") as f:
        files = prepare(f.read(INPUT_LIMIT + 1), opt.request_id)
    opt.output.mkdir(mode=0o700)
    for name, raw in files.items():
        fd = os.open(opt.output / name, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as out:
            out.write(raw)
    print(files["manifest.json"].decode("ascii").strip())

if __name__ == "__main__":
    main()
