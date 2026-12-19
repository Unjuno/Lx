"""Stage the genuine portable FEM application for the existing owner-only LX Project API."""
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
ENTRY = "lx_portable_fem"
HEAT_SOURCE = "lx_poisson_heat.py"
PROFILE_BYTES = 71156
PROFILE_SHA256 = "642ef78794107a42eaf94ea9f44ebd1000ac608c19988feedd35d695e6a6dcb7"
HEAT_SOURCE_SHA256 = "0f85527aa39af05c8e1387c66324d8f18a148dbf8fc10c90ae91f9c997cf6f9b"
DIRECTORY_BYTES = 622740
DIRECTORY_SHA256 = "32f2cb282e8bee724e52d3bb3eac206c9115cb4c4b2e14dbf89ec8febc7ad3a5"
REQUEST_ID = re.compile(r"[A-Za-z0-9_-]{1,80}\Z")
INPUT_LIMIT = 4096
MODULE_LIMIT = 16 * 1024
BODY_LIMIT = 104 * 1024
PROJECT_LIMIT = 256 * 1024
PROFILE_FILES = (
    "LICENSE.txt",
    "meshio/__about__.py",
    "meshio/__init__.py",
    "meshio/_common.py",
    "meshio/_cxml/__init__.py",
    "meshio/_cxml/etree.py",
    "meshio/_exceptions.py",
    "meshio/_files.py",
    "meshio/_helpers.py",
    "meshio/_mesh.py",
    "meshio/_vtk_common.py",
    "meshio/vtu/__init__.py",
    "meshio/vtu/_vtu.py",
)

def digest(raw):
    return sha256(raw).hexdigest()

def encode(value):
    return json.dumps(value, ensure_ascii=True, allow_nan=False, separators=(",", ":")).encode("ascii")

def read_bounded(path, limit):
    with path.open("rb") as source:
        raw = source.read(limit + 1)
    if not 0 < len(raw) <= limit:
        raise ValueError(f"file exceeds its input contract: {path.name}")
    return raw

def _profile(raw):
    if type(raw) is not bytes or len(raw) != PROFILE_BYTES or digest(raw) != PROFILE_SHA256:
        raise ValueError("unexpected pinned meshio VTU profile")
    with ZipFile(io.BytesIO(raw)) as source:
        if tuple(source.namelist()) != PROFILE_FILES or source.testzip() is not None:
            raise ValueError("invalid meshio file inventory")
        return {name: source.read(name) for name in PROFILE_FILES}

def _zip(files):
    out = io.BytesIO()
    with ZipFile(out, "w") as archive:
        for name, contents in sorted(files.items()):
            info = ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, contents, compress_type=ZIP_DEFLATED, compresslevel=9)
    result = out.getvalue()
    if len(result) > PROJECT_LIMIT:
        raise ValueError("prepared project exceeds the 256 KiB project limit")
    return result

def _tool_wire(name, arguments):
    wrapper = {"jsonrpc": "2.0", "id": "0" * 32, "method": "tools/call",
               "params": {"name": name, "arguments": arguments}}
    return len(encode(wrapper))

def _check_source(source, label):
    if type(source) is not bytes or not 0 < len(source) <= MODULE_LIMIT:
        raise ValueError(f"invalid source bytes: {label}")

def prepare(profile: bytes, raw: bytes, request_id: str, *,
            portable_source: bytes | None = None, heat_source: bytes | None = None) -> dict:
    """Return local file bytes only. A verified P0 dependency receipt is required before use.

    Source bytes supplied by tests/callers must come from trusted checked-out app sources,
    never from the request. The same immutable entry bytes are validated and archived.
    """
    if not isinstance(request_id, str) or not REQUEST_ID.fullmatch(request_id):
        raise ValueError("invalid original LX request ID")
    if type(raw) is not bytes or not 0 < len(raw) <= INPUT_LIMIT:
        raise ValueError("FEM input exceeds the input byte limit")
    files = _profile(profile)
    entry_name = ENTRY + ".py"
    app = read_bounded(HERE / entry_name, MODULE_LIMIT) if portable_source is None else portable_source
    heat_path = HERE.parent / "poisson-heat-field" / HEAT_SOURCE
    heat = read_bounded(heat_path, MODULE_LIMIT) if heat_source is None else heat_source
    _check_source(app, entry_name)
    _check_source(heat, HEAT_SOURCE)
    if digest(heat) != HEAT_SOURCE_SHA256:
        raise ValueError("unexpected Poisson heat source")
    # The trusted entry's top level is standard-library only. Skip its guest main and
    # validate the submitted data, using the same byte snapshot that goes to the ZIP.
    namespace = {"__name__": "_portable_fem_prepare", "__file__": entry_name}
    exec(compile(app, entry_name, "exec", dont_inherit=True), namespace)
    namespace["validate"](raw)
    files[entry_name] = app
    files[HEAT_SOURCE] = heat
    project = _zip(files)
    project_id, input_id = digest(project), digest(raw)

    def put(data, sha):
        return {"base64": b64encode(data).decode("ascii"), "expected_sha256": sha}

    submit = {
        "request_id": request_id, "project_id": project_id, "entry_module": ENTRY, "argv": [],
        "inputs": {
            "fuel": 650_000_000, "retain_result": True, "directory_dependency_id": DIRECTORY_SHA256,
            "datasets": [{"name": "fem", "dataset_id": input_id, "offset": 0,
                          "length": len(raw), "sha256": input_id}],
            "outputs": [{"name": "fem-metrics", "max_bytes": 8192},
                        {"name": "fem-field", "max_bytes": 16384}],
        },
    }
    steps = {
        "01-project-put.json": ("runner_dataset_put", put(project, project_id)),
        "02-fem-put.json": ("runner_dataset_put", put(raw, input_id)),
        "03-project-run.json": ("runner_project_run", submit),
    }
    wire = {filename: _tool_wire(tool, args) for filename, (tool, args) in steps.items()}
    if max(wire.values()) > BODY_LIMIT:
        raise ValueError("prepared request exceeds the existing 104 KiB inline MCP body")
    manifest = {
        "project_id": project_id, "project_bytes": len(project),
        "input_sha256": input_id, "input_bytes": len(raw), "request_id": request_id,
        "directory_dependency_id": DIRECTORY_SHA256, "directory_bytes": DIRECTORY_BYTES,
        "requires_verified_completed_transfer": True,
        "entry_sha256": digest(app), "heat_source_sha256": HEAT_SOURCE_SHA256,
        "bound_envelope_id_chars": 32, "mcp_wire_bytes": wire,
        "outputs": submit["inputs"]["outputs"],
    }
    return {
        "project.zip": project, "input-fem.json": raw,
        **{filename: encode(args) + b"\n" for filename, (_, args) in steps.items()},
        "manifest.json": encode(manifest) + b"\n",
    }

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", type=Path, help="the existing pinned meshio VTU-only ZIP")
    parser.add_argument("input", type=Path, help="the local FEM JSON input")
    parser.add_argument("output", type=Path, help="a new private output directory")
    parser.add_argument("--request-id", required=True, help="a fresh explicit LX request ID")
    args = parser.parse_args()
    profile = read_bounded(args.profile, PROFILE_BYTES)
    raw = read_bounded(args.input, INPUT_LIMIT)
    result = prepare(profile, raw, args.request_id)
    args.output.mkdir(mode=0o700)
    for name, contents in result.items():
        fd = os.open(args.output / name, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as out:
            out.write(contents)
    print(result["manifest.json"].decode("ascii").strip())

if __name__ == "__main__":
    main()
