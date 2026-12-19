"""Prepare the source-only LX directory for the exact 0.10.2 step example."""
import argparse
from hashlib import sha1, sha256
import json
from pathlib import Path
from struct import pack

COMMIT = "abeb0e46a3d56c98b4534f73202a5a7ef5a0af87"
BASELINE_BYTES = 1_331_154
MAX_DIR_BYTES = 1_048_576
FILES = {
    "LICENSE": "fbfc42c670132862f4d6998add25451214023574",
    "control/__init__.py": "d2929c799eab0cd7b05007e14904126648ca4c11",
    "control/bdalg.py": "0ed490084cd18a78e3617862347891d9e9957700",
    "control/config.py": "12d7b0052101ed06132467585f538e19270626e0",
    "control/exception.py": "69b1402036960e716e625ade4beb2b1301c4d727",
    "control/frdata.py": "96d2cd5b6184ed58c9c2c8c0559ee1114358ee32",
    "control/iosys.py": "42cf4094deff03ff24996ff3a7fba9b3c6371402",
    "control/lti.py": "e4c9b2f4e9b5459ec6afea69aed175bb048b1f25",
    "control/mateqn.py": "9d1349b0c81bdb30749243a6dfff510157c99464",
    "control/nlsys.py": "04fda2e40c8153336abb585d45764a1c4b442d82",
    "control/statesp.py": "65529b99ddbba566eb84e6fb03bbe55214126aff",
    "control/timeresp.py": "3c49d213e22c1dd4718d3ed2dff6cb6a59aedc75",
    "control/xferfcn.py": "8e51534d7a07745ad378a2e8f72b637439e433fa",
}
SCOPED_INIT = b'''"""LX non-plotting source profile of python-control 0.10.2."""
from . import config, iosys, statesp, xferfcn
from .timeresp import step_response
from .xferfcn import tf

__version__ = "0.10.2"
__all__ = ["tf", "step_response"]
for _defaults in (config._control_defaults, iosys._iosys_defaults,
                  xferfcn._xferfcn_defaults, statesp._statesp_defaults):
    config.defaults.update(_defaults)
'''
PLOT_IMPORT = b"from .timeplot import time_response_plot\n"
PLOT_CALL = b"        return time_response_plot(self, *args, **kwargs)\n"


def read_source(root):
    src = {}
    for name in FILES:
        with (root/name).open("rb") as handle:
            src[name] = handle.read(140001)
    return src


def build(src):
    if src.keys() != FILES.keys():
        raise ValueError("not the pinned source inventory")
    for name, pin in FILES.items():
        blob = src[name]
        if (type(blob) is not bytes or not 0 < len(blob) <= 140000
                or sha1(f"blob {len(blob)}\0".encode() + blob).hexdigest() != pin):
            raise ValueError(f"official source blob mismatch: {name}")
    files = {k: v for k, v in src.items() if k != "LICENSE"}
    files["control/LICENSE.txt"] = src["LICENSE"]
    files["control/__init__.py"] = SCOPED_INIT
    name = "control/timeresp.py"
    response = files[name]
    if response.count(PLOT_IMPORT) != 1 or response.count(PLOT_CALL) != 1:
        raise ValueError("unexpected optional plotting import site")
    files[name] = (response.replace(PLOT_IMPORT, b"")
                   .replace(PLOT_CALL, b"        " + PLOT_IMPORT + PLOT_CALL))
    ordered = sorted(files.items())
    meta = {"schema": "lx.directory/v1",
            "files": [{"path": path, "bytes": len(raw)} for path, raw in ordered]}
    header = json.dumps(meta, sort_keys=True, separators=(",", ":")).encode("ascii")
    directory = b"LXDIR001" + pack(">I", len(header)) + header + b"".join(raw for _,raw in ordered)
    if len(directory) > MAX_DIR_BYTES:
        raise ValueError("source directory exceeds 1 MiB preparation cap")
    return directory, {
        "schema": "lx.legacy-control-step-scoped-preparation/v1",
        "control": "0.10.2", "upstream_commit": COMMIT,
        "directory_dependency_id": sha256(directory).hexdigest(), "directory_bytes": len(directory),
        "directory_files": len(ordered), "previous_directory_bytes": BASELINE_BYTES,
        "python_control_patches": ["scoped entry and defaults", "plot import deferred to plot method"],
        "required_dependencies": ["numpy", "scipy.linalg", "scipy.interpolate", "scipy.signal"],
        "scope": "source directory preparation only; no runtime, transport, or deployment proof",
    }


def prepare(root):
    return build(read_source(root))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("upstream", type=Path)
    parser.add_argument("--write", type=Path, help="optional new directory for local preparation")
    args = parser.parse_args()
    data, record = prepare(args.upstream)
    manifest = json.dumps(record, sort_keys=True, separators=(",", ":"))
    if args.write:
        args.write.mkdir(mode=0o700)
        (args.write/"directory.lxd").write_bytes(data)
        (args.write/"manifest.json").write_text(manifest+"\n", encoding="ascii")
    print(manifest)
